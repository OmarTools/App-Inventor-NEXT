#!/usr/bin/env python3
"""App Inventor-NEXT MCP server.

A small, dependency-free Model Context Protocol (MCP) server over stdio.
It exposes read-only tools for inspecting App Inventor components, blocks,
templates, and .aia projects. It supports MCP protocol version 2024-11-05.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

VERSION = "0.13.0"
PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "app-inventor-next"
RUNTIME_REL = Path("components/src/com/google/appinventor/components/runtime")
TEMPLATES_REL = Path("appengine/war/templates")
MESSAGES_REL = Path("blocklyeditor/src/msg/ai_blockly/messages.json")
BLOCKS_REL = Path("blocklyeditor/src/blocks")
DOCS_REL = Path("docs/markdown")
MAX_ZIP_BYTES = 200 * 1024 * 1024
MAX_PROJECT_FILES = 5000
TEMPLATE_FIELDS = ("name", "subtitle", "description", "screenshot", "thumbnail")
TEMPLATE_METADATA_STRINGS = ("id", "category", "level", "backend", "monetization",
                             "appTheme", "screenshotDark", "version", "updated", "license",
                             "variant")
TEMPLATE_METADATA_LISTS = ("tags", "components", "requires", "languages", "screenshots")
TEMPLATE_LEVELS = {"Beginner", "Intermediate", "Advanced"}
TEMPLATE_BACKENDS = {"none", "TinyDB", "CloudDB", "Supabase", "Firebase", "Sheets", "REST"}
TEMPLATE_MONETIZATION = {"none", "ads", "rewarded", "IAP", "subscription"}
TEMPLATE_THEMES = {"light", "dark"}
TEMPLATE_VARIANTS = {"Starter", "Complete"}
TEMPLATE_COMMERCIAL = {"ads", "rewarded", "IAP", "subscription"}
TEMPLATE_PUBLISH_SECTIONS = ("store listing", "privacy", "permissions",
                             "ads and purchases", "test plan")
TEMPLATE_IMAGE_MAX_BYTES = 10 * 1024 * 1024
TEMPLATE_IMAGE_MAX_SIDE = 10000
TEMPLATE_TEXT_MAX_BYTES = 2 * 1024 * 1024
ASSET_REF_RE = re.compile(
    r"\.(?:png|jpe?g|gif|webp|bmp|mp3|wav|ogg|m4a|mp4|pdf|csv|txt|json)$", re.I)
TEMPLATE_SCAN_PATTERNS = (
    ("Google API key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("API key", re.compile(r"\bsk-[A-Za-z0-9]{20,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY")),
    ("placeholder ad or API value", re.compile(
        r"ca-app-pub-3940256099942544|YOUR[_ ]?(?:API|AD)[_ ]?(?:KEY|UNIT)(?:_ID)?", re.I)),
    ("email address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("local or private URL", re.compile(
        r"(?:https?|file)://(?:localhost|127\.0\.0\.1|10\.|192\.168\.|"
        r"172\.(?:1[6-9]|2\d|3[01])\.)|file://", re.I)),
    ("personal file path", re.compile(r"(?:[A-Za-z]:\\Users\\|/Users/|/home/)")),
)
SKIP_DIRS = {".git", "node_modules", "build", "dist", ".gradle", "__pycache__"}
RESOURCE_PREFIX = "appinventor://"
RESOURCE_URI_RE = re.compile(r"^appinventor://(components|templates|docs)/(.+)$")
MAX_BUILD_ZIP_BYTES = 100 * 1024 * 1024
MAX_BUILD_RESULT_BYTES = 200 * 1024 * 1024
BUILD_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class ToolError(Exception):
    """An error that is reported to the MCP client as a tool failure."""


@dataclass(frozen=True)
class BuildServerConfig:
    """Connection settings for an opt-in build server tool."""

    url: str
    password: str = ""
    timeout: int = 300


def _normalize_buildserver_url(url: str) -> str:
    """Check a build server URL and return the /buildserver base URL."""
    raw = (url or "").strip()
    if not raw:
        raise ToolError("Build server URL is empty.")
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ToolError("Build server URL must start with http:// or https:// and include a host name.")
    if parsed.username or parsed.password:
        raise ToolError("Build server URL must not contain a user name or password. Use --buildserver-password or APP_INVENTOR_BUILDSERVER_PASSWORD.")
    if parsed.query or parsed.fragment:
        raise ToolError("Build server URL must not contain a query or fragment.")
    if parsed.scheme == "http" and parsed.hostname.lower() not in BUILD_LOCAL_HOSTS:
        raise ToolError("Build server URL must use https. Plain http is allowed only for localhost, 127.0.0.1, or ::1.")
    path = parsed.path.rstrip("/")
    if not path.endswith("/buildserver"):
        path += "/buildserver"
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def find_root(explicit: str | None = None) -> Path | None:
    """Find the App Inventor source root (the directory that contains components/)."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    env_root = os.environ.get("APP_INVENTOR_ROOT")
    if env_root:
        candidates.append(Path(env_root))
    here = (Path(sys.executable).resolve().parent
            if getattr(sys, "frozen", False)
            else Path(__file__).resolve().parent)
    cwd = Path.cwd().resolve()
    for base in (here, here.parent, cwd):
        candidates.extend([
            base,
            base / "appinventor",
            base / "appinventor-sources-master" / "appinventor-sources-master" / "appinventor",
        ])
    for candidate in candidates:
        if (candidate / RUNTIME_REL).is_dir():
            return candidate.resolve()
    return None


def _require_root(root: Path | None) -> Path:
    if root is None:
        raise ToolError(
            "App Inventor source root not found. Pass --root or set APP_INVENTOR_ROOT."
        )
    return root


def _extract_balanced(text: str, open_idx: int) -> str | None:
    """Return the text inside parentheses starting at open_idx, or None."""
    depth = 0
    in_string = False
    escaped = False
    for i in range(open_idx, len(text)):
        char = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1:i]
    return None


def _extract_annotation(text: str, name: str) -> str | None:
    marker = "@" + name + "("
    idx = text.find(marker)
    if idx < 0:
        return None
    return _extract_balanced(text, idx + len(name) + 1)


def _java_strings(fragment: str) -> str:
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', fragment)
    values = []
    for part in parts:
        try:
            values.append(json.loads('"' + part + '"'))
        except (ValueError, json.JSONDecodeError):
            values.append(part.replace('\\"', '"'))
    return "".join(values)


def _annotation_field(annotation: str, field: str) -> str:
    match = re.search(r"\b" + re.escape(field) + r"\s*=\s*", annotation)
    if not match:
        return ""
    rest = annotation[match.end():]
    if rest.lstrip().startswith('"'):
        strings = re.match(
            r'\s*("(?:[^"\\]|\\.)*"(?:\s*\+\s*"(?:[^"\\]|\\.)*")*)', rest, re.S
        )
        return _java_strings(strings.group(1)) if strings else ""
    token = re.match(r"([^,\n]+)", rest)
    return token.group(1).strip() if token else ""


def _clean_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _component_info(java_file: Path) -> dict | None:
    text = java_file.read_text(encoding="utf-8", errors="replace")
    annotation = _extract_annotation(text, "DesignerComponent")
    if annotation is None:
        return None
    category = _annotation_field(annotation, "category")
    if "." in category:
        category = category.rsplit(".", 1)[1]
    version = _annotation_field(annotation, "version")
    if "." in version:
        version = version.rsplit(".", 1)[1]
    description = _clean_text(_annotation_field(annotation, "description"))
    return {
        "name": java_file.stem,
        "category": category or "UNKNOWN",
        "version": version,
        "description": description,
        "file": str(java_file),
    }


