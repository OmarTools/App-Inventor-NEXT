#!/usr/bin/env python3
"""Create a built-in template folder from an .aia project and metadata.

This tool uses only the Python standard library. It copies the project as
<Name>.zip, writes <Name>.json, adds the screenshots, and runs the same
checks as the MCP server's validate_template tool.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MCP_DIR = HERE.parent / "mcp"
if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))
import appinventor_mcp as mcp  # noqa: E402

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
IMAGE_FIELDS = ("screenshot", "thumbnail", "screenshotDark")


class TemplateError(Exception):
    """A problem that stops template creation."""


def _check_image(path: Path, label: str) -> str:
    if not path.is_file():
        raise TemplateError(f"{label} file not found: {path}")
    suffix = path.suffix.lower()
    if suffix not in IMAGE_SUFFIXES:
        raise TemplateError(f"{label} must be PNG, JPEG, GIF, or WebP: {path}")
    return suffix


def create_template(templates_dir: Path, aia: Path, metadata: Path,
                    screenshot: Path, thumbnail: Path,
                    screenshot_dark: Path | None = None) -> Path:
    """Create one template folder and return its path.

    Raises TemplateError when an input is bad, the folder exists, or the
    result fails template checks. A failed result is removed again.
    """
    if not templates_dir.is_dir():
        raise TemplateError(f"templates folder not found: {templates_dir}")
    if not metadata.is_file():
        raise TemplateError(f"metadata file not found: {metadata}")
    try:
        data = json.loads(metadata.read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise TemplateError(f"cannot read metadata JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise TemplateError("metadata JSON must contain an object")
    name = data.get("name")
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        raise TemplateError(
            "metadata name must be 1-64 letters, digits, dash, underscore, "
            "and must start with a letter or digit")
    if not aia.is_file():
        raise TemplateError(f"project file not found: {aia}")
    if aia.suffix.lower() not in (".aia", ".zip"):
        raise TemplateError("project file must be an .aia or .zip file")
    if "screenshotDark" in data and screenshot_dark is None:
        raise TemplateError(
            "metadata lists screenshotDark; pass --screenshot-dark")
    shot_suffix = _check_image(screenshot, "screenshot")
    thumb_suffix = _check_image(thumbnail, "thumbnail")
    dark_suffix = (_check_image(screenshot_dark, "screenshotDark")
                   if screenshot_dark is not None else None)

    out = templates_dir / name
    if out.exists():
        raise TemplateError(f"template folder already exists: {out}")
    meta = {key: value for key, value in data.items() if key not in IMAGE_FIELDS}
    meta["screenshot"] = "screenshot" + shot_suffix
    meta["thumbnail"] = "thumbnail" + thumb_suffix
    if dark_suffix is not None:
        meta["screenshotDark"] = "screenshot-dark" + dark_suffix
    out.mkdir()
    try:
        shutil.copyfile(aia, out / (name + ".zip"))
        shutil.copyfile(screenshot, out / meta["screenshot"])
        shutil.copyfile(thumbnail, out / meta["thumbnail"])
        if dark_suffix is not None:
            shutil.copyfile(screenshot_dark, out / meta["screenshotDark"])
        (out / (name + ".json")).write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        issues = mcp.template_issues(out)
        if issues:
            raise TemplateError(
                "template did not pass checks:\n- " + "\n- ".join(issues))
    except Exception:
        shutil.rmtree(out, ignore_errors=True)
        raise
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create a built-in App Inventor template folder.")
    parser.add_argument("--templates-dir", required=True, type=Path,
                        help="Path to appengine/war/templates")
    parser.add_argument("--aia", required=True, type=Path,
                        help="Project export (.aia) or project .zip")
    parser.add_argument("--metadata", required=True, type=Path,
                        help="JSON file with the template fields")
    parser.add_argument("--screenshot", required=True, type=Path,
                        help="Main screenshot image")
    parser.add_argument("--thumbnail", required=True, type=Path,
                        help="Small preview image")
    parser.add_argument("--screenshot-dark", type=Path,
                        help="Optional dark mode screenshot")
    args = parser.parse_args(argv)
    try:
        out = create_template(args.templates_dir, args.aia, args.metadata,
                              args.screenshot, args.thumbnail,
                              args.screenshot_dark)
    except TemplateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"created {out}")
    print("Next: run validate_template or --check-templates, test the "
          "template in Companion, and check a packaged build.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
