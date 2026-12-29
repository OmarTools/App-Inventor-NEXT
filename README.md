# App Inventor-NEXT

App Inventor-NEXT is a community fork of [MIT App Inventor](https://appinventor.mit.edu).
It keeps the Apache License 2.0, the original copyright notices, and the upstream history.
The fork aims to harden the server and apps, modernize the platform, and add tools for
AI coding assistants through the Model Context Protocol (MCP).

> **Not affiliated with MIT.** This fork is not authorized, sponsored, or endorsed by MIT
> or the MIT App Inventor team. "MIT" and "MIT App Inventor" are trademarks of MIT.
> "App Inventor-NEXT" is a working name. See [NOTICE](NOTICE) and
> [docs/LICENSE-REVIEW.md](docs/LICENSE-REVIEW.md).

## Status

Early work. This repository holds:

- the audit and work plan ([PLAN.md](PLAN.md))
- the license and trademark review ([docs/LICENSE-REVIEW.md](docs/LICENSE-REVIEW.md))
- the branding notes ([docs/BRANDING.md](docs/BRANDING.md))
- the first security and correctness patch for the upstream source
- the new MCP server ([mcp/README.md](mcp/README.md))

The upstream source snapshot is about 759 MB, so it is not uploaded here yet.
Apply the patches to a clean upstream checkout:

```bash
git clone https://github.com/mit-cml/appinventor-sources.git
cd appinventor-sources
git apply /path/to/App-Inventor-NEXT/patches/*.patch
```

## What is in this repository

| Path | Purpose |
|---|---|
| `PLAN.md` | Findings from the audit, plus phases 8 and 9 (security, MCP, license, first fixes). |
| `patches/` | Patches for the upstream App Inventor source tree. |
| `mcp/` | Dependency-free MCP server, tests, and setup notes. |
| `tools/` | Template authoring tool, MCP exe build script, tests, and the local full-editor launcher. |
| `docs/` | License and trademark review, branding scope. |
| `LICENSE` / `NOTICE` | Apache License 2.0 and fork attribution. |

## MCP server

The MCP server gives AI coding tools read-only access to App Inventor facts:

- components, categories, descriptions, and inherited methods
- Blockly block ids and message strings
- built-in templates and their validation checks
- `.aia` project files and properties

Run it with Python 3.10 or newer:

```bash
python mcp/appinventor_mcp.py --root "C:/path/to/appinventor"
```

On Windows you can also use the one-file `mcp/AppInventorNEXT-MCP.exe` with no
Python install. See [mcp/README.md](mcp/README.md) for client setup.

Or set `APP_INVENTOR_ROOT`. Check all templates with:

```bash
python mcp/appinventor_mcp.py --root "C:/path/to/appinventor" --check-templates
```

Run the tests with:

```bash
python mcp/test_appinventor_mcp.py
```

See [mcp/README.md](mcp/README.md) for client configuration and tool details.

## Local full editor (Windows)

The full editor is a Java web app (Jetty, PostgreSQL, and a buildserver). Build the
source with `ant`, then use `tools/full_launcher.py` to start a portable folder that
holds the JRE, PostgreSQL, Jetty, `appinventor.war`, the buildserver, and keys.

`tools/build_full_launcher.py` wraps the launcher as a one-file `AppInventor-NEXT.exe`:

```bash
python tools/build_full_launcher.py --output "C:/path/to/AppInventor-NEXT-Local"
```

The portable folder needs this layout:

```
AppInventor-NEXT.exe
jre/                  bundled Java runtime
postgres/             PostgreSQL bin, lib, and share
pgdata/               database cluster (created on first run)
appinventor/          Jetty home, start.d, resources, buildserver
appinventor/webapps/  appinventor.war, starter.jar, appinventor.ini (keys are created on first run)
logs/                 server and PostgreSQL logs
```

The prebuilt Windows package is in [GitHub Releases](https://github.com/OmarTools/App-Inventor-NEXT/releases)
as `AppInventor-NEXT-Local-Windows.zip`. Unzip it, then double-click `AppInventor-NEXT.exe`.
On first run it creates fresh keys and the PostgreSQL database cluster. It starts PostgreSQL if needed, starts Jetty and
the buildserver, waits for `http://localhost:8888`, and opens the browser. On the login
page, click **Continue Without An Account**. Keep the console window open; press Ctrl+C
to stop the server. `AppInventor-NEXT.exe --check` starts, checks HTTP, and stops.

Build steps for the WAR and starter from the patched source:

```bash
cd appinventor
ant -Dskip.ios=true noplay
cd starter && ant && cd ..
ant package
```

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
Third-party libraries in the upstream source keep their own licenses.