def _member_lists(text: str) -> dict:
    members = {"functions": [], "properties": [], "events": []}
    kind_map = {
        "SimpleFunction": "functions",
        "SimpleProperty": "properties",
        "SimpleEvent": "events",
    }
    for match in re.finditer(r"@(SimpleFunction|SimpleProperty|SimpleEvent)\b", text):
        after = match.end()
        if after < len(text) and text[after] == "(":
            inner = _extract_balanced(text, after)
            after = after + len(inner) + 2 if inner is not None else after + 1
        declaration = re.match(
            r"\s*(?:@\w+(?:\([^)]*\))?\s*)*"
            r"(?:public|protected|private)?\s*(?:static\s+)?(?:final\s+)?"
            r"[\w<>\[\], .?]+\s+(\w+)\s*\(",
            text[after:after + 400],
        )
        if declaration:
            bucket = members[kind_map[match.group(1)]]
            if declaration.group(1) not in bucket:
                bucket.append(declaration.group(1))
    return members


def _superclass_name(text: str) -> str | None:
    match = re.search(r"\bclass\s+\w+(?:<[^>]*>)?\s+extends\s+([\w.]+)", text)
    return match.group(1).rsplit(".", 1)[-1] if match else None


def list_components(root: Path | None, query: str | None = None,
                    category: str | None = None, limit: int = 200) -> dict:
    root = _require_root(root)
    runtime_dir = root / RUNTIME_REL
    if not runtime_dir.is_dir():
        raise ToolError(f"Runtime directory not found: {runtime_dir}")
    query_l = (query or "").lower()
    category_u = (category or "").upper()
    components = []
    for java_file in sorted(runtime_dir.rglob("*.java")):
        info = _component_info(java_file)
        if info is None:
            continue
        if query_l and query_l not in info["name"].lower() \
                and query_l not in info["description"].lower():
            continue
        if category_u and info["category"].upper() != category_u:
            continue
        info["file"] = str(Path(info["file"]).relative_to(root))
        components.append(info)
    return {"count": len(components), "components": components[:limit]}


def get_component_docs(root: Path | None, name: str) -> dict:
    root = _require_root(root)
    if not re.fullmatch(r"[A-Za-z0-9_]+", name or ""):
        raise ToolError("Component name must contain only letters, digits, and underscore.")
    runtime_dir = root / RUNTIME_REL
    matches = sorted(runtime_dir.rglob(name + ".java"))
    if not matches:
        raise ToolError(f"Component not found: {name}")
    java_file = matches[0]
    text = java_file.read_text(encoding="utf-8", errors="replace")
    annotation = _extract_annotation(text, "DesignerComponent")
    description = ""
    if annotation is not None:
        description = _clean_text(_annotation_field(annotation, "description"))
    doc = ""
    annotation_idx = text.find("@DesignerComponent")
    if annotation_idx > 0:
        doc_start = text.rfind("/**", 0, annotation_idx)
        if doc_start >= 0:
            doc_end = text.find("*/", doc_start)
            if doc_end > doc_start:
                doc = text[doc_start + 3:doc_end].strip()
                doc = re.sub(r"^\s*\*\s?", "", doc, flags=re.M).strip()
    combined = {"functions": [], "properties": [], "events": []}
    inherited_from: list[str] = []
    seen: set[str] = set()
    current_file: Path | None = java_file
    while current_file is not None and current_file.stem not in seen:
        seen.add(current_file.stem)
        current_text = current_file.read_text(encoding="utf-8", errors="replace")
        own = _member_lists(current_text)
        for key, items in own.items():
            for item in items:
                if item not in combined[key]:
                    combined[key].append(item)
        parent = _superclass_name(current_text)
        if not parent:
            break
        parents = sorted(runtime_dir.rglob(parent + ".java"))
        if not parents:
            break
        inherited_from.append(parent)
        current_file = parents[0]
    return {
        "name": name,
        "file": str(java_file.relative_to(root)),
        "description": description,
        "class_doc": doc[:4000],
        "inherited_from": inherited_from,
        **combined,
    }


def search_blocks(root: Path | None, query: str, limit: int = 30) -> dict:
    root = _require_root(root)
    query_l = (query or "").strip().lower()
    if not query_l:
        raise ToolError("Query must not be empty.")
    blocks_dir = root / BLOCKS_REL
    blocks = []
    if blocks_dir.is_dir():
        for js_file in sorted(blocks_dir.glob("*.js")):
            text = js_file.read_text(encoding="utf-8", errors="replace")
            for match in re.finditer(r"Blockly\.Blocks\['([^']+)'\]", text):
                block_id = match.group(1)
                if query_l in block_id.lower():
                    blocks.append({"id": block_id, "file": f"blocklyeditor/src/blocks/{js_file.name}"})
                    if len(blocks) >= limit:
                        break
            if len(blocks) >= limit:
                break
    messages = []
    messages_file = root / MESSAGES_REL
    if messages_file.is_file():
        try:
            data = json.loads(messages_file.read_text(encoding="utf-8"))
        except (ValueError, json.JSONDecodeError):
            data = {}
        for key, value in data.items():
            if key == "@metadata" or not isinstance(value, str):
                continue
            if query_l in key.lower() or query_l in value.lower():
                messages.append({"key": key, "text": value[:300]})
                if len(messages) >= limit:
                    break
    return {"query": query, "blocks": blocks, "messages": messages}


def _template_json(tdir: Path) -> Path | None:
    preferred = tdir / (tdir.name + ".json")
    if preferred.is_file():
        return preferred
    json_files = sorted(tdir.glob("*.json"))
    return json_files[0] if json_files else None


def _check_aia_entries(archive: zipfile.ZipFile) -> list[str]:
    issues = []
    total = 0
    for info in archive.infolist():
        name = info.filename
        if name.startswith("/") or name.startswith("\\") or ".." in Path(name).parts:
            issues.append(f"unsafe path in archive: {name}")
        total += info.file_size
    if total > MAX_ZIP_BYTES:
        issues.append(f"uncompressed size is too large: {total} bytes")
    return issues


def _image_info(data: bytes) -> tuple[str, int, int] | None:
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        width, height = struct.unpack(">II", data[16:24])
        return "png", width, height
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        width, height = struct.unpack("<HH", data[6:10])
        return "gif", width, height
    if data[:2] == b"\xff\xd8":
        pos = 2
        while pos + 9 <= len(data):
            if data[pos] != 0xFF:
                pos += 1
                continue
            marker = data[pos + 1]
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                pos += 2
                continue
            if pos + 4 > len(data):
                break
            length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
            if length < 2:
                break
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF) and pos + 9 <= len(data):
                height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
                return "jpeg", width, height
            pos += 2 + length
        return "jpeg", 0, 0
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", 0, 0
    return None


def _template_image_issues(tdir: Path, field: str, value: str) -> list[str]:
    issues: list[str] = []
    image = tdir / value
    if not image.is_file():
        return [f"{field} file not found: {value}"]
    size = image.stat().st_size
    if size == 0:
        return [f"{field} file is empty: {value}"]
    if size > TEMPLATE_IMAGE_MAX_BYTES:
        return [f"{field} file is too large: {value} ({size} bytes)"]
    try:
        raw = image.read_bytes()
    except OSError as exc:
        return [f"{field} file cannot be read: {value} ({exc})"]
    info = _image_info(raw)
    if info is None:
        return [f"{field} file is not PNG, JPEG, GIF, or WebP: {value}"]
    _, width, height = info
    if width or height:
        if width <= 0 or height <= 0:
            issues.append(f"{field} has invalid image dimensions: {value}")
        elif width > TEMPLATE_IMAGE_MAX_SIDE or height > TEMPLATE_IMAGE_MAX_SIDE:
            issues.append(f"{field} image is too large: {value} ({width}x{height})")
    return issues


def _template_text_issues(text: str, where: str, check_email: bool = True) -> list[str]:
    issues: list[str] = []
    for label, pattern in TEMPLATE_SCAN_PATTERNS:
        if label == "email address" and not check_email:
            continue
        match = pattern.search(text)
        if match:
            issues.append(f"{where}: looks like it contains a {label}: {match.group(0)[:60]}")
    return issues


