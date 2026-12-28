#!/usr/bin/env python3
"""Tests for the template authoring tool (standard library only)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_template as tool  # noqa: E402

PNG_BYTES = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"
             + b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
             + b"\x00\x00\x00\x00")


def write_aia(path: Path, picture: str | None = None) -> None:
    component = {"$Name": "Image1", "$Type": "Image"}
    if picture is not None:
        component["Picture"] = picture
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("youngandroidproject/project.properties",
                         "main=appinventor.ai_test.Screen1\nname=TestProject\n"
                         "assets=../assets\nsource=../src\nbuild=../build\n")
        archive.writestr("src/appinventor/ai_test/Screen1.scm",
                         "#|\n$JSON\n" + json.dumps({
                             "Source": "Form",
                             "Properties": {
                                 "$Name": "Screen1", "$Type": "Form",
                                 "$Components": [component],
                             },
                         }) + "\n|#\n")
        archive.writestr("assets/hello.txt", "hi")


class MakeTemplateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.templates = self.base / "templates"
        self.templates.mkdir()
        self.aia = self.base / "MyApp.aia"
        write_aia(self.aia)
        self.screenshot = self.base / "shot source.PNG"
        self.thumbnail = self.base / "thumb.png"
        self.dark = self.base / "dark.png"
        self.screenshot.write_bytes(PNG_BYTES)
        self.thumbnail.write_bytes(PNG_BYTES)
        self.dark.write_bytes(PNG_BYTES)
        self.metadata = self.base / "metadata.json"
        self.metadata.write_text(json.dumps({
            "name": "MyApp", "subtitle": "A test template",
            "description": "Build a test app.",
            "level": "Beginner", "minutes": 15, "tags": ["test"],
            "variant": "Starter",
            "screenshot": "old.png", "thumbnail": "old-thumb.png",
        }), encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_create_template(self) -> None:
        out = tool.create_template(self.templates, self.aia, self.metadata,
                                   self.screenshot, self.thumbnail)
        self.assertEqual(out, self.templates / "MyApp")
        self.assertEqual(sorted(p.name for p in out.iterdir()), [
            "MyApp.json", "MyApp.zip", "screenshot.png", "thumbnail.png"])
        meta = json.loads((out / "MyApp.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["screenshot"], "screenshot.png")
        self.assertEqual(meta["thumbnail"], "thumbnail.png")
        self.assertNotIn("screenshotDark", meta)
        self.assertEqual(meta["level"], "Beginner")
        self.assertEqual(meta["tags"], ["test"])
        self.assertEqual(meta["variant"], "Starter")

    def test_create_with_dark_image(self) -> None:
        out = tool.create_template(self.templates, self.aia, self.metadata,
                                   self.screenshot, self.thumbnail, self.dark)
        meta = json.loads((out / "MyApp.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["screenshotDark"], "screenshot-dark.png")
        self.assertTrue((out / "screenshot-dark.png").is_file())

    def test_create_with_extra_screenshots(self) -> None:
        second = self.base / "screen2.jpg"
        third = self.base / "screen3.webp"
        second.write_bytes(PNG_BYTES)
        third.write_bytes(PNG_BYTES)
        out = tool.create_template(self.templates, self.aia, self.metadata,
                                   self.screenshot, self.thumbnail, None,
                                   [second, third])
        meta = json.loads((out / "MyApp.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["screenshots"], ["screenshot-2.jpg", "screenshot-3.webp"])
        self.assertTrue((out / "screenshot-2.jpg").is_file())
        self.assertTrue((out / "screenshot-3.webp").is_file())

    def test_cli(self) -> None:
        publish_doc = self.base / "publish.md"
        publish_doc.write_text("## Store listing\n\nA test app.\n", encoding="utf-8")
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = tool.main([
                "--templates-dir", str(self.templates), "--aia", str(self.aia),
                "--metadata", str(self.metadata),
                "--screenshot", str(self.screenshot),
                "--thumbnail", str(self.thumbnail),
                "--variant", "Complete",
                "--publish-doc", str(publish_doc),
            ])
        self.assertEqual(code, 0)
        self.assertIn("created", stdout.getvalue())
        self.assertTrue((self.templates / "MyApp" / "MyApp.zip").is_file())
        self.assertTrue((self.templates / "MyApp" / "how-to-publish.md").is_file())
        meta = json.loads((self.templates / "MyApp" / "MyApp.json")
                          .read_text(encoding="utf-8"))
        self.assertEqual(meta["variant"], "Complete")

    def test_commercial_template_needs_publish_doc(self) -> None:
        data = json.loads(self.metadata.read_text(encoding="utf-8"))
        data["name"] = "PaidApp"
        data["monetization"] = "ads"
        self.metadata.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(tool.TemplateError, "--publish-doc"):
            tool.create_template(self.templates, self.aia, self.metadata,
                                 self.screenshot, self.thumbnail)
        doc = self.base / "how-to-publish.md"
        doc.write_text("## Store listing\n\nA test app.\n", encoding="utf-8")
        with self.assertRaisesRegex(tool.TemplateError, "missing section"):
            tool.create_template(self.templates, self.aia, self.metadata,
                                 self.screenshot, self.thumbnail,
                                 publish_doc=doc)
        self.assertFalse((self.templates / "PaidApp").exists())
        doc.write_text(
            "## Store listing\n\nA test app.\n\n"
            "## Privacy\n\nNo data leaves the app.\n\n"
            "## Permissions\n\nNone.\n\n"
            "## Ads and purchases\n\nBanner ad on the home screen.\n\n"
            "## Test plan\n\nOpen the app and check the banner.\n",
            encoding="utf-8")
        out = tool.create_template(self.templates, self.aia, self.metadata,
                                   self.screenshot, self.thumbnail,
                                   publish_doc=doc)
        self.assertTrue((out / "how-to-publish.md").is_file())
        meta = json.loads((out / "PaidApp.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["monetization"], "ads")

    def test_existing_folder_is_not_changed(self) -> None:
        existing = self.templates / "MyApp"
        existing.mkdir()
        marker = existing / "keep.txt"
        marker.write_text("keep", encoding="utf-8")
        with self.assertRaisesRegex(tool.TemplateError, "already exists"):
            tool.create_template(self.templates, self.aia, self.metadata,
                                 self.screenshot, self.thumbnail)
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_bad_name_and_missing_fields(self) -> None:
        for bad_name in ("../Bad", ".hidden", "", "bad name"):
            data = json.loads(self.metadata.read_text(encoding="utf-8"))
            data["name"] = bad_name
            self.metadata.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(tool.TemplateError):
                tool.create_template(self.templates, self.aia, self.metadata,
                                     self.screenshot, self.thumbnail)
        data = json.loads(self.metadata.read_text(encoding="utf-8"))
        data["name"] = "MyApp"
        del data["subtitle"]
        self.metadata.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(tool.TemplateError, "did not pass checks"):
            tool.create_template(self.templates, self.aia, self.metadata,
                                 self.screenshot, self.thumbnail)
        self.assertFalse((self.templates / "MyApp").exists())

    def test_missing_dark_when_metadata_lists_it(self) -> None:
        data = json.loads(self.metadata.read_text(encoding="utf-8"))
        data["name"] = "DarkApp"
        data["screenshotDark"] = "dark.png"
        self.metadata.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(tool.TemplateError, "--screenshot-dark"):
            tool.create_template(self.templates, self.aia, self.metadata,
                                 self.screenshot, self.thumbnail)

    def test_missing_extra_when_metadata_lists_it(self) -> None:
        data = json.loads(self.metadata.read_text(encoding="utf-8"))
        data["name"] = "MultiApp"
        data["screenshots"] = ["screen2.png"]
        self.metadata.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(tool.TemplateError, "--extra-screenshot"):
            tool.create_template(self.templates, self.aia, self.metadata,
                                 self.screenshot, self.thumbnail)

    def test_bad_zip_and_missing_asset_clean_up(self) -> None:
        bad_aia = self.base / "bad.aia"
        bad_aia.write_text("not a zip", encoding="utf-8")
        with self.assertRaisesRegex(tool.TemplateError, "did not pass checks"):
            tool.create_template(self.templates, bad_aia, self.metadata,
                                 self.screenshot, self.thumbnail)
        self.assertFalse((self.templates / "MyApp").exists())
        missing_aia = self.base / "missing-asset.aia"
        write_aia(missing_aia, picture="missing.png")
        with self.assertRaisesRegex(tool.TemplateError, "asset not found"):
            tool.create_template(self.templates, missing_aia, self.metadata,
                                 self.screenshot, self.thumbnail)
        self.assertFalse((self.templates / "MyApp").exists())

    def test_cli_errors_return_one(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = tool.main([
                "--templates-dir", str(self.templates),
                "--aia", str(self.base / "missing.aia"),
                "--metadata", str(self.metadata),
                "--screenshot", str(self.screenshot),
                "--thumbnail", str(self.thumbnail),
            ])
        self.assertEqual(code, 1)
        self.assertIn("error:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
