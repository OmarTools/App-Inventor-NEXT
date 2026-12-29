#!/usr/bin/env python3
"""Launcher for a local portable App Inventor-NEXT server folder.

The folder holds a JRE, PostgreSQL, Jetty, the editor WAR, the buildserver,
and the session keys. This launcher starts PostgreSQL if needed, starts the
server, waits for http://127.0.0.1:8888, and opens the browser.
"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

VERSION = "1.1.0"
APP_PORT = 8888
PG_PORT = 5432
APP_URL = f"http://localhost:{APP_PORT}/"


def default_base() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex((host, port)) == 0


def tail(path: Path, lines: int = 20) -> str:
    try:
        data = path.read_bytes().decode("utf-8", "replace").splitlines()
    except OSError:
        return ""
    return "\n".join(data[-lines:])


class Launcher:
    def __init__(self, base: Path) -> None:
        self.base = base
        self.jre = base / "jre"
        self.webapps = base / "appinventor" / "webapps"
        self.postgres = base / "postgres"
        self.pgdata = base / "pgdata"
        self.logs = base / "logs"
        self.java = self.jre / "bin" / ("java.exe" if os.name == "nt" else "java")
        self.pg_ctl = self.postgres / "bin" / ("pg_ctl.exe" if os.name == "nt" else "pg_ctl")
        self.initdb = self.postgres / "bin" / ("initdb.exe" if os.name == "nt" else "initdb")
        self.createdb = self.postgres / "bin" / ("createdb.exe" if os.name == "nt" else "createdb")
        self.psql = self.postgres / "bin" / ("psql.exe" if os.name == "nt" else "psql")
        self.starter = self.webapps / "starter.jar"
        self.log_path = self.logs / "appinventor.log"
        self.pg_log = self.logs / "postgres.log"
        self.server: subprocess.Popen[bytes] | None = None
        self.log_handle = None
        self.started_pg = False

    def env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["JAVA_HOME"] = str(self.jre)
        parts = [str(self.jre / "bin"), str(self.postgres / "bin")]
        if env.get("PATH"):
            parts.append(env["PATH"])
        env["PATH"] = os.pathsep.join(parts)
        return env

    def check_files(self) -> None:
        needed = [self.java, self.pg_ctl, self.starter, self.webapps / "appinventor.war",
                  self.webapps / "appinventor.ini"]
        missing = [str(path) for path in needed if not path.is_file()]
        if missing:
            raise RuntimeError("Missing files:\n  " + "\n  ".join(missing))

    def ensure_keys(self) -> None:
        """Create fresh Keyczar keys on first run."""
        if not (self.webapps / "authkey" / "meta").is_file():
            print("Creating the auth key (first run)...")
            result = subprocess.run(
                [str(self.java), "-jar", "starter.jar", "makeauthkey"],
                cwd=str(self.webapps), capture_output=True, text=True, env=self.env(),
            )
            if result.returncode != 0 or not (self.webapps / "authkey" / "meta").is_file():
                raise RuntimeError("makeauthkey failed:\n" + result.stdout + result.stderr)
        for name in ("tokenkey", "gallerykey", "surveykey"):
            keydir = self.webapps / name
            if (keydir / "meta").is_file():
                continue
            print(f"Creating {name} (first run)...")
            keydir.mkdir(parents=True, exist_ok=True)
            for command in (
                ["create", f"--location={name}", "--purpose=crypt"],
                ["addkey", f"--location={name}", "--size=128"],
                ["promote", f"--location={name}", "--version=1"],
            ):
                result = subprocess.run(
                    [str(self.java), "-cp", "starter.jar", "org.keyczar.KeyczarTool", *command],
                    cwd=str(self.webapps), capture_output=True, text=True, env=self.env(),
                )
                if result.returncode != 0:
                    raise RuntimeError(f"Key generation failed for {name}:\n"
                                       + result.stdout + result.stderr)

    def pg_ready(self) -> bool:
        if not port_open(PG_PORT):
            return False
        result = subprocess.run(
            [str(self.psql), "-h", "127.0.0.1", "-p", str(PG_PORT), "-U", "appinventor",
             "-d", "postgres", "-tAc", "SELECT 1"],
            capture_output=True, text=True, env=self.env(),
        )
        return result.returncode == 0

    def ensure_database_cluster(self) -> None:
        if (self.pgdata / "PG_VERSION").is_file():
            return
        print("Creating the PostgreSQL database cluster (first run)...")
        result = subprocess.run(
            [str(self.initdb), "-D", str(self.pgdata), "-U", "appinventor",
             "--auth=trust", "--encoding=UTF8", "--locale=C"],
            capture_output=True, text=True, env=self.env(),
        )
        if result.returncode != 0:
            raise RuntimeError("initdb failed:\n" + result.stdout + result.stderr)

    def start_postgres(self) -> None:
        self.logs.mkdir(parents=True, exist_ok=True)
        if self.pg_ready():
            print("PostgreSQL is already running on port 5432.")
            return
        self.ensure_database_cluster()
        print("Starting PostgreSQL...")
        # Do not capture stdout/stderr here: the postmaster inherits those handles
        # and would keep them open, so subprocess.run would never return.
        result = subprocess.run(
            [str(self.pg_ctl), "-D", str(self.pgdata), "-l", str(self.pg_log),
             "-o", f"-p {PG_PORT} -c listen_addresses=127.0.0.1", "-w", "-t", "60", "start"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env=self.env(),
        )
        if result.returncode != 0:
            raise RuntimeError("PostgreSQL failed to start:\n" + tail(self.pg_log))
        self.started_pg = True
        for _ in range(30):
            if self.pg_ready():
                break
            time.sleep(1)
        else:
            raise RuntimeError("PostgreSQL did not accept connections.\n" + tail(self.pg_log))
        check = subprocess.run(
            [str(self.psql), "-h", "127.0.0.1", "-p", str(PG_PORT), "-U", "appinventor",
             "-d", "postgres", "-tAc", "SELECT 1 FROM pg_database WHERE datname='appinventor_db'"],
            capture_output=True, text=True, env=self.env(),
        )
        if check.stdout.strip() != "1":
            print("Creating database appinventor_db...")
            result = subprocess.run(
                [str(self.createdb), "-h", "127.0.0.1", "-p", str(PG_PORT),
                 "-U", "appinventor", "appinventor_db"],
                capture_output=True, text=True, env=self.env(),
            )
            if result.returncode != 0:
                raise RuntimeError("createdb failed:\n" + result.stdout + result.stderr)

    def start_server(self) -> None:
        if port_open(APP_PORT):
            raise RuntimeError(f"Port {APP_PORT} is already in use. Stop the other server first.")
        self.logs.mkdir(parents=True, exist_ok=True)
        self.log_handle = open(self.log_path, "ab", buffering=0)
        print("Starting App Inventor-NEXT (Jetty and buildserver)...")
        self.server = subprocess.Popen(
            [str(self.java), "-jar", "starter.jar"],
            cwd=str(self.webapps), env=self.env(),
            stdout=self.log_handle, stderr=subprocess.STDOUT,
        )
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self.server.poll() is not None:
                raise RuntimeError("The server exited early.\n" + tail(self.log_path))
            if port_open(APP_PORT):
                print("Server is ready.")
                return
            time.sleep(1)
        raise RuntimeError("The server did not open port 8888 in time.\n" + tail(self.log_path))

    def stop_server(self) -> None:
        if self.server is not None and self.server.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(self.server.pid), "/T", "/F"],
                               capture_output=True)
            else:
                self.server.terminate()
            try:
                self.server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.server.kill()
        if self.log_handle is not None:
            self.log_handle.close()
            self.log_handle = None

    def stop_postgres(self) -> None:
        if not self.started_pg:
            return
        print("Stopping PostgreSQL...")
        subprocess.run(
            [str(self.pg_ctl), "-D", str(self.pgdata), "-m", "fast", "-w", "-t", "30", "stop"],
            capture_output=True, text=True, env=self.env(),
        )
        self.started_pg = False

    def run(self, open_browser: bool = True, check_only: bool = False) -> int:
        self.check_files()
        self.ensure_keys()
        self.start_postgres()
        self.start_server()
        try:
            if check_only:
                deadline = time.monotonic() + 120
                last_error: Exception | None = None
                while time.monotonic() < deadline:
                    try:
                        with urllib.request.urlopen(APP_URL, timeout=30) as response:
                            print(f"GET {APP_URL} -> HTTP {response.status}")
                            return 0
                    except Exception as exc:
                        last_error = exc
                        time.sleep(2)
                raise RuntimeError(f"HTTP check failed: {last_error}")
            if open_browser:
                print(f"Opening {APP_URL} in your browser...")
                webbrowser.open(APP_URL)
            print(f"App Inventor-NEXT is running at {APP_URL}")
            print("Keep this window open. Press Ctrl+C to stop the server.")
            assert self.server is not None
            while self.server.poll() is None:
                time.sleep(0.5)
            print("The server stopped.")
            print(tail(self.log_path, 15))
            return self.server.returncode or 1
        finally:
            self.stop_server()
            self.stop_postgres()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=str(default_base()),
                        help="Folder with jre, postgres, appinventor, and pgdata")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the browser")
    parser.add_argument("--check", action="store_true",
                        help="Start the server, check HTTP, then stop it")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    launcher = Launcher(Path(args.base).expanduser().resolve())
    try:
        return launcher.run(open_browser=not args.no_browser, check_only=args.check)
    except KeyboardInterrupt:
        print("\nStopping...")
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