def _project_properties_issues(raw: str, zip_name: str) -> list[str]:
    issues: list[str] = []
    props: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line or line[0] in "#!":
            continue
        if "=" in line:
            key, value = line.split("=", 1)
        elif ":" in line:
            key, value = line.split(":", 1)
        else:
            continue
        props[key.strip()] = value.strip().replace("\\:", ":").replace("\\=", "=")
    for key in ("main", "name", "assets", "source", "build"):
        if not props.get(key):
            issues.append(f"{zip_name}: project.properties missing {key}")
    main = props.get("main", "")
    if main and not re.fullmatch(r"appinventor(?:\.[A-Za-z_][A-Za-z0-9_]*)+", main):
        issues.append(f"{zip_name}: project.properties has odd main package: {main}")
    for key in ("assets", "source", "build"):
        value = props.get(key, "")
        if value and (value.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", value)
                      or "\\" in value):
            issues.append(f"{zip_name}: project.properties {key} path is not relative: {value}")
    return issues


def _collect_asset_refs(node: object, out: set[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$Type":
                continue
            if isinstance(value, str):
                value_s = value.strip()
                if (value_s and len(value_s) < 200 and ASSET_REF_RE.search(value_s)
                        and not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", value_s)
                        and not value_s.startswith("//")):
                    out.add(value_s)
            _collect_asset_refs(value, out)
    elif isinstance(node, list):
        for item in node:
            _collect_asset_refs(item, out)


def _publish_doc_issues(tdir: Path, commercial: bool) -> list[str]:
    doc = tdir / "how-to-publish.md"
    if not doc.is_file():
        if commercial:
            return ["monetization is set but how-to-publish.md is missing"]
        return []
    issues: list[str] = []
    size = doc.stat().st_size
    if size == 0:
        return ["how-to-publish.md is empty"]
    if size > TEMPLATE_TEXT_MAX_BYTES:
        return [f"how-to-publish.md is too large: {size} bytes"]
    try:
        text = doc.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return [f"how-to-publish.md cannot be read: {exc}"]
    if not text.strip():
        return ["how-to-publish.md is empty"]
    issues.extend(_template_text_issues(text, "how-to-publish.md"))
    if commercial:
        headings = {m.group(1).strip().lower()
                    for m in re.finditer(r"(?m)^##\s+(.+?)\s*$", text)}
        for section in TEMPLATE_PUBLISH_SECTIONS:
            if section not in headings:
                issues.append(f"how-to-publish.md is missing section: ## {section.title()}")
    return issues


def template_issues(tdir: Path) -> list[str]:
    issues: list[str] = []
    json_file = _template_json(tdir)
    if json_file is None:
        return [f"missing template JSON in {tdir.name}"]
    try:
        data = json.loads(json_file.read_text(encoding="utf-8"))
    except (ValueError, json.JSONDecodeError) as exc:
        return [f"invalid JSON in {json_file.name}: {exc}"]
    if not isinstance(data, dict):
        return [f"{json_file.name} must contain a JSON object"]
    issues.extend(_template_text_issues(
        json.dumps(data, ensure_ascii=False), json_file.name))
    for field in TEMPLATE_FIELDS:
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            issues.append(f"missing or empty field: {field}")
    if data.get("name") and data["name"] != tdir.name:
        issues.append(f"name '{data['name']}' does not match folder '{tdir.name}'")
    for field in TEMPLATE_METADATA_STRINGS:
        if field not in data:
            continue
        value = data[field]
        if not isinstance(value, str) or not value.strip():
            issues.append(f"optional field {field} must be a non-empty string")
    minutes = data.get("minutes")
    if minutes is not None:
        valid_minutes = (
            isinstance(minutes, int) and not isinstance(minutes, bool) and minutes > 0
        ) or (isinstance(minutes, str) and minutes.strip().isdigit()
              and int(minutes.strip()) > 0)
        if not valid_minutes:
            issues.append("optional field minutes must be a positive integer")
    for field, allowed in (("level", TEMPLATE_LEVELS), ("backend", TEMPLATE_BACKENDS),
                           ("monetization", TEMPLATE_MONETIZATION), ("appTheme", TEMPLATE_THEMES),
                           ("variant", TEMPLATE_VARIANTS)):
        value = data.get(field)
        if isinstance(value, str) and value.strip() and value not in allowed:
            issues.append(f"optional field {field} has unknown value: {value}")
    monetization = data.get("monetization")
    issues.extend(_publish_doc_issues(
        tdir, isinstance(monetization, str) and monetization in TEMPLATE_COMMERCIAL))
    for field in TEMPLATE_METADATA_LISTS:
        if field not in data:
            continue
        value = data[field]
        if not isinstance(value, list) or any(
                not isinstance(item, str) or not item.strip() for item in value):
            issues.append(f"optional field {field} must be a list of non-empty strings")
    for field in ("screenshot", "thumbnail", "screenshotDark"):
        value = data.get(field)
        if isinstance(value, str) and value.strip():
            issues.extend(_template_image_issues(tdir, field, value))
    screenshots = data.get("screenshots")
    if isinstance(screenshots, list):
        for shot in screenshots:
            if isinstance(shot, str) and shot.strip():
                issues.extend(_template_image_issues(tdir, "screenshots", shot))
    zip_files = sorted(tdir.glob("*.zip"))
    if not zip_files:
        issues.append("missing template .zip file")
    else:
        for zip_file in zip_files:
            try:
                with zipfile.ZipFile(zip_file) as archive:
                    names = set(archive.namelist())
                    bad_entry = archive.testzip()
                    if bad_entry is not None:
                        issues.append(f"corrupt zip entry in {zip_file.name}: {bad_entry}")
                    issues.extend(_check_aia_entries(archive))
                    assets = {name[len("assets/"):] for name in names
                              if name.startswith("assets/") and not name.endswith("/")}
                    for asset in sorted(assets):
                        info = archive.getinfo("assets/" + asset)
                        if info.file_size == 0:
                            issues.append(f"{zip_file.name}: empty asset: assets/{asset}")
                    props_name = "youngandroidproject/project.properties"
                    if props_name not in names:
                        issues.append(f"{zip_file.name} has no {props_name}")
                    else:
                        props_raw = archive.read(props_name).decode("utf-8", "replace")
                        issues.extend(_project_properties_issues(props_raw, zip_file.name))
                    scm_names = sorted(name for name in names if name.endswith(".scm"))
                    if not scm_names:
                        issues.append(f"{zip_file.name} has no .scm screen files")
                    references: set[str] = set()
                    for scm_name in scm_names:
                        raw = archive.read(scm_name).decode("utf-8", "replace")
                        parsed = _parse_scm(raw)
                        if parsed is None:
                            issues.append(f"{zip_file.name}: cannot parse screen JSON: {scm_name}")
                        else:
                            _collect_asset_refs(parsed, references)
                    for ref in sorted(references):
                        normalized = ref.replace("\\", "/")
                        if normalized.startswith("/") or ".." in Path(normalized).parts:
                            issues.append(f"{zip_file.name}: unsafe asset reference: {ref}")
                        elif normalized not in assets:
                            issues.append(f"{zip_file.name}: asset not found: {ref}")
                    for name in sorted(names):
                        if name.endswith("/"):
                            continue
                        ext = Path(name).suffix.lower()
                        if ext not in (".scm", ".bky", ".yail", ".properties",
                                       ".json", ".txt", ".csv", ".html"):
                            continue
                        info = archive.getinfo(name)
                        if info.file_size > TEMPLATE_TEXT_MAX_BYTES:
                            continue
                        text = archive.read(name).decode("utf-8", "replace")
                        issues.extend(_template_text_issues(
                            text, f"{zip_file.name}:{name}", check_email=ext != ".bky"))
            except zipfile.BadZipFile:
                issues.append(f"invalid zip file: {zip_file.name}")
    return issues


def list_templates(root: Path | None) -> dict:
    root = _require_root(root)
    templates_dir = root / TEMPLATES_REL
    if not templates_dir.is_dir():
        raise ToolError(f"Templates directory not found: {templates_dir}")
    templates = []
    for tdir in sorted(p for p in templates_dir.iterdir() if p.is_dir()):
        issues = template_issues(tdir)
        data: dict = {"folder": tdir.name, "ok": not issues, "issues": issues}
        json_file = _template_json(tdir)
        if json_file is not None:
            try:
                parsed = json.loads(json_file.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    for key in ("name", "subtitle", "description", "minutes",
                                *TEMPLATE_METADATA_STRINGS, *TEMPLATE_METADATA_LISTS):
                        if key in parsed:
                            data[key] = parsed[key]
            except (ValueError, json.JSONDecodeError):
                pass
        templates.append(data)
    return {"count": len(templates), "templates": templates}


def validate_template(root: Path | None, name: str) -> dict:
    root = _require_root(root)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name or ""):
        raise ToolError("Template name must contain only letters, digits, dash, underscore.")
    tdir = root / TEMPLATES_REL / name
    if not tdir.is_dir():
        raise ToolError(f"Template not found: {name}")
    issues = template_issues(tdir)
    return {"folder": name, "ok": not issues, "issues": issues}


def _parse_scm(raw: str) -> dict | None:
    marker = raw.find("$JSON")
    text = raw[marker + 5:] if marker >= 0 else raw
    start = text.find("{")
    if start < 0:
        return None
    try:
        data, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _collect_component_types(node: object, out: set[str]) -> None:
    if isinstance(node, dict):
        component_type = node.get("$Type")
        if isinstance(component_type, str) and component_type:
            out.add(component_type)
        for value in node.values():
            _collect_component_types(value, out)
    elif isinstance(node, list):
        for item in node:
            _collect_component_types(item, out)


def search_docs(root: Path | None, query: str, limit: int = 10) -> dict:
    root = _require_root(root)
    query_l = (query or "").strip().lower()
    if not query_l:
        raise ToolError("Query must not be empty.")
    docs_dir = root / DOCS_REL
    if not docs_dir.is_dir():
        raise ToolError(f"Docs directory not found: {docs_dir}")
    matches: list[dict] = []
    for md_file in sorted(docs_dir.rglob("*.md")):
        try:
            text = md_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        file_hits = 0
        for lineno, line in enumerate(text.splitlines(), 1):
            if query_l in line.lower():
                snippet = line.strip()
                if len(snippet) > 240:
                    index = snippet.lower().find(query_l)
                    start = max(0, index - 100)
                    snippet = snippet[start:start + 240]
                matches.append({
                    "file": md_file.relative_to(root).as_posix(),
                    "line": lineno,
                    "snippet": snippet,
                })
                file_hits += 1
                if file_hits >= 3 or len(matches) >= limit:
                    break
        if len(matches) >= limit:
            break
    return {"query": query, "count": len(matches), "matches": matches}


def _load_json_member(archive: zipfile.ZipFile, name: str, max_bytes: int = 5 * 1024 * 1024) -> object:
    with archive.open(name) as handle:
        raw = handle.read(max_bytes)
    return json.loads(raw.decode("utf-8", errors="replace"))


def _inspect_aix_file(path: Path, root: Path) -> dict:
    """Read one .aix extension archive. Return a summary and any issues."""
    entry: dict = {
        "path": path.relative_to(root).as_posix(),
        "ok": True,
        "issues": [],
        "size_bytes": path.stat().st_size,
        "components": [],
        "permissions": [],
    }
    issues: list[str] = []
    permissions: set[str] = set()
    components: list[dict] = []
    try:
        with zipfile.ZipFile(path) as archive:
            issues.extend(_check_aia_entries(archive))
            names = set(archive.namelist())
            if not any(n.endswith("classes.jar") for n in names):
                issues.append("missing classes.jar")
            prop_names = sorted(n for n in names if n.endswith("extension.properties"))
            if not prop_names:
                issues.append("missing extension.properties")
            for prop_name in prop_names:
                raw = archive.read(prop_name)[:4096].decode("utf-8", errors="replace")
                props: dict[str, str] = {}
                for line in raw.splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, value = line.split("=", 1)
                    props[key.strip()] = value.strip()
                if props.get("type") and props["type"] != "external":
                    issues.append(f"unexpected extension type in {prop_name}: {props['type']}")
            json_names = sorted(n for n in names
                                if n == "components.json" or n.endswith("/components.json"))
            if not json_names:
                json_names = sorted(n for n in names
                                    if n == "component.json" or n.endswith("/component.json"))
            if not json_names:
                issues.append("missing components.json or component.json")
            for json_name in json_names:
                try:
                    parsed = _load_json_member(archive, json_name)
                except (ValueError, json.JSONDecodeError, OSError) as exc:
                    issues.append(f"invalid JSON in {json_name}: {exc}")
                    continue
                items = parsed if isinstance(parsed, list) else [parsed]
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    props_count = item.get("blockProperties")
                    if props_count is None:
                        props_count = item.get("properties")
                    components.append({
                        "name": str(item.get("name", "")),
                        "type": str(item.get("type", "")),
                        "version": str(item.get("version", "")),
                        "description": _clean_text(str(item.get("helpString", "") or "")),
                        "methods": len(item.get("methods") or []),
                        "properties": len(props_count or []),
                        "events": len(item.get("events") or []),
                    })
            for info_name in sorted(n for n in names
                                    if n.endswith("component_build_info.json")
                                    or n.endswith("component_build_infos.json")):
                try:
                    parsed = _load_json_member(archive, info_name)
                except (ValueError, json.JSONDecodeError, OSError):
                    continue
                info_items = parsed if isinstance(parsed, list) else [parsed]
                for info in info_items:
                    if not isinstance(info, dict):
                        continue
                    for perm in info.get("permissions") or []:
                        if isinstance(perm, str) and perm:
                            permissions.add(perm)
    except zipfile.BadZipFile:
        issues.append("not a valid .aix/zip file")
    except OSError as exc:
        issues.append(f"cannot read file: {exc}")
    entry["issues"] = issues
    entry["ok"] = not issues
    entry["components"] = components
    entry["permissions"] = sorted(permissions)
    return entry


def list_extensions(root: Path | None, directory: str | None = None,
                     query: str | None = None, limit: int = 100) -> dict:
    """Find .aix extension files under the source root and summarize them."""
    root = _require_root(root)
    start = root.resolve()
    if directory:
        candidate = (start / directory).resolve()
        try:
            candidate.relative_to(start)
        except ValueError as exc:
            raise ToolError("Directory must be inside the App Inventor source root.") from exc
        if not candidate.is_dir():
            raise ToolError(f"Directory not found: {directory}")
        start = candidate
    query_l = (query or "").strip().lower()
    limit = max(1, min(int(limit), 500))
    aix_files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(start):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            if filename.lower().endswith(".aix"):
                aix_files.append(Path(dirpath) / filename)
    results: list[dict] = []
    total = 0
    for aix_file in aix_files:
        item = _inspect_aix_file(aix_file, root.resolve())
        if query_l:
            haystack = [item["path"]]
            for comp in item["components"]:
                haystack.extend([comp["name"], comp["type"], comp["description"]])
            if not any(query_l in text.lower() for text in haystack):
                continue
        total += 1
        if len(results) < limit:
            results.append(item)
    return {
        "count": total,
        "extensions": results,
        "failed": [r["path"] for r in results if not r["ok"]],
    }


def _runtime_component_names(root: Path) -> set[str]:
    names: set[str] = set()
    runtime_dir = root / RUNTIME_REL
    if runtime_dir.is_dir():
        for java_file in runtime_dir.rglob("*.java"):
            names.add(java_file.stem)
    return names


def validate_project_dir(root: Path | None, path_str: str) -> dict:
    """Check an unpacked project folder (youngandroidproject, src, assets)."""
    root = _require_root(root)
    project_dir = Path(path_str)
    if not project_dir.is_dir():
        raise ToolError(f"Project directory not found: {path_str}")
    project_dir = project_dir.resolve()
    issues: list[str] = []
    files: list[Path] = []
    total_bytes = 0
    for dirpath, dirnames, filenames in os.walk(project_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            fp = Path(dirpath) / filename
            if fp.is_symlink():
                continue
            try:
                total_bytes += fp.stat().st_size
            except OSError:
                continue
            files.append(fp)
    if len(files) > MAX_PROJECT_FILES:
        issues.append(f"too many files in project: {len(files)} (limit {MAX_PROJECT_FILES})")
        files = files[:MAX_PROJECT_FILES]
    if total_bytes > MAX_ZIP_BYTES:
        issues.append(f"project is too large: {total_bytes} bytes")
    properties: dict[str, str] = {}
    properties_file = project_dir / "youngandroidproject" / "project.properties"
    if not properties_file.is_file():
        issues.append("missing youngandroidproject/project.properties")
    else:
        raw = properties_file.read_text(encoding="utf-8", errors="replace")[:65536]
        for line in raw.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            properties[key.strip()] = value.strip()
        if not properties.get("main"):
            issues.append("project.properties has no main= entry")
    base = project_dir / "youngandroidproject"
    source_dir = (base / (properties.get("source") or "../src")).resolve()
    assets_dir = (base / (properties.get("assets") or "../assets")).resolve()
    for label, folder in (("source", source_dir), ("assets", assets_dir)):
        if not folder.is_dir():
            issues.append(f"{label} directory not found: {folder.name}")
    screens = [f for f in files if f.suffix == ".scm"]
    blocks_files = [f for f in files if f.suffix == ".bky"]
    if not screens:
        issues.append("no screen (.scm) files found")
    component_types: set[str] = set()
    screen_list: list[str] = []
    for screen in screens:
        screen_list.append(screen.relative_to(project_dir).as_posix())
        raw = screen.read_text(encoding="utf-8", errors="replace")[:2 * 1024 * 1024]
        data = _parse_scm(raw)
        if data is None:
            issues.append(f"could not parse screen file: {screen.relative_to(project_dir).as_posix()}")
        else:
            _collect_component_types(data, component_types)
    block_count = 0
    block_list: list[str] = []
    for block_file in blocks_files:
        rel = block_file.relative_to(project_dir).as_posix()
        block_list.append(rel)
        raw = block_file.read_text(encoding="utf-8", errors="replace")[:5 * 1024 * 1024]
        try:
            tree = ET.fromstring(raw)
        except ET.ParseError:
            issues.append(f"invalid XML in block file: {rel}")
            continue
        block_count += sum(1 for el in tree.iter() if el.tag == "block" and el.get("type"))
    known = _runtime_component_names(root)
    unknown: list[str] = []
    if known:
        unknown = sorted(c for c in component_types if c not in known)
    assets: list[str] = []
    if assets_dir.is_dir():
        try:
            assets_dir.relative_to(project_dir)
            inside_assets = True
        except ValueError:
            inside_assets = False
        if inside_assets:
            assets = sorted(f.relative_to(assets_dir).as_posix()
                            for f in files if assets_dir in f.parents)
    return {
        "path": str(project_dir),
        "ok": not issues,
        "issues": issues,
        "properties": properties,
        "screens": sorted(screen_list),
        "components": sorted(component_types),
        "unknown_components": unknown,
        "block_count": block_count,
        "blocks_files": sorted(block_list),
        "assets": assets,
        "file_count": len(files),
        "total_bytes": total_bytes,
    }


def inspect_aia(path_str: str) -> dict:
    path = Path(path_str)
    if not path.is_file():
        raise ToolError(f"File not found: {path}")
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            issues = _check_aia_entries(archive)
            properties: dict[str, str] = {}
            properties_name = "youngandroidproject/project.properties"
            if properties_name not in names:
                issues.append("missing youngandroidproject/project.properties")
            else:
                raw = archive.read(properties_name)[:65536].decode("utf-8", errors="replace")
                for line in raw.splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, value = line.split("=", 1)
                    properties[key.strip()] = value.strip()
            screens = sorted(n for n in names if n.endswith(".scm"))
            blocks = sorted(n for n in names if n.endswith(".bky"))
            assets = sorted(n for n in names if n.startswith("assets/") and not n.endswith("/"))
            component_types: set[str] = set()
            block_count = 0
            for name in screens:
                raw = archive.read(name)[:2 * 1024 * 1024].decode("utf-8", errors="replace")
                data = _parse_scm(raw)
                if data is None:
                    issues.append(f"could not parse screen file: {name}")
                else:
                    _collect_component_types(data, component_types)
            for name in blocks:
                raw = archive.read(name)[:5 * 1024 * 1024].decode("utf-8", errors="replace")
                block_count += len(re.findall(r'<block\s+type="', raw))
            total_size = sum(info.file_size for info in archive.infolist())
    except zipfile.BadZipFile as exc:
        raise ToolError(f"Not a valid .aia/zip file: {exc}") from exc
    return {
        "path": str(path),
        "ok": not issues,
        "issues": issues,
        "entries": len(names),
        "screens": screens,
        "components": sorted(component_types),
        "block_count": block_count,
        "blocks_files": blocks,
        "assets": assets,
        "total_uncompressed_bytes": total_size,
        "properties": properties,
    }


def list_resources(root: Path | None) -> dict:
    """List readable MCP resources: component docs, templates, and Markdown docs."""
    resources: list[dict] = []
    if root is None:
        return {"resources": resources}
    components = list_components(root, limit=1000)["components"]
    for info in components:
        resources.append({
            "uri": f"{RESOURCE_PREFIX}components/{info['name']}",
            "name": info["name"],
            "description": info["description"][:200] or f"{info['category']} component",
            "mimeType": "application/json",
        })
    templates_dir = root / TEMPLATES_REL
    if templates_dir.is_dir():
        for tdir in sorted(p for p in templates_dir.iterdir() if p.is_dir()):
            resources.append({
                "uri": f"{RESOURCE_PREFIX}templates/{tdir.name}",
                "name": tdir.name,
                "description": f"Template folder {tdir.name}",
                "mimeType": "application/json",
            })
    docs_dir = root / DOCS_REL
    if docs_dir.is_dir():
        for md_file in sorted(docs_dir.rglob("*.md")):
            rel = md_file.relative_to(docs_dir).as_posix()
            resources.append({
                "uri": f"{RESOURCE_PREFIX}docs/{rel}",
                "name": rel,
                "description": f"Markdown doc {rel}",
                "mimeType": "text/markdown",
            })
    return {"resources": resources}


def read_resource(root: Path | None, uri: str) -> dict:
    """Read one resource by URI and return MCP resource contents."""
    root = _require_root(root)
    if not isinstance(uri, str):
        raise ToolError("Resource URI must be a string.")
    match = RESOURCE_URI_RE.match(uri)
    if not match:
        raise ToolError(f"Unknown resource URI: {uri}")
    kind, raw_ident = match.group(1), match.group(2)
    ident = urllib.parse.unquote(raw_ident)
    if kind == "components":
        payload = get_component_docs(root, ident)
        mime = "application/json"
        text = json.dumps(payload, indent=2)
    elif kind == "templates":
        payload = validate_template(root, ident)
        mime = "application/json"
        text = json.dumps(payload, indent=2)
    else:
        docs_dir = (root / DOCS_REL).resolve()
        candidate = (docs_dir / ident).resolve()
        try:
            candidate.relative_to(docs_dir)
        except ValueError as exc:
            raise ToolError("Doc path must be inside docs/markdown.") from exc
        if not candidate.is_file() or candidate.suffix != ".md":
            raise ToolError(f"Doc not found: {ident}")
        text = candidate.read_text(encoding="utf-8", errors="replace")
        mime = "text/markdown"
    return {"contents": [{"uri": uri, "mimeType": mime, "text": text}]}


TOOLS = [
    {
        "name": "list_components",
        "description": "List App Inventor components from the runtime source with category and description.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional text to match in name or description."},
                "category": {"type": "string", "description": "Optional category such as USERINTERFACE or STORAGE."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 200},
            },
        },
    },
    {
        "name": "get_component_docs",
        "description": "Get the description, class doc, and annotated methods of one component, including inherited members.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Component class name, e.g. Button."}},
            "required": ["name"],
        },
    },
    {
        "name": "search_blocks",
        "description": "Search Blockly block ids and App Inventor message strings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Text to search for."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30},
            },
            "required": ["query"],
        },
    },
    {
        "name": "list_templates",
        "description": "List built-in project templates and validate their files.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "validate_template",
        "description": "Validate one built-in template folder (JSON, images, and project zip).",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Template folder name."}},
            "required": ["name"],
        },
    },
    {
        "name": "search_docs",
        "description": "Search the Markdown documentation under docs/markdown.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Text to search for."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "list_extensions",
        "description": "Find .aix extension files in the source tree and read their component names, versions, member counts, and Android permissions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "directory": {"type": "string", "description": "Optional subfolder of the source root to search."},
                "query": {"type": "string", "description": "Optional text to match in path, component name, type, or description."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100},
            },
        },
    },
    {
        "name": "validate_project_dir",
        "description": "Check an unpacked App Inventor project folder: project.properties, screen files, block files, assets, and component types.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path to the project folder."}},
            "required": ["path"],
        },
    },
    {
        "name": "inspect_aia",
        "description": "Inspect and validate an exported .aia project zip file, including components and block count.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path to the .aia file."}},
            "required": ["path"],
        },
    },
]


