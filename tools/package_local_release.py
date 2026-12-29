#!/usr/bin/env python3
"""Zip a portable local App Inventor-NEXT folder for a release asset.

The zip leaves out per-user data and secrets: pgdata, logs, generated keys,
and starter's generated appinventor.xml. The launcher creates them on first run.
"""

from __future__ import annotations

import argparse
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {"pgdata", "logs", "authkey", "tokenkey", "gallerykey", "surveykey", "__pycache__"}
EXCLUDE_FILES = {"appinventor.xml", "postgres.log", "appinventor.log"}
STORE_SUFFIXES = {".war", ".jar", ".zip", ".exe", ".dll", ".png", ".jpg", ".jpeg", ".gif"}


def skip(path: Path, base: Path) -> bool:
    rel = path.relative_to(base)
    if any(part in EXCLUDE_DIRS for part in rel.parts):
        return True
    return path.name in EXCLUDE_FILES


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=str(Path.home() / "Downloads" / "AppInventor-NEXT-Local"),
                        help="Portable folder to package")
    parser.add_argument("--output", default=str(ROOT / "AppInventor-NEXT-Local-Windows.zip"),
                        help="Output zip file")
    parser.add_argument("--root-name", default="AppInventor-NEXT-Local",
                        help="Top folder name inside the zip")
    args = parser.parse_args(argv)
    base = Path(args.base).expanduser().resolve()
    output = Path(args.output).expanduser().resolve()
    if not (base / "AppInventor-NEXT.exe").is_file():
        print(f"Missing launcher: {base / 'AppInventor-NEXT.exe'}")
        return 1
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(output, "w", allowZip64=True) as archive:
        for path in sorted(base.rglob("*")):
            if path.is_dir() or skip(path, base):
                continue
            rel = Path(args.root_name) / path.relative_to(base)
            compress = zipfile.ZIP_STORED if path.suffix.lower() in STORE_SUFFIXES else zipfile.ZIP_DEFLATED
            kwargs = {"compress_type": compress}
            if compress == zipfile.ZIP_DEFLATED:
                kwargs["compresslevel"] = 6
            archive.write(path, rel.as_posix(), **kwargs)
            count += 1
    print(f"Wrote {output} ({output.stat().st_size / (1024 * 1024):.1f} MB), {count} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
