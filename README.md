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
| `tools/` | Template authoring tool, MCP exe build script, and tests. |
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

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
Third-party libraries in the upstream source keep their own licenses.