WRITE_TOOLS = [
    {
        "name": "create_project_from_template",
        "description": "Create a new project folder from a built-in template inside the output folder. "
                       "Needs the server flags --allow-write and --output-dir. Never overwrites.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "template": {"type": "string", "description": "Template folder name, e.g. HelloPurr."},
                "project_name": {
                    "type": "string",
                    "description": "New project name: letters, digits, underscore; starts with a letter; max 48 chars.",
                },
            },
            "required": ["template", "project_name"],
        },
    },
    {
        "name": "export_project_to_aia",
        "description": "Zip a checked project folder into an .aia file inside the output folder. "
                       "Needs the server flags --allow-write and --output-dir. Never overwrites.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the unpacked project folder."},
                "name": {
                    "type": "string",
                    "description": "Archive name: letters, digits, underscore; starts with a letter; max 48 chars. "
                                   "Default: the project name when it is valid, else mcpExport.",
                },
            },
            "required": ["path"],
        },
    },
]

BUILD_TOOLS = [
    {
        "name": "build_from_zip",
        "description": "Send a project zip to a running App Inventor build server (started with --debug) "
                       "and save the returned build result zip inside the output folder. Needs write mode "
                       "and a build server URL. Never overwrites.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the project zip file (App Inventor source zip format)."},
                "name": {
                    "type": "string",
                    "description": "Build name: letters, digits, underscore; starts with a letter; max 48 chars. Default mcpBuild.",
                },
            },
            "required": ["path"],
        },
    },
]

