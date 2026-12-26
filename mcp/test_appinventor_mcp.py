#!/usr/bin/env python3
"""Tests for the App Inventor-NEXT MCP server (standard library only)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import appinventor_mcp as mcp  # noqa: E402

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
                         "main=appinventor.ai_test.Screen1\nsizing=Responsive\n")
        archive.writestr("src/appinventor/ai_test/Screen1.scm", "#|\n$JSON\n{}\n|#\n")
        archive.writestr("src/appinventor/ai_test/Screen1.bky", "<xml/>")
        archive.writestr("assets/hello.txt", "hi")
        for name, data in (extra_entries or {}).items():
            archive.writestr(name, data)


class McpServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tempdir = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tempdir.name) / "appinventor"
        runtime = cls.root / mcp.RUNTIME_REL
        runtime.mkdir(parents=True)
        (runtime / "TestButton.java").write_text(COMPONENT_JAVA, encoding="utf-8")
        (runtime / "Helper.java").write_text("class Helper {}", encoding="utf-8")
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
            "thumbnail": "thumbnail.png",
        }), encoding="utf-8")
        (good / "screenshot.png").write_bytes(b"png")
        (good / "thumbnail.png").write_bytes(b"png")
        write_aia(good / "Good.zip")
        bad = cls.root / mcp.TEMPLATES_REL / "Bad"
        bad.mkdir(parents=True)
        (bad / "Bad.json").write_text(json.dumps({
            "name": "Other", "subtitle": "", "description": "Broken",
            "screenshot": "missing.png", "thumbnail": "thumbnail.png",
        }), encoding="utf-8")
        (bad / "thumbnail.png").write_bytes(b"png")
        (bad / "Bad.zip").write_bytes(b"not a zip")
        cls.aia = Path(cls.tempdir.name) / "project.aia"
        write_aia(cls.aia)
        cls.bad_aia = Path(cls.tempdir.name) / "bad.aia"
        write_aia(cls.bad_aia, {"../evil.txt": "x"})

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
        with self.assertRaises(mcp.ToolError):
            mcp.validate_template(self.root, "../Good")
        self.assertEqual(mcp.find_root(str(self.root)), self.root.resolve())

    def test_inspect_aia(self) -> None:
        result = mcp.inspect_aia(str(self.aia))
        self.assertTrue(result["ok"])
        self.assertEqual(result["screens"], ["src/appinventor/ai_test/Screen1.scm"])
        self.assertEqual(result["assets"], ["assets/hello.txt"])
        self.assertEqual(result["properties"]["sizing"], "Responsive")
        bad = mcp.inspect_aia(str(self.bad_aia))
        self.assertFalse(bad["ok"])
        self.assertTrue(any("unsafe path" in issue for issue in bad["issues"]))
        with self.assertRaises(mcp.ToolError):
            mcp.inspect_aia(str(self.aia) + ".missing")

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
                            "params": {"name": "bogus", "arguments": {}}}),
                json.dumps({"jsonrpc": "2.0", "id": 6, "method": "unknown/method"}),
            ]) + "\n",
            capture_output=True, text=True, timeout=30,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        self.assertEqual([r["id"] for r in responses], [1, 2, 3, 4, 5, 6])
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], mcp.SERVER_NAME)
        tool_names = [t["name"] for t in responses[1]["result"]["tools"]]
        self.assertIn("inspect_aia", tool_names)
        self.assertIn("Good", responses[2]["result"]["content"][0]["text"])
        self.assertIn("Screen1.scm", responses[3]["result"]["content"][0]["text"])
        self.assertTrue(responses[4]["result"]["isError"])
        self.assertEqual(responses[5]["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main(verbosity=2)
