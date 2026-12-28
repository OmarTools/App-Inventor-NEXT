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

By default the server is read-only. It does not change projects, start
builds, or call the server. One write tool exists, and it is off until you
turn on write mode (see below).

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

## Run without Python (Windows .exe)

The file `mcp/AppInventorNEXT-MCP.exe` is a one-file Windows build of this
server. It needs no Python install. Add it to your MCP client:

```json
{
  "mcpServers": {
    "app-inventor-next": {
      "command": "C:/path/to/App-Inventor-NEXT/mcp/AppInventorNEXT-MCP.exe",
      "args": ["--root", "C:/path/to/appinventor-sources/appinventor"]
    }
  }
}
```

`--root` is optional when the exe is in the source folder tree or when you
start it from a folder that contains `appinventor/`. You can also set
`APP_INVENTOR_ROOT` in the client `env` block. If you double-click the exe, it
shows the server version and source path, then waits for Enter instead of
keeping a blank window open.

Check all templates from a command prompt with the exe:

```bash
mcp/AppInventorNEXT-MCP.exe --root "C:/path/to/appinventor" --check-templates
```

Rebuild the exe on Windows with PyInstaller:

```bash
python tools/build_mcp_exe.py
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

`list_templates` and `validate_template` support these optional template JSON
fields, in addition to the required `name`, `subtitle`, `description`,
`screenshot`, and `thumbnail`: `id`, `category`, `tags`, `level`, `minutes`,
`components`, `backend`, `monetization`, `requires`, `appTheme`,
`screenshotDark`, `screenshots`, `version`, `updated`, `languages`, `license`,
and `variant`. Old templates without these fields still pass. `screenshotDark`
and every `screenshots` entry must point to a non-empty image file. `level` must
be `Beginner`, `Intermediate`, or `Advanced`; `variant` must be `Starter` or
`Complete`; `backend` must
be `none`, `TinyDB`, `CloudDB`, `Supabase`, `Firebase`, `Sheets`, or `REST`;
`monetization` must be `none`, `ads`, `rewarded`, `IAP`, or `subscription`;
`appTheme` must be `light` or `dark`; `minutes` must be a positive integer.
When `monetization` is `ads`, `rewarded`, `IAP`, or `subscription`, the
template folder must have `how-to-publish.md` with `## Store listing`,
`## Privacy`, `## Permissions`, `## Ads and purchases`, and `## Test plan`
sections. The file is checked for secret, email, and private URL patterns.

Template checks also verify the `.zip` project: `project.properties` has a
valid `main` package and safe relative `assets`, `source`, and `build` paths;
all `.scm` screens parse; every asset referenced by a screen exists in
`assets/`; assets are not empty; and the zip has no unsafe paths, API keys,
private keys, emails, local paths, private URLs, or placeholder ad unit IDs.
`screenshot` and `thumbnail` must be PNG, JPEG, GIF, or WebP images, no larger
than 10 MB and 10000 pixels on a side.

## Write mode (off by default)

Write mode adds `create_project_from_template` and `export_project_to_aia`.
The first copies one built-in template into a new project folder inside one
output folder that you choose. The second zips a checked project folder into
an `.aia` file inside that output folder:

```bash
python mcp/appinventor_mcp.py --root "C:/path/to/appinventor" \
  --allow-write --output-dir "C:/Users/me/AppInventorProjects"
```

| Tool | Input | Use |
|---|---|---|
| `create_project_from_template` | `template`, `project_name` | Make a new project folder from a template. Never overwrites. |
| `export_project_to_aia` | `path`, optional `name` | Zip a checked project folder into an `.aia` file. Never overwrites. |

Safety rules:

- Without both flags, the tools are not listed and calls fail.
- Files go only into `<output-dir>/<project_name>` for template projects, or
  `<output-dir>/<name>.aia` for exports. Names use letters,
  digits, and underscore, and must start with a letter (max 48 chars).
- The template must pass `validate_template` first. Zip entries are checked for
  unsafe paths and size limits before and during extraction.
- `export_project_to_aia` validates the project folder first. It keeps the same
  file limits, skips symlinks, and requires the output folder to be outside the
  project folder. If an `.aia` with that name exists, it adds `-1`, `-2`, and
  so on. The result is checked with the same rules as `inspect_aia`.
- If a call fails, any new folder or file is removed. Existing files are never touched.
- `name=` in `youngandroidproject/project.properties` is set to the new name.
- Each call appends one JSON line to `<output-dir>/.mcp-audit.log` (time, tool,
  template or name, project, source, target, ok, error, file count, bytes, sha256).
- The result includes the same checks as `validate_project_dir` or `inspect_aia`.

## Build tool (off by default)

`build_from_zip` sends one project zip to a running App Inventor build server
and saves the result zip in the output folder. It needs write mode and a build
server URL:

```bash
python mcp/appinventor_mcp.py --root "C:/path/to/appinventor" \
  --allow-write --output-dir "C:/Users/me/AppInventorBuilds" \
  --buildserver-url "http://127.0.0.1:9980"
```

Set `APP_INVENTOR_BUILDSERVER_URL` and `APP_INVENTOR_BUILDSERVER_PASSWORD`
instead of the flags to keep the password out of the process list.

| Tool | Input | Use |
|---|---|---|
| `build_from_zip` | `path`, optional `name` | Send a project zip to the build server and save the result zip. Never overwrites. |

Notes and safety rules:

- The build server must start with `--debug`. The tool calls
  `/buildserver/build-all-from-zip`, and that endpoint is available only in debug
  mode. The zip must use the App Inventor source zip format (the format from the
  Download Source command).
- The URL must use `https`. Plain `http` is allowed only for `localhost`,
  `127.0.0.1`, and `::1`.
- If a password is set, the tool sends it in the `Authorization: Password ...`
  header. The password is never written to the result or the audit log.
- Uploads are capped at 100 MB. Build results are capped at 200 MB and must be
  a zip file. Saved files go directly in the output folder as
  `<name>-build.zip`, then `<name>-build-1.zip`, and so on.
- Each call appends one JSON line to `<output-dir>/.mcp-audit.log` (tool, name,
  server, source, target, bytes, sha256, ok, error).
- Tool calls use the build server directly. The result zip holds the build log
  files and the APK, or the build errors.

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
Template checks include screenshots, metadata, zip structure, project
properties, screen JSON, asset references, and secret patterns.

## Tests

```bash
python mcp/test_appinventor_mcp.py
```

Set `APP_INVENTOR_ROOT` to also test against a real source tree:

```bash
python -m unittest mcp.test_appinventor_mcp -v
```