PROJECT_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,47}$")
AUDIT_LOG_NAME = ".mcp-audit.log"
MAX_TEMPLATE_ENTRIES = 2000


def available_tools(write_root: Path | None,
                    build_config: BuildServerConfig | None = None) -> list[dict]:
    """Return the tool list. Write tools appear only when write mode is on."""
    tools = list(TOOLS)
    if write_root is not None:
        tools += WRITE_TOOLS
        if build_config is not None:
            tools += BUILD_TOOLS
    return tools


def _append_audit(write_root: Path, entry: dict) -> None:
    """Append one JSON line to the audit log inside the output folder."""
    record = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    record.update(entry)
    try:
        with (write_root / AUDIT_LOG_NAME).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    except OSError:
        pass


def _set_project_name(properties_file: Path, project_name: str) -> None:
    """Set or add name= in project.properties."""
    lines = properties_file.read_text(encoding="utf-8", errors="replace").splitlines()
    replaced = False
    out: list[str] = []
    for line in lines:
        if line.strip().startswith("name=") and not replaced:
            out.append("name=" + project_name)
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append("name=" + project_name)
    properties_file.write_text("\n".join(out) + "\n", encoding="utf-8")


def create_project_from_template(root: Path | None, write_root: Path | None,
                                 template: str, project_name: str) -> dict:
    """Extract a built-in template zip into write_root/<project_name> and check the result."""
    root = _require_root(root)
    if write_root is None:
        raise ToolError("Write tools are disabled. Start the server with --allow-write --output-dir <folder>.")
    write_root = write_root.resolve()
    audit: dict = {"tool": "create_project_from_template", "template": str(template),
                   "project": str(project_name), "ok": False}
    target: Path | None = None
    created_target = False
    try:
        if not PROJECT_NAME_RE.fullmatch(project_name or ""):
            raise ToolError(
                "Project name must start with a letter, use only letters, digits, and underscore, and be 1 to 48 chars."
            )
        if not re.fullmatch(r"[A-Za-z0-9_-]+", template or ""):
            raise ToolError("Template name must contain only letters, digits, dash, underscore.")
        check = validate_template(root, template)
        if not check["ok"]:
            raise ToolError("Template failed checks: " + "; ".join(check["issues"]))
        tdir = root / TEMPLATES_REL / template
        zip_files = sorted(tdir.glob("*.zip"))
        if len(zip_files) != 1:
            raise ToolError(f"Template must have exactly one .zip file, found {len(zip_files)}.")
        target = (write_root / project_name).resolve()
        if target.parent != write_root:
            raise ToolError("Target folder must be directly inside the output folder.")
        if target.exists():
            raise ToolError(f"Target already exists: {target}")
        target.mkdir(parents=True, exist_ok=False)
        created_target = True
        audit["target"] = str(target)
        with zipfile.ZipFile(zip_files[0]) as archive:
            infos = archive.infolist()
            issues = _check_aia_entries(archive)
            if issues:
                raise ToolError("Template zip has issues: " + "; ".join(issues))
            if len(infos) > MAX_TEMPLATE_ENTRIES:
                raise ToolError(f"Template zip has too many entries: {len(infos)}")
            for info in infos:
                name = info.filename
                if name.endswith("/"):
                    continue
                dest = (target / name).resolve()
                try:
                    dest.relative_to(target)
                except ValueError as exc:
                    raise ToolError(f"Unsafe path in template zip: {name}") from exc
                dest.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, dest.open("wb") as sink:
                    while True:
                        chunk = source.read(1024 * 1024)
                        if not chunk:
                            break
                        sink.write(chunk)
        properties_file = target / "youngandroidproject" / "project.properties"
        if not properties_file.is_file():
            raise ToolError("Template zip has no youngandroidproject/project.properties")
        _set_project_name(properties_file, project_name)
        result = validate_project_dir(root, str(target))
        audit["ok"] = bool(result["ok"])
        if not result["ok"]:
            audit["error"] = "; ".join(result["issues"])
        audit["files"] = result["file_count"]
        return {
            "created": True,
            "template": template,
            "path": result["path"],
            "ok": result["ok"],
            "issues": result["issues"],
            "properties": result["properties"],
            "screens": result["screens"],
            "components": result["components"],
            "unknown_components": result["unknown_components"],
            "block_count": result["block_count"],
            "assets": result["assets"],
            "file_count": result["file_count"],
            "total_bytes": result["total_bytes"],
        }
    except ToolError as exc:
        audit["error"] = str(exc)
        if created_target and target is not None and target.is_dir():
            shutil.rmtree(target, ignore_errors=True)
        raise
    finally:
        if "target" not in audit:
            audit["target"] = str((write_root / str(project_name)).resolve())
        _append_audit(write_root, audit)


