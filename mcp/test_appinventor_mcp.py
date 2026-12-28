#!/usr/bin/env python3
"""Tests for the App Inventor-NEXT MCP server (standard library only)."""

from __future__ import annotations

import hashlib
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import appinventor_mcp as mcp  # noqa: E402

PNG_BYTES = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"
             + b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
             + b"\x00\x00\x00\x00")

COMPONENT_JAVA = '''package com.google.appinventor.components.runtime;
/**
 * A test button.
 */
@DesignerComponent(version = 7,
    category = ComponentCategory.USERINTERFACE,
    description = "Test <b>button</b> " + "component.")
public class TestButton extends ButtonBase {
  @SimpleFunction(description = "Click it")
  public void DoClick() {}
  @SimpleProperty(description = "Is enabled")
  public boolean Enabled() { return true; }
  @SimpleEvent(description = "Clicked")
  public void Clicked() {}
}
'''


def write_aia(path: Path, extra_entries: dict[str, str] | None = None) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("youngandroidproject/project.properties",
                         "main=appinventor.ai_test.Screen1\nname=TestProject\n"
                         "assets=../assets\nsource=../src\nbuild=../build\n"
                         "sizing=Responsive\n")
        archive.writestr(
            "src/appinventor/ai_test/Screen1.scm",
            "#|\n$JSON\n" + json.dumps({
                "Source": "Form",
                "Properties": {
                    "$Name": "Screen1", "$Type": "Form",
                    "$Components": [
                        {"$Name": "Button1", "$Type": "Button"},
                        {"$Name": "Sound1", "$Type": "Sound"},
                    ],
                },
            }) + "\n|#\n",
        )
        archive.writestr(
            "src/appinventor/ai_test/Screen1.bky",
            '<xml><block type="Button1_Click"><block type="Sound1_Play"/></block></xml>',
        )
        archive.writestr("assets/hello.txt", "hi")
        for name, data in (extra_entries or {}).items():
            archive.writestr(name, data)


class MockBuildHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        self.server.requests.append({
            "path": self.path,
            "authorization": self.headers.get("Authorization"),
            "content_type": self.headers.get("Content-Type"),
            "body": body,
        })
        payload = self.server.payload
        self.send_response(self.server.code)
        self.send_header("Content-Type", self.server.content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args) -> None:
        pass


class McpServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tempdir = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tempdir.name) / "appinventor"
        runtime = cls.root / mcp.RUNTIME_REL
        runtime.mkdir(parents=True)
        (runtime / "TestButton.java").write_text(COMPONENT_JAVA, encoding="utf-8")
        (runtime / "Helper.java").write_text("class Helper {}", encoding="utf-8")
        (runtime / "Form.java").write_text("class Form {}", encoding="utf-8")
        blocks = cls.root / mcp.BLOCKS_REL
        blocks.mkdir(parents=True)
        (blocks / "control.js").write_text(
            "Blockly.Blocks['controls_if'] = {};\nBlockly.Blocks['controls_while'] = {};\n",
            encoding="utf-8")
        messages = cls.root / mcp.MESSAGES_REL
        messages.parent.mkdir(parents=True)
        messages.write_text(json.dumps({
            "@metadata": {"locale": "en"},
            "Blockly.Msg.CONTROLS_IF_MSG_IF": "if",
            "Blockly.Msg.LISTS_CREATE": "create empty list",
        }), encoding="utf-8")
        good = cls.root / mcp.TEMPLATES_REL / "Good"
        good.mkdir(parents=True)
        (good / "Good.json").write_text(json.dumps({
            "name": "Good", "subtitle": "A good template",
            "description": "Works", "screenshot": "screenshot.png",
            "thumbnail": "thumbnail.png", "id": "good-template",
            "category": "Education", "tags": ["starter", "quiz"],
            "level": "Beginner", "minutes": 30,
            "components": ["Button", "Label"], "backend": "TinyDB",
            "monetization": "none", "requires": ["Ads"],
            "appTheme": "light", "screenshotDark": "screenshot-dark.png",
            "screenshots": ["screen2.png"],
            "version": "1.0.0", "updated": "2026-12-28",
            "languages": ["en"], "license": "CC-BY-4.0",
            "variant": "Starter",
        }), encoding="utf-8")
        (good / "screenshot.png").write_bytes(PNG_BYTES)
        (good / "thumbnail.png").write_bytes(PNG_BYTES)
        (good / "screenshot-dark.png").write_bytes(PNG_BYTES)
        (good / "screen2.png").write_bytes(PNG_BYTES)
        write_aia(good / "Good.zip")
        bad = cls.root / mcp.TEMPLATES_REL / "Bad"
        bad.mkdir(parents=True)
        (bad / "Bad.json").write_text(json.dumps({
            "name": "Other", "subtitle": "", "description": "Broken",
            "screenshot": "missing.png", "thumbnail": "thumbnail.png",
        }), encoding="utf-8")
        (bad / "thumbnail.png").write_bytes(PNG_BYTES)
        (bad / "Bad.zip").write_bytes(b"not a zip")
        evil = cls.root / mcp.TEMPLATES_REL / "Evil"
        evil.mkdir(parents=True)
        (evil / "Evil.json").write_text(json.dumps({
            "name": "Evil", "subtitle": "Unsafe zip",
            "description": "Has a path outside the project", "screenshot": "screenshot.png",
            "thumbnail": "thumbnail.png",
        }), encoding="utf-8")
        (evil / "screenshot.png").write_bytes(PNG_BYTES)
        (evil / "thumbnail.png").write_bytes(PNG_BYTES)
        with zipfile.ZipFile(evil / "Evil.zip", "w") as archive:
            archive.writestr("youngandroidproject/project.properties",
                             "main=appinventor.ai_test.Screen1\n")
            archive.writestr("../evil.txt", "x")
        docs_dir = cls.root / mcp.DOCS_REL / "pages"
        docs_dir.mkdir(parents=True)
        (docs_dir / "buttons.md").write_text(
            "# Buttons\n\nA Button lets the user tap.\nAnother line about Button text.\n",
            encoding="utf-8")
        cls.aia = Path(cls.tempdir.name) / "project.aia"
        write_aia(cls.aia)
        cls.bad_aia = Path(cls.tempdir.name) / "bad.aia"
        write_aia(cls.bad_aia, {"../evil.txt": "x"})
        ext_dir = cls.root / "extensions"
        ext_dir.mkdir(parents=True)
        with zipfile.ZipFile(ext_dir / "TestExt.aix", "w") as archive:
            archive.writestr("com.example.test/extension.properties", "type=external\n")
            archive.writestr("com.example.test/classes.jar", b"jar")
            archive.writestr("com.example.test/components.json", json.dumps([
                {
                    "name": "TestExt", "type": "com.example.test.TestExt", "version": "2",
                    "helpString": "An <b>extension</b>.", "methods": [{"name": "A"}],
                    "blockProperties": [{"name": "P"}, {"name": "Q"}],
                    "events": [{"name": "E"}],
                },
                {
                    "name": "Second", "type": "com.example.test.Second", "version": "1",
                    "helpString": "", "methods": [], "properties": [], "events": [],
                },
            ]))
            archive.writestr("com.example.test/files/component_build_info.json",
                             json.dumps([{"permissions": ["android.permission.CAMERA"]}]))
        (ext_dir / "Broken.aix").write_bytes(b"not a zip")
        cls.good_project = Path(cls.tempdir.name) / "GoodProject"
        (cls.good_project / "youngandroidproject").mkdir(parents=True)
        (cls.good_project / "youngandroidproject" / "project.properties").write_text(
            "main=appinventor.ai_test.Screen1\nname=GoodProject\nassets=../assets\n"
            "source=../src\nbuild=../build\n", encoding="utf-8")
        project_src = cls.good_project / "src" / "appinventor" / "ai_test"
        project_src.mkdir(parents=True)
        (project_src / "Screen1.scm").write_text(
            "#|\n$JSON\n" + json.dumps({
                "Source": "Form",
                "Properties": {
                    "$Name": "Screen1", "$Type": "Form",
                    "$Components": [
                        {"$Name": "TestButton1", "$Type": "TestButton"},
                        {"$Name": "Mystery1", "$Type": "Mystery"},
                    ],
                },
            }) + "\n|#\n", encoding="utf-8")
        (project_src / "Screen1.bky").write_text(
            '<xml><block type="TestButton1_Click"><block type="TestButton1_DoClick"/></block></xml>',
            encoding="utf-8")
        (cls.good_project / "assets").mkdir()
        (cls.good_project / "assets" / "hello.txt").write_text("hi", encoding="utf-8")
        cls.bad_project = Path(cls.tempdir.name) / "BadProject"
        (cls.bad_project / "src").mkdir(parents=True)
        (cls.bad_project / "src" / "Screen1.scm").write_text("broken", encoding="utf-8")
        (cls.bad_project / "src" / "Screen1.bky").write_text("<xml><block", encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tempdir.cleanup()

    def test_list_components(self) -> None:
        result = mcp.list_components(self.root)
        self.assertEqual(result["count"], 1)
        button = result["components"][0]
        self.assertEqual(button["name"], "TestButton")
        self.assertEqual(button["category"], "USERINTERFACE")
        self.assertEqual(button["description"], "Test button component.")
        self.assertEqual(mcp.list_components(self.root, query="nothing")["count"], 0)

    def test_get_component_docs(self) -> None:
        docs = mcp.get_component_docs(self.root, "TestButton")
        self.assertIn("Test button", docs["description"])
        self.assertIn("A test button.", docs["class_doc"])
        self.assertEqual(docs["functions"], ["DoClick"])
        self.assertEqual(docs["properties"], ["Enabled"])
        self.assertEqual(docs["events"], ["Clicked"])
        with self.assertRaises(mcp.ToolError):
            mcp.get_component_docs(self.root, "../TestButton")

    def test_search_blocks(self) -> None:
        result = mcp.search_blocks(self.root, "control")
        ids = [b["id"] for b in result["blocks"]]
        self.assertEqual(ids, ["controls_if", "controls_while"])
        self.assertTrue(any("CONTROLS_IF" in m["key"] for m in result["messages"]))
        list_result = mcp.search_blocks(self.root, "empty list")
        self.assertTrue(any(m["key"] == "Blockly.Msg.LISTS_CREATE" for m in list_result["messages"]))

    def test_templates(self) -> None:
        report = mcp.list_templates(self.root)
        by_folder = {t["folder"]: t for t in report["templates"]}
        self.assertTrue(by_folder["Good"]["ok"])
        self.assertFalse(by_folder["Bad"]["ok"])
        issues = by_folder["Bad"]["issues"]
        self.assertTrue(any("name" in issue for issue in issues))
        self.assertTrue(any("screenshot" in issue for issue in issues))
        self.assertTrue(any("zip" in issue for issue in issues))
        self.assertTrue(mcp.validate_template(self.root, "Good")["ok"])
        self.assertFalse(mcp.validate_template(self.root, "Bad")["ok"])
        good = by_folder["Good"]
        self.assertEqual(good["id"], "good-template")
        self.assertEqual(good["tags"], ["starter", "quiz"])
        self.assertEqual(good["level"], "Beginner")
        self.assertEqual(good["minutes"], 30)
        self.assertEqual(good["backend"], "TinyDB")
        self.assertEqual(good["screenshotDark"], "screenshot-dark.png")
        self.assertEqual(good["screenshots"], ["screen2.png"])
        self.assertEqual(good["languages"], ["en"])
        self.assertEqual(good["license"], "CC-BY-4.0")
        self.assertEqual(good["variant"], "Starter")
        meta = self.root / mcp.TEMPLATES_REL / "BadMeta"
        meta.mkdir()
        (meta / "BadMeta.json").write_text(json.dumps({
            "name": "BadMeta", "subtitle": "Bad metadata",
            "description": "Has wrong optional fields", "screenshot": "screenshot.png",
            "thumbnail": "thumbnail.png", "level": "Expert", "minutes": -5,
            "tags": "one,two", "requires": [""],
            "screenshotDark": "missing-dark.png",
            "screenshots": ["missing2.png"],
            "variant": "Partial",
        }), encoding="utf-8")
        (meta / "screenshot.png").write_bytes(PNG_BYTES)
        (meta / "thumbnail.png").write_bytes(PNG_BYTES)
        write_aia(meta / "BadMeta.zip")
        try:
            bad_meta = mcp.validate_template(self.root, "BadMeta")
            self.assertFalse(bad_meta["ok"])
            joined = " ".join(bad_meta["issues"])
            for text in ("level", "minutes", "tags", "requires", "screenshotDark",
                         "screenshots", "variant"):
                self.assertIn(text, joined)
        finally:
            for item in meta.iterdir():
                item.unlink()
            meta.rmdir()
        paid = self.root / mcp.TEMPLATES_REL / "Paid"
        paid.mkdir()
        (paid / "Paid.json").write_text(json.dumps({
            "name": "Paid", "subtitle": "Paid template",
            "description": "Has ads", "screenshot": "screenshot.png",
            "thumbnail": "thumbnail.png", "monetization": "ads",
        }), encoding="utf-8")
        (paid / "screenshot.png").write_bytes(PNG_BYTES)
        (paid / "thumbnail.png").write_bytes(PNG_BYTES)
        write_aia(paid / "Paid.zip")
        try:
            missing_doc = mcp.validate_template(self.root, "Paid")
            self.assertFalse(missing_doc["ok"])
            self.assertIn("how-to-publish.md", " ".join(missing_doc["issues"]))
            publish = paid / "how-to-publish.md"
            publish.write_text("## Store listing\n\nA quiz app.\n", encoding="utf-8")
            partial = mcp.validate_template(self.root, "Paid")
            self.assertFalse(partial["ok"])
            self.assertIn("missing section", " ".join(partial["issues"]))
            publish.write_text(
                "## Store listing\n\nA quiz app.\n\n"
                "## Privacy\n\nContact test@example.com for help.\n\n"
                "## Permissions\n\nNone.\n\n"
                "## Ads and purchases\n\nBanner ad.\n\n"
                "## Test plan\n\nRun the app.\n", encoding="utf-8")
            leaked = mcp.validate_template(self.root, "Paid")
            self.assertFalse(leaked["ok"])
            self.assertIn("email address", " ".join(leaked["issues"]))
            publish.write_text(
                "## Store listing\n\nA quiz app.\n\n"
                "## Privacy\n\nThe app sends no personal data.\n\n"
                "## Permissions\n\nNone.\n\n"
                "## Ads and purchases\n\nBanner ad on the home screen.\n\n"
                "## Test plan\n\nOpen the app and check the banner.\n", encoding="utf-8")
            self.assertTrue(mcp.validate_template(self.root, "Paid")["ok"])
        finally:
            for item in paid.iterdir():
                item.unlink()
            paid.rmdir()
        content = self.root / mcp.TEMPLATES_REL / "BadContent"
        content.mkdir()
        (content / "BadContent.json").write_text(json.dumps({
            "name": "BadContent", "subtitle": "Bad content",
            "description": "Has a key AIza" + "A" * 35,
            "screenshot": "screenshot.png", "thumbnail": "thumbnail.png",
        }), encoding="utf-8")
        (content / "screenshot.png").write_bytes(PNG_BYTES)
        (content / "thumbnail.png").write_bytes(b"png")
        with zipfile.ZipFile(content / "BadContent.zip", "w") as archive:
            archive.writestr("youngandroidproject/project.properties",
                             "name=BadContent\nassets=/tmp/assets\n")
            archive.writestr("src/appinventor/ai_test/Screen1.scm",
                             "#|\n$JSON\n" + json.dumps({
                                 "Source": "Form",
                                 "Properties": {
                                     "$Name": "Screen1", "$Type": "Form",
                                     "$Components": [{
                                         "$Name": "Image1", "$Type": "Image",
                                         "Picture": "missing.png",
                                     }],
                                 },
                             }) + "\n|#\n")
            archive.writestr("assets/notes.txt",
                             "Ad unit: ca-app-pub-3940256099942544/123456")
        try:
            bad_content = mcp.validate_template(self.root, "BadContent")
            self.assertFalse(bad_content["ok"])
            joined = " ".join(bad_content["issues"])
            for text in ("Google API key", "not PNG", "missing main",
                         "path is not relative", "asset not found",
                         "placeholder ad or API value"):
                self.assertIn(text, joined)
        finally:
            for item in content.iterdir():
                item.unlink()
            content.rmdir()
        with self.assertRaises(mcp.ToolError):
            mcp.validate_template(self.root, "../Good")
        self.assertEqual(mcp.find_root(str(self.root)), self.root.resolve())

    def test_inspect_aia(self) -> None:
        result = mcp.inspect_aia(str(self.aia))
        self.assertTrue(result["ok"])
        self.assertEqual(result["screens"], ["src/appinventor/ai_test/Screen1.scm"])
        self.assertEqual(result["components"], ["Button", "Form", "Sound"])
        self.assertEqual(result["block_count"], 2)
        self.assertEqual(result["assets"], ["assets/hello.txt"])
        self.assertEqual(result["properties"]["sizing"], "Responsive")
        bad = mcp.inspect_aia(str(self.bad_aia))
        self.assertFalse(bad["ok"])
        self.assertTrue(any("unsafe path" in issue for issue in bad["issues"]))
        with self.assertRaises(mcp.ToolError):
            mcp.inspect_aia(str(self.aia) + ".missing")

    def test_search_docs(self) -> None:
        result = mcp.search_docs(self.root, "button")
        self.assertEqual(result["count"], 3)
        first = result["matches"][0]
        self.assertEqual(first["file"], "docs/markdown/pages/buttons.md")
        self.assertEqual(first["line"], 1)
        self.assertEqual(result["matches"][1]["line"], 3)
        self.assertEqual(mcp.search_docs(self.root, "button", limit=1)["count"], 1)
        with self.assertRaises(mcp.ToolError):
            mcp.search_docs(self.root, "")

    def test_list_extensions(self) -> None:
        result = mcp.list_extensions(self.root)
        self.assertEqual(result["count"], 2)
        by_path = {e["path"]: e for e in result["extensions"]}
        good = by_path["extensions/TestExt.aix"]
        self.assertTrue(good["ok"], good["issues"])
        self.assertEqual(good["permissions"], ["android.permission.CAMERA"])
        comps = {c["name"]: c for c in good["components"]}
        self.assertEqual(comps["TestExt"]["type"], "com.example.test.TestExt")
        self.assertEqual(comps["TestExt"]["version"], "2")
        self.assertEqual(comps["TestExt"]["description"], "An extension.")
        self.assertEqual(comps["TestExt"]["methods"], 1)
        self.assertEqual(comps["TestExt"]["properties"], 2)
        self.assertEqual(comps["TestExt"]["events"], 1)
        self.assertFalse(by_path["extensions/Broken.aix"]["ok"])
        self.assertIn("extensions/Broken.aix", result["failed"])
        self.assertEqual(mcp.list_extensions(self.root, query="Second")["count"], 1)
        sub = mcp.list_extensions(self.root, directory="extensions", limit=1)
        self.assertEqual(sub["count"], 2)
        self.assertEqual(len(sub["extensions"]), 1)
        with self.assertRaises(mcp.ToolError):
            mcp.list_extensions(self.root, directory="../")
        with self.assertRaises(mcp.ToolError):
            mcp.list_extensions(self.root, directory="missing")

    def test_validate_project_dir(self) -> None:
        result = mcp.validate_project_dir(self.root, str(self.good_project))
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["properties"]["main"], "appinventor.ai_test.Screen1")
        self.assertEqual(result["components"], ["Form", "Mystery", "TestButton"])
        self.assertEqual(result["unknown_components"], ["Mystery"])
        self.assertEqual(result["block_count"], 2)
        self.assertEqual(result["blocks_files"], ["src/appinventor/ai_test/Screen1.bky"])
        self.assertEqual(result["assets"], ["hello.txt"])
        self.assertEqual(result["screens"], ["src/appinventor/ai_test/Screen1.scm"])
        bad = mcp.validate_project_dir(self.root, str(self.bad_project))
        self.assertFalse(bad["ok"])
        joined = " ".join(bad["issues"])
        self.assertIn("project.properties", joined)
        self.assertIn("assets directory", joined)
        self.assertIn("could not parse", joined)
        self.assertIn("invalid XML", joined)
        with self.assertRaises(mcp.ToolError):
            mcp.validate_project_dir(self.root, str(self.good_project) + "_missing")

    def test_resources(self) -> None:
        resources = mcp.list_resources(self.root)["resources"]
        uris = [r["uri"] for r in resources]
        self.assertIn("appinventor://components/TestButton", uris)
        self.assertIn("appinventor://templates/Good", uris)
        self.assertIn("appinventor://docs/pages/buttons.md", uris)
        self.assertNotIn("appinventor://components/Helper", uris)
        comp = mcp.read_resource(self.root, "appinventor://components/TestButton")
        self.assertEqual(comp["contents"][0]["mimeType"], "application/json")
        comp_data = json.loads(comp["contents"][0]["text"])
        self.assertEqual(comp_data["functions"], ["DoClick"])
        tpl = mcp.read_resource(self.root, "appinventor://templates/Good")
        self.assertEqual(tpl["contents"][0]["mimeType"], "application/json")
        self.assertIn('"ok": true', tpl["contents"][0]["text"])
        doc = mcp.read_resource(self.root, "appinventor://docs/pages/buttons.md")
        self.assertEqual(doc["contents"][0]["mimeType"], "text/markdown")
        self.assertIn("lets the user tap", doc["contents"][0]["text"])
        self.assertEqual(mcp.list_resources(None), {"resources": []})
        for bad in ("appinventor://unknown/x", "http://example.com/x", "",
                    "appinventor://docs/../components/TestButton",
                    "appinventor://docs/pages/missing.md",
                    "appinventor://templates/../Good",
                    "appinventor://components/missing"):
            with self.assertRaises(mcp.ToolError, msg=bad):
                mcp.read_resource(self.root, bad)

    def test_write_tools_disabled_by_default(self) -> None:
        names = [t["name"] for t in mcp.available_tools(None)]
        self.assertNotIn("create_project_from_template", names)
        self.assertNotIn("export_project_to_aia", names)
        response = mcp.handle_message(self.root, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        self.assertNotIn("create_project_from_template",
                         [t["name"] for t in response["result"]["tools"]])
        self.assertNotIn("export_project_to_aia",
                         [t["name"] for t in response["result"]["tools"]])
        with self.assertRaises(mcp.ToolError):
            mcp.call_tool(self.root, "create_project_from_template",
                          {"template": "Good", "project_name": "Demo"})
        with self.assertRaises(mcp.ToolError):
            mcp.call_tool(self.root, "export_project_to_aia", {"path": str(self.good_project)})
        script = str(HERE / "appinventor_mcp.py")
        no_dir = subprocess.run([sys.executable, script, "--allow-write"],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(no_dir.returncode, 2)
        self.assertIn("--output-dir", no_dir.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            no_flag = subprocess.run(
                [sys.executable, script, "--output-dir", tmp],
                capture_output=True, text=True, timeout=30)
            self.assertEqual(no_flag.returncode, 2)
            self.assertIn("--allow-write", no_flag.stderr)

    def test_create_project_from_template(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            write_root = Path(tmp) / "out"
            write_root.mkdir()
            names = [t["name"] for t in mcp.available_tools(write_root)]
            self.assertIn("create_project_from_template", names)
            result = mcp.create_project_from_template(self.root, write_root, "Good", "DemoApp")
            self.assertTrue(result["created"])
            self.assertTrue(result["ok"], result["issues"])
            self.assertEqual(result["template"], "Good")
            target = write_root / "DemoApp"
            self.assertEqual(result["path"], str(target.resolve()))
            props = (target / "youngandroidproject" / "project.properties").read_text(encoding="utf-8")
            self.assertIn("name=DemoApp", props)
            self.assertIn("main=appinventor.ai_test.Screen1", props)
            self.assertTrue((target / "src" / "appinventor" / "ai_test" / "Screen1.scm").is_file())
            self.assertTrue((target / "assets" / "hello.txt").is_file())
            self.assertEqual(result["components"], ["Button", "Form", "Sound"])
            audit_lines = (write_root / ".mcp-audit.log").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(audit_lines), 1)
            entry = json.loads(audit_lines[0])
            self.assertEqual(entry["tool"], "create_project_from_template")
            self.assertEqual(entry["template"], "Good")
            self.assertEqual(entry["project"], "DemoApp")
            self.assertTrue(entry["ok"])
            self.assertIn("time", entry)
            with self.assertRaises(mcp.ToolError):
                mcp.create_project_from_template(self.root, write_root, "Good", "DemoApp")
            self.assertTrue((target / "youngandroidproject" / "project.properties").is_file())
            for bad_name in ("../escape", "a/b", "", "_x", "1abc", "x" * 60):
                with self.assertRaises(mcp.ToolError, msg=bad_name):
                    mcp.create_project_from_template(self.root, write_root, "Good", bad_name)
            for bad_tpl in ("Bad", "Evil", "../Good", "Missing"):
                with self.assertRaises(mcp.ToolError, msg=bad_tpl):
                    mcp.create_project_from_template(self.root, write_root, bad_tpl, "Other")
            self.assertFalse((write_root / "Other").exists())
            self.assertFalse((write_root / "evil.txt").exists())
            self.assertFalse((write_root / "DemoApp" / "evil.txt").exists())
            audit_lines = (write_root / ".mcp-audit.log").read_text(encoding="utf-8").strip().splitlines()
            self.assertGreater(len(audit_lines), 1)
            for line in audit_lines[1:]:
                json_entry = json.loads(line)
                self.assertFalse(json_entry["ok"])
                self.assertTrue(json_entry.get("error"))

    def _start_mock_build_server(self, code: int = 200, payload: bytes = b"",
                                 content_type: str = "application/zip"):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), MockBuildHandler)
        server.code = code
        server.payload = payload
        server.content_type = content_type
        server.requests = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        return server

    def test_export_project_to_aia(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            write_root = Path(tmp) / "out"
            write_root.mkdir()
            names = [t["name"] for t in mcp.available_tools(write_root)]
            self.assertIn("export_project_to_aia", names)
            result = mcp.export_project_to_aia(self.root, write_root, str(self.good_project))
            self.assertTrue(result["exported"])
            self.assertTrue(result["ok"], result["issues"])
            self.assertEqual(result["name"], "GoodProject")
            target = write_root / "GoodProject.aia"
            self.assertEqual(result["path"], str(target.resolve()))
            self.assertEqual(result["file_count"], 4)
            self.assertEqual(result["bytes"], target.stat().st_size)
            self.assertEqual(result["sha256"], hashlib.sha256(target.read_bytes()).hexdigest())
            info = mcp.inspect_aia(str(target))
            self.assertTrue(info["ok"], info["issues"])
            self.assertEqual(info["components"], ["Form", "Mystery", "TestButton"])
            self.assertEqual(info["block_count"], 2)
            with zipfile.ZipFile(target) as archive:
                self.assertEqual(sorted(archive.namelist()), [
                    "assets/hello.txt",
                    "src/appinventor/ai_test/Screen1.bky",
                    "src/appinventor/ai_test/Screen1.scm",
                    "youngandroidproject/project.properties",
                ])
                self.assertEqual(archive.testzip(), None)
            first_bytes = target.read_bytes()
            again = mcp.export_project_to_aia(self.root, write_root, str(self.good_project))
            self.assertEqual(again["path"], str((write_root / "GoodProject-1.aia").resolve()))
            self.assertEqual(target.read_bytes(), first_bytes)
            named = mcp.export_project_to_aia(self.root, write_root, str(self.good_project), "SharedApp")
            self.assertEqual(named["path"], str((write_root / "SharedApp.aia").resolve()))
            self.assertTrue((write_root / "SharedApp.aia").is_file())
            entries = [json.loads(line) for line in
                       (write_root / ".mcp-audit.log").read_text(encoding="utf-8").strip().splitlines()]
            self.assertEqual([e["tool"] for e in entries], ["export_project_to_aia"] * 3)
            self.assertTrue(all(e["ok"] for e in entries))
            self.assertEqual(entries[0]["name"], "GoodProject")
            self.assertEqual(entries[0]["files"], 4)
            self.assertEqual(entries[0]["sha256"], result["sha256"])
            for bad_name in ("../evil", "1Bad", "bad name", "a" * 49):
                with self.assertRaises(mcp.ToolError, msg=bad_name):
                    mcp.export_project_to_aia(self.root, write_root, str(self.good_project), bad_name)
            self.assertFalse((Path(tmp) / "evil.aia").exists())
            before = sorted(write_root.glob("*.aia"))
            with self.assertRaises(mcp.ToolError):
                mcp.export_project_to_aia(self.root, write_root, str(self.bad_project))
            with self.assertRaises(mcp.ToolError):
                mcp.export_project_to_aia(self.root, write_root, str(write_root / "missing"))
            with self.assertRaises(mcp.ToolError):
                mcp.export_project_to_aia(self.root, write_root, "")
            self.assertEqual(sorted(write_root.glob("*.aia")), before)
            # The output folder must not be the project folder or a folder inside it.
            project_copy = Path(tmp) / "InsideProject"
            shutil.copytree(self.good_project, project_copy)
            with self.assertRaises(mcp.ToolError):
                mcp.export_project_to_aia(self.root, project_copy, str(project_copy))
            nested_out = project_copy / "exports"
            nested_out.mkdir()
            with self.assertRaises(mcp.ToolError):
                mcp.export_project_to_aia(self.root, nested_out, str(project_copy))
            self.assertEqual(sorted(project_copy.glob("*.aia")), [])
            self.assertEqual(sorted(nested_out.glob("*.aia")), [])
            self.assertFalse((project_copy / ".mcp-audit.log").exists())
            self.assertFalse((nested_out / ".mcp-audit.log").exists())
            failed = [json.loads(line) for line in
                      (write_root / ".mcp-audit.log").read_text(encoding="utf-8").strip().splitlines()]
            self.assertGreater(len(failed), 3)
            self.assertTrue(all(not e["ok"] and e.get("error") for e in failed[3:]))

    def test_build_from_zip_with_mock_server(self) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as archive:
            archive.writestr("youngandroidproject/project.properties",
                             "main=appinventor.ai_test.Screen1\n")
            archive.writestr("build/result.apk", b"fake apk")
        result_payload = buf.getvalue()
        server = self._start_mock_build_server(payload=result_payload)
        port = server.server_address[1]
        base = mcp._normalize_buildserver_url(f"http://127.0.0.1:{port}")
        self.assertEqual(base, f"http://127.0.0.1:{port}/buildserver")
        config = mcp.BuildServerConfig(url=base, password="s3cret", timeout=10)
        with tempfile.TemporaryDirectory() as tmp:
            write_root = Path(tmp) / "out"
            write_root.mkdir()
            self.assertNotIn("build_from_zip", [t["name"] for t in mcp.available_tools(write_root)])
            self.assertIn("build_from_zip", [t["name"] for t in mcp.available_tools(write_root, config)])
            listed = mcp.handle_message(
                self.root, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                write_root, config)
            self.assertIn("build_from_zip", [t["name"] for t in listed["result"]["tools"]])
            init = mcp.handle_message(
                self.root, {"jsonrpc": "2.0", "id": 2, "method": "initialize"},
                write_root, config)
            self.assertIn("build_from_zip", init["result"]["instructions"])
            result = mcp.build_from_zip(write_root, config, str(self.aia), "DemoBuild")
            self.assertTrue(result["saved"])
            self.assertEqual(result["name"], "DemoBuild")
            self.assertEqual(result["bytes"], len(result_payload))
            self.assertEqual(result["sha256"], hashlib.sha256(result_payload).hexdigest())
            saved = Path(result["path"])
            self.assertEqual(saved.parent, write_root.resolve())
            self.assertEqual(saved.name, "DemoBuild-build.zip")
            self.assertEqual(saved.read_bytes(), result_payload)
            self.assertEqual(len(server.requests), 1)
            request = server.requests[0]
            parsed = urllib.parse.urlparse(request["path"])
            self.assertEqual(parsed.path, "/buildserver/build-all-from-zip")
            query = urllib.parse.parse_qs(parsed.query)
            self.assertEqual(query, {"uname": ["DemoBuild"], "ext": ["apk"]})
            self.assertEqual(request["authorization"], "Password s3cret")
            self.assertEqual(request["content_type"], "application/zip")
            self.assertEqual(request["body"], self.aia.read_bytes())
            second = mcp.build_from_zip(write_root, config, str(self.aia), "DemoBuild")
            self.assertEqual(Path(second["path"]).name, "DemoBuild-build-1.zip")
            self.assertEqual(saved.read_bytes(), result_payload)
            audit_text = (write_root / ".mcp-audit.log").read_text(encoding="utf-8")
            self.assertNotIn("s3cret", audit_text)
            entries = [json.loads(line) for line in audit_text.strip().splitlines()]
            self.assertEqual(len(entries), 2)
            self.assertTrue(all(e["tool"] == "build_from_zip" and e["ok"] for e in entries))
            self.assertEqual(entries[0]["sha256"], result["sha256"])
            with self.assertRaises(mcp.ToolError):
                mcp.build_from_zip(write_root, None, str(self.aia))
            with self.assertRaises(mcp.ToolError):
                mcp.build_from_zip(write_root, config, str(write_root / "missing.zip"))
            not_zip = write_root / "notzip.zip"
            not_zip.write_text("hello", encoding="utf-8")
            with self.assertRaises(mcp.ToolError):
                mcp.build_from_zip(write_root, config, str(not_zip))
            with self.assertRaises(mcp.ToolError):
                mcp.build_from_zip(write_root, config, str(self.aia), "../evil")
            self.assertFalse((write_root / "evil-build.zip").exists())
            self.assertEqual(len(server.requests), 2)

    def test_build_from_zip_server_errors_and_url_checks(self) -> None:
        server = self._start_mock_build_server(code=403, payload=b"Not Authorized\n",
                                              content_type="text/plain")
        port = server.server_address[1]
        config = mcp.BuildServerConfig(
            url=mcp._normalize_buildserver_url(f"http://127.0.0.1:{port}"),
            password="wrong", timeout=10)
        with tempfile.TemporaryDirectory() as tmp:
            write_root = Path(tmp) / "out"
            write_root.mkdir()
            with self.assertRaises(mcp.ToolError) as ctx:
                mcp.build_from_zip(write_root, config, str(self.aia), "Denied")
            self.assertIn("403", str(ctx.exception))
            self.assertIn("Not Authorized", str(ctx.exception))
            self.assertFalse(list(write_root.glob("*-build*.zip")))
            entry = json.loads((write_root / ".mcp-audit.log").read_text(encoding="utf-8").strip())
            self.assertFalse(entry["ok"])
            self.assertIn("403", entry["error"])
        self.assertEqual(mcp._normalize_buildserver_url("https://build.example.com/"),
                         "https://build.example.com/buildserver")
        self.assertEqual(mcp._normalize_buildserver_url("https://build.example.com/buildserver/"),
                         "https://build.example.com/buildserver")
        for bad in ("", "ftp://host", "http://example.com", "https://user:pw@example.com",
                    "https://example.com/buildserver?x=1", "http://"):
            with self.assertRaises(mcp.ToolError, msg=bad):
                mcp._normalize_buildserver_url(bad)

    def test_stdio_write_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            out.mkdir()
            script = str(HERE / "appinventor_mcp.py")
            proc = subprocess.run(
                [sys.executable, script, "--root", str(self.root),
                 "--allow-write", "--output-dir", str(out)],
                input="\n".join([
                    json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                "params": {"protocolVersion": mcp.PROTOCOL_VERSION}}),
                    json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
                    json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                "params": {"name": "create_project_from_template",
                                           "arguments": {"template": "Good", "project_name": "StdioApp"}}}),
                    json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                "params": {"name": "create_project_from_template",
                                           "arguments": {"template": "Good", "project_name": "../bad"}}}),
                ]) + "\n",
                capture_output=True, text=True, timeout=30,
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
            self.assertEqual([r["id"] for r in responses], [1, 2, 3, 4])
            self.assertIn("Write mode is on", responses[0]["result"]["instructions"])
            tool_names = [t["name"] for t in responses[1]["result"]["tools"]]
            self.assertIn("create_project_from_template", tool_names)
            self.assertIn("export_project_to_aia", tool_names)
            created = json.loads(responses[2]["result"]["content"][0]["text"])
            self.assertTrue(created["created"])
            self.assertTrue(created["ok"], created["issues"])
            self.assertTrue((out / "StdioApp" / "youngandroidproject" / "project.properties").is_file())
            self.assertIn("name=StdioApp", (out / "StdioApp" / "youngandroidproject" / "project.properties")
                          .read_text(encoding="utf-8"))
            self.assertTrue(responses[3]["result"]["isError"])
            self.assertFalse((Path(tmp) / "bad").exists())
            self.assertTrue((out / ".mcp-audit.log").is_file())

    @unittest.skipUnless(os.environ.get("APP_INVENTOR_ROOT"), "needs APP_INVENTOR_ROOT")
    def test_real_source(self) -> None:
        real_root = Path(os.environ["APP_INVENTOR_ROOT"])
        self.assertEqual(mcp.find_root(str(real_root)), real_root.resolve())
        templates = mcp.list_templates(real_root)
        self.assertTrue(all(t["ok"] for t in templates["templates"]))
        docs = mcp.search_docs(real_root, "Button")
        self.assertGreater(docs["count"], 0)
        extensions = mcp.list_extensions(real_root)
        self.assertGreater(extensions["count"], 0)
        purr = real_root / "appengine/war/templates/HelloPurr/HelloPurr.zip"
        if purr.is_file():
            info = mcp.inspect_aia(str(purr))
            self.assertTrue(info["ok"])
            self.assertIn("Button", info["components"])
            self.assertIn("Sound", info["components"])
            self.assertGreater(info["block_count"], 0)
            extracted = Path(self.tempdir.name) / "HelloPurrExtracted"
            with zipfile.ZipFile(purr) as archive:
                archive.extractall(extracted)
            project = mcp.validate_project_dir(real_root, str(extracted))
            self.assertTrue(project["ok"], project["issues"])
            self.assertIn("Button", project["components"])
            self.assertIn("Form", project["components"])
            self.assertEqual(project["unknown_components"], [])

    def test_stdio_protocol(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(HERE / "appinventor_mcp.py"), "--root", str(self.root)],
            input="\n".join([
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                            "params": {"protocolVersion": mcp.PROTOCOL_VERSION}}),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
                json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                            "params": {"name": "list_templates", "arguments": {}}}),
                json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                            "params": {"name": "inspect_aia",
                                       "arguments": {"path": str(self.aia)}}}),
                json.dumps({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                            "params": {"name": "list_extensions", "arguments": {}}}),
                json.dumps({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                            "params": {"name": "validate_project_dir",
                                       "arguments": {"path": str(self.good_project)}}}),
                json.dumps({"jsonrpc": "2.0", "id": 7, "method": "resources/list"}),
                json.dumps({"jsonrpc": "2.0", "id": 8, "method": "resources/read",
                            "params": {"uri": "appinventor://docs/pages/buttons.md"}}),
                json.dumps({"jsonrpc": "2.0", "id": 9, "method": "resources/read",
                            "params": {"uri": "appinventor://components/Missing"}}),
                json.dumps({"jsonrpc": "2.0", "id": 10, "method": "tools/call",
                            "params": {"name": "bogus", "arguments": {}}}),
                json.dumps({"jsonrpc": "2.0", "id": 11, "method": "unknown/method"}),
            ]) + "\n",
            capture_output=True, text=True, timeout=30,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        self.assertEqual([r["id"] for r in responses], [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])
        init_result = responses[0]["result"]
        self.assertEqual(init_result["serverInfo"]["name"], mcp.SERVER_NAME)
        self.assertIn("resources", init_result["capabilities"])
        tool_names = [t["name"] for t in responses[1]["result"]["tools"]]
        self.assertIn("inspect_aia", tool_names)
        self.assertIn("list_extensions", tool_names)
        self.assertIn("validate_project_dir", tool_names)
        self.assertIn("Good", responses[2]["result"]["content"][0]["text"])
        self.assertIn("Screen1.scm", responses[3]["result"]["content"][0]["text"])
        self.assertIn("TestExt.aix", responses[4]["result"]["content"][0]["text"])
        self.assertIn("TestButton", responses[5]["result"]["content"][0]["text"])
        resource_uris = [r["uri"] for r in responses[6]["result"]["resources"]]
        self.assertIn("appinventor://components/TestButton", resource_uris)
        self.assertIn("Button lets the user tap", responses[7]["result"]["contents"][0]["text"])
        self.assertEqual(responses[8]["error"]["code"], -32002)
        self.assertTrue(responses[9]["result"]["isError"])
        self.assertEqual(responses[10]["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main(verbosity=2)
