#!/usr/bin/env python3
"""Build a one-file executable of the MCP server with PyInstaller.

PyInstaller must be installed for the current Python. The build files go to a
temporary folder; only the final executable is copied to the output folder.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "mcp" / "appinventor_mcp.py"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(ROOT / "mcp"),
                        help="Folder for the built executable (default: mcp)")
    args = parser.parse_args(argv)
    out_dir = Path(args.output).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ain-mcp-build-") as tmp:
        tmp_path = Path(tmp)
        command = [
            sys.executable, "-m", "PyInstaller",
            "--noconfirm", "--clean", "--onefile", "--console",
            "--name", "AppInventorNEXT-MCP",
            "--distpath", str(out_dir),
            "--workpath", str(tmp_path / "work"),
            "--specpath", str(tmp_path / "spec"),
            str(SERVER),
        ]
        print("Running:", " ".join(command))
        result = subprocess.run(command)
        if result.returncode != 0:
            return result.returncode
    exe_name = "AppInventorNEXT-MCP.exe" if sys.platform == "win32" else "AppInventorNEXT-MCP"
    exe = out_dir / exe_name
    if not exe.is_file():
        print(f"Expected executable not found: {exe}", file=sys.stderr)
        return 1
    print(f"Built: {exe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