def _collect_export_files(project_dir: Path) -> list[Path]:
    """List project files for export, with the same skips as validate_project_dir."""
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(project_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            fp = Path(dirpath) / filename
            if fp.is_symlink() or filename == AUDIT_LOG_NAME:
                continue
            files.append(fp)
    return files


def export_project_to_aia(root: Path | None, write_root: Path | None,
                          path_str: str, name: str = "") -> dict:
    """Zip a checked project folder into a new .aia file in the output folder."""
    root = _require_root(root)
    if write_root is None:
        raise ToolError("Write tools are disabled. Start the server with --allow-write --output-dir <folder>.")
    write_root = write_root.resolve()
    audit: dict = {"tool": "export_project_to_aia", "project": str(path_str), "ok": False}
    target: Path | None = None
    skip_audit = False
    try:
        if not path_str:
            raise ToolError("Project folder path is required.")
        check = validate_project_dir(root, path_str)
        project_dir = Path(check["path"])
        audit["source"] = str(project_dir)
        if not check["ok"]:
            raise ToolError("Project folder failed checks: " + "; ".join(check["issues"]))
        proposed = (name or "").strip()
        if not proposed:
            project_name = str(check["properties"].get("name", "")).strip()
            proposed = project_name if PROJECT_NAME_RE.fullmatch(project_name) else "mcpExport"
        if not PROJECT_NAME_RE.fullmatch(proposed):
            raise ToolError(
                "Archive name must start with a letter, use only letters, digits, and underscore, and be 1 to 48 chars."
            )
        audit["name"] = proposed
        try:
            write_root.relative_to(project_dir)
        except ValueError:
            pass
        else:
            skip_audit = True
            raise ToolError("Output folder must be outside the project folder.")
        files = _collect_export_files(project_dir)
        if not files:
            raise ToolError("Project folder has no files to export.")
        if len(files) > MAX_PROJECT_FILES:
            raise ToolError(f"Project folder has too many files: {len(files)} (limit {MAX_PROJECT_FILES})")
        total_bytes = 0
        for fp in files:
            try:
                total_bytes += fp.stat().st_size
            except OSError as exc:
                raise ToolError(f"Cannot read project file: {fp.name}") from exc
        if total_bytes > MAX_ZIP_BYTES:
            raise ToolError("Project folder is too large to export.")
        index = 0
        while True:
            suffix = "" if index == 0 else f"-{index}"
            candidate = (write_root / f"{proposed}{suffix}.aia").resolve()
            if candidate.parent != write_root:
                raise ToolError("Archive must be directly inside the output folder.")
            try:
                archive = zipfile.ZipFile(candidate, "x", zipfile.ZIP_DEFLATED)
                target = candidate
                break
            except FileExistsError:
                index += 1
                if index > 1000:
                    raise ToolError("Too many existing archives with this name.")
        audit["target"] = str(target)
        written = 0
        try:
            with archive:
                for fp in files:
                    if fp.is_symlink():
                        continue
                    rel = fp.relative_to(project_dir).as_posix()
                    archive.write(fp, rel)
                    written += 1
        except Exception:
            try:
                target.unlink()
            except OSError:
                pass
            raise
        size = target.stat().st_size
        digest = hashlib.sha256()
        with target.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        sha256 = digest.hexdigest()
        info = inspect_aia(str(target))
        if not info["ok"]:
            try:
                target.unlink()
            except OSError:
                pass
            raise ToolError("Exported .aia failed checks: " + "; ".join(info["issues"]))
        audit["ok"] = True
        audit["files"] = written
        audit["bytes"] = size
        audit["sha256"] = sha256
        return {
            "exported": True,
            "name": proposed,
            "source": str(project_dir),
            "path": str(target),
            "bytes": size,
            "sha256": sha256,
            "file_count": written,
            "ok": info["ok"],
            "issues": info["issues"],
            "properties": info["properties"],
            "screens": info["screens"],
            "components": info["components"],
            "block_count": info["block_count"],
            "blocks_files": info["blocks_files"],
            "assets": info["assets"],
        }
    except ToolError as exc:
        audit["error"] = str(exc)
        raise
    except Exception as exc:
        audit["error"] = str(exc)
        if target is not None:
            try:
                target.unlink()
            except OSError:
                pass
        raise ToolError(f"Export failed: {exc}") from exc
    finally:
        if "target" not in audit and target is not None:
            audit["target"] = str(target)
        if not skip_audit:
            _append_audit(write_root, audit)


def build_from_zip(write_root: Path | None, build_config: BuildServerConfig | None,
                   path_arg: str, name: str = "mcpBuild") -> dict:
    """Send a project zip to the build server and save the result zip in the output folder."""
    if build_config is None:
        raise ToolError("Build tool is disabled. Start the server with --buildserver-url or set APP_INVENTOR_BUILDSERVER_URL.")
    if write_root is None:
        raise ToolError("Build tool needs write mode. Start the server with --allow-write --output-dir <folder>.")
    write_root = write_root.resolve()
    name = (name or "mcpBuild").strip() or "mcpBuild"
    audit: dict = {"tool": "build_from_zip", "name": name, "server": build_config.url, "ok": False}
    target: Path | None = None
    try:
        if not PROJECT_NAME_RE.fullmatch(name):
            raise ToolError(
                "Build name must start with a letter, use only letters, digits, and underscore, and be 1 to 48 chars."
            )
        if not path_arg:
            raise ToolError("Project zip path is required.")
        zip_path = Path(str(path_arg)).expanduser()
        if not zip_path.is_file():
            raise ToolError(f"Project zip not found: {path_arg}")
        if not zipfile.is_zipfile(zip_path):
            raise ToolError(f"Project file is not a zip archive: {path_arg}")
        size = zip_path.stat().st_size
        if size <= 0:
            raise ToolError("Project zip is empty.")
        if size > MAX_BUILD_ZIP_BYTES:
            raise ToolError("Project zip is larger than the 100 MB limit.")
        audit["source"] = str(zip_path.resolve())
        audit["source_bytes"] = size
        data = zip_path.read_bytes()

        query = urllib.parse.urlencode({"uname": name, "ext": "apk"})
        url = build_config.url + "/build-all-from-zip?" + query
        headers = {
            "Content-Type": "application/zip",
            "Accept": "application/zip",
            "User-Agent": "app-inventor-next-mcp/" + VERSION,
        }
        if build_config.password:
            headers["Authorization"] = "Password " + build_config.password
        request = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=build_config.timeout) as response:
                status = getattr(response, "status", 200)
                content_type = response.headers.get("Content-Type", "")
                body = response.read(MAX_BUILD_RESULT_BYTES + 1)
        except urllib.error.HTTPError as exc:
            detail = exc.read(4096).decode("utf-8", "replace").strip()
            raise ToolError(f"Build server returned HTTP {exc.code}: {detail or exc.reason}") from exc
        except urllib.error.URLError as exc:
            raise ToolError(f"Cannot reach build server at {build_config.url}: {exc.reason}") from exc
        except TimeoutError as exc:
            raise ToolError(f"Build server did not answer within {build_config.timeout} seconds.") from exc
        if status < 200 or status >= 300:
            raise ToolError(f"Build server returned HTTP {status}.")
        if not body:
            raise ToolError("Build server returned an empty reply.")
        if len(body) > MAX_BUILD_RESULT_BYTES:
            raise ToolError("Build result is larger than the 200 MB limit.")
        if not body.startswith(b"PK\x03\x04"):
            preview = body[:200].decode("utf-8", "replace").strip()
            raise ToolError("Build server did not return a zip file: " + (preview or content_type or "unknown reply"))

        sink = None
        for index in range(1000):
            suffix = "" if index == 0 else f"-{index}"
            candidate = (write_root / f"{name}-build{suffix}.zip").resolve()
            if candidate.parent != write_root:
                raise ToolError("Build result path must be directly inside the output folder.")
            try:
                sink = candidate.open("xb")
                target = candidate
                break
            except FileExistsError:
                continue
        if target is None or sink is None:
            raise ToolError("Too many build result files with this name.")
        try:
            with sink:
                sink.write(body)
        except OSError:
            try:
                target.unlink()
            except OSError:
                pass
            raise

        digest = hashlib.sha256(body).hexdigest()
        audit["ok"] = True
        audit["target"] = str(target)
        audit["result_bytes"] = len(body)
        audit["sha256"] = digest
        audit["content_type"] = content_type
        return {
            "saved": True,
            "name": name,
            "server": build_config.url,
            "path": str(target),
            "bytes": len(body),
            "sha256": digest,
            "http_status": status,
            "content_type": content_type,
        }
    except ToolError as exc:
        audit["error"] = str(exc)
        raise
    except Exception as exc:
        audit["error"] = str(exc)
        raise ToolError(f"Build request failed: {exc}") from exc
    finally:
        if "target" not in audit and target is not None:
            audit["target"] = str(target)
        _append_audit(write_root, audit)


