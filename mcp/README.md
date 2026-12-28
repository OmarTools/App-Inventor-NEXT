# App Inventor-NEXT MCP server

This folder contains a small MCP server for AI coding tools (Claude Desktop,
Claude Code, VS Code, Cursor, and other MCP clients). It has no third-party
dependencies and runs on Python 3.10 or newer.

## Why add MCP

An MCP server lets an AI assistant read facts from the App Inventor source
instead of guessing:

- components, categories, and their descriptions
- docs and annotated methods of one component
- Blockly block ids and message strings
- built-in templates and their file checks
- `.aix` extension files, their components, and Android permissions
- `.aia` project files, unpacked project folders, and project properties

The server is read-only. It does not change projects, start builds, or call
the server. Write tools can be added later behind clear limits.

## Run

```bash
python mcp/appinventor_mcp.py --root "C:/path/to/appinventor"
```

Or set `APP_INVENTOR_ROOT` to the `appinventor` directory. The server speaks
MCP over stdin/stdout. Logs are not written to stdout.

Example client setup (adjust paths):

```json
{
  "mcpServers": {
    "app-inventor-next": {
      "command": "python",
      "args": ["C:/path/to/App-Inventor-NEXT/mcp/appinventor_mcp.py"],
      "env": { "APP_INVENTOR_ROOT": "C:/path/to/appinventor-sources/appinventor" }
    }
  }
}
```

## Tools

| Tool | Input | Use |
|---|---|---|
| `list_components` | optional `query`, `category`, `limit` | Find components in the runtime. |
| `get_component_docs` | `name` | Read a component description and annotated API. |
| `search_blocks` | `query`, optional `limit` | Find block ids and message strings. |
| `list_templates` | none | List templates and show checks. |
| `validate_template` | `name` | Check one template folder. |
| `search_docs` | `query`, optional `limit` | Search Markdown docs in `docs/markdown`. |
| `list_extensions` | optional `directory`, `query`, `limit` | Find `.aix` files in the source tree. Show components, versions, member counts, permissions, and file issues. |
| `validate_project_dir` | `path` | Check an unpacked project folder: properties, screens, blocks, assets, and component types. |
| `inspect_aia` | `path` | Check an exported `.aia` file, list its components, and count blocks. |

## Resources

MCP clients that support resources can list and read these URIs:

| URI | Content |
|---|---|
| `appinventor://components/<Name>` | Component docs as JSON (same data as `get_component_docs`). |
| `appinventor://templates/<Name>` | Template check result as JSON (same data as `validate_template`). |
| `appinventor://docs/<path>` | One Markdown file under `docs/markdown`, for example `appinventor://docs/reference/blocks/control.md`. |

Reading a missing resource returns the MCP error code `-32002`.

## Template check (CI)

```bash
python mcp/appinventor_mcp.py --root "C:/path/to/appinventor" --check-templates
```

Exit code is 0 when all templates pass and 1 when a template has an issue.

## Tests

```bash
python mcp/test_appinventor_mcp.py
```

Set `APP_INVENTOR_ROOT` to also test against a real source tree:

```bash
python -m unittest mcp.test_appinventor_mcp -v
```