def call_tool(root: Path | None, name: str, arguments: dict,
              write_root: Path | None = None,
              build_config: BuildServerConfig | None = None) -> dict:
    args = arguments or {}
    if name == "build_from_zip":
        return build_from_zip(write_root, build_config, args.get("path", ""),
                              args.get("name", "mcpBuild"))
    if name == "create_project_from_template":
        if write_root is None:
            raise ToolError("Write tools are disabled. Start the server with --allow-write --output-dir <folder>.")
        return create_project_from_template(root, write_root, args.get("template", ""),
                                            args.get("project_name", ""))
    if name == "export_project_to_aia":
        if write_root is None:
            raise ToolError("Write tools are disabled. Start the server with --allow-write --output-dir <folder>.")
        return export_project_to_aia(root, write_root, args.get("path", ""), args.get("name", ""))
    if name == "list_components":
        return list_components(root, args.get("query"), args.get("category"), int(args.get("limit", 200)))
    if name == "get_component_docs":
        return get_component_docs(root, args.get("name", ""))
    if name == "search_blocks":
        return search_blocks(root, args.get("query", ""), int(args.get("limit", 30)))
    if name == "list_templates":
        return list_templates(root)
    if name == "validate_template":
        return validate_template(root, args.get("name", ""))
    if name == "search_docs":
        return search_docs(root, args.get("query", ""), int(args.get("limit", 10)))
    if name == "list_extensions":
        return list_extensions(root, args.get("directory"), args.get("query"), int(args.get("limit", 100)))
    if name == "validate_project_dir":
        return validate_project_dir(root, args.get("path", ""))
    if name == "inspect_aia":
        return inspect_aia(args.get("path", ""))
    raise ToolError(f"Unknown tool: {name}")


def handle_message(root: Path | None, message: dict,
                   write_root: Path | None = None,
                   build_config: BuildServerConfig | None = None) -> dict | None:
    """Handle one JSON-RPC message. Return a response, or None for notifications."""
    method = message.get("method")
    msg_id = message.get("id")
    is_notification = msg_id is None
    params = message.get("params") or {}
    if method == "initialize":
        instructions = "Read-only tools and resources for App Inventor-NEXT components, blocks, extensions, templates, docs, .aia files, and project folders."
        if write_root is not None:
            instructions += " Write mode is on: create_project_from_template and export_project_to_aia write only inside the output folder and log each call."
            if build_config is not None:
                instructions += " build_from_zip sends a project zip to " + build_config.url + " and saves the build result inside the output folder."
        result = {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {
                "tools": {"listChanged": False},
                "resources": {"subscribe": False, "listChanged": False},
            },
            "serverInfo": {"name": SERVER_NAME, "version": VERSION},
            "instructions": instructions,
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": available_tools(write_root, build_config)}
    elif method == "resources/list":
        result = list_resources(root)
    elif method == "resources/templates/list":
        result = {"resourceTemplates": []}
    elif method == "resources/read":
        uri = params.get("uri", "")
        try:
            result = read_resource(root, uri)
        except ToolError as exc:
            if is_notification:
                return None
            return {"jsonrpc": "2.0", "id": msg_id,
                    "error": {"code": -32002, "message": str(exc)}}
    elif method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments") or {}
        try:
            output = call_tool(root, tool_name, arguments, write_root, build_config)
            result = {
                "content": [{"type": "text", "text": json.dumps(output, indent=2)}],
                "isError": False,
            }
        except ToolError as exc:
            result = {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}
    elif method in ("notifications/initialized", "notifications/cancelled"):
        return None
    else:
        if is_notification:
            return None
        return {"jsonrpc": "2.0", "id": msg_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"}}
    if is_notification:
        return None
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def serve(root: Path | None, write_root: Path | None = None,
          build_config: BuildServerConfig | None = None) -> None:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response = {"jsonrpc": "2.0", "id": None,
                        "error": {"code": -32700, "message": "Parse error"}}
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
            continue
        if not isinstance(message, dict):
            continue
        response = handle_message(root, message, write_root, build_config)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="App Inventor-NEXT MCP server")
    parser.add_argument("--root", help="Path to the appinventor source directory")
    parser.add_argument("--check-templates", action="store_true",
                        help="Validate all built-in templates and exit")
    parser.add_argument("--version", action="store_true", help="Print the version and exit")
    parser.add_argument("--allow-write", action="store_true",
                        help="Enable write tools. Needs --output-dir. Off by default.")
    parser.add_argument("--output-dir",
                        help="Only folder where write tools may create files. Needs --allow-write.")
    parser.add_argument("--buildserver-url",
                        help="URL of a running build server, for build_from_zip. "
                             "Or set APP_INVENTOR_BUILDSERVER_URL.")
    parser.add_argument("--buildserver-password",
                        help="Build server password. Prefer APP_INVENTOR_BUILDSERVER_PASSWORD to keep it out of the process list.")
    args = parser.parse_args(argv)
    if args.version:
        print(VERSION)
        return 0
    if args.allow_write and not args.output_dir:
        print("--allow-write needs --output-dir.", file=sys.stderr)
        return 2
    if args.output_dir and not args.allow_write:
        print("--output-dir needs --allow-write.", file=sys.stderr)
        return 2
    root = find_root(args.root)
    if args.check_templates:
        if root is None:
            print("App Inventor source root not found. Pass --root.", file=sys.stderr)
            return 2
        report = list_templates(root)
        print(json.dumps(report, indent=2))
        return 0 if all(t["ok"] for t in report["templates"]) else 1
    if args.root and root is None:
        print(f"Not an App Inventor source root: {args.root}", file=sys.stderr)
        return 2
    write_root: Path | None = None
    if args.allow_write:
        write_root = Path(args.output_dir).expanduser().resolve()
        if not write_root.is_dir():
            print(f"Output folder not found: {write_root}", file=sys.stderr)
            return 2
    build_url = args.buildserver_url or os.environ.get("APP_INVENTOR_BUILDSERVER_URL", "")
    build_password = args.buildserver_password or os.environ.get("APP_INVENTOR_BUILDSERVER_PASSWORD", "")
    build_config: BuildServerConfig | None = None
    if build_url:
        try:
            normalized_url = _normalize_buildserver_url(build_url)
        except ToolError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        build_config = BuildServerConfig(url=normalized_url, password=build_password or "")
    elif build_password:
        print("Build server password needs --buildserver-url or APP_INVENTOR_BUILDSERVER_URL.", file=sys.stderr)
        return 2
    if sys.stdin.isatty():
        print(f"App Inventor-NEXT MCP server {VERSION}")
        if root is None:
            print("Source root: not found. Pass --root <path> or set APP_INVENTOR_ROOT.")
        else:
            print(f"Source root: {root}")
        if write_root is not None:
            print(f"Write folder: {write_root}")
        print("This is an MCP server. It talks to AI tools over stdin/stdout.")
        print("Add it to your MCP client (Claude Desktop, VS Code, Cursor, and others) as a server.")
        print("Use --check-templates to check all built-in templates from a command prompt.")
        print("Press Enter to close this window...")
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            pass
        return 0
    serve(root, write_root, build_config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
