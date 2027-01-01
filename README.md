<p align="center">
  <img src="assets/banner.png" alt="App Inventor-NEXT banner" width="100%">
</p>

<p align="center">
  <a href="https://github.com/OmarTools/App-Inventor-NEXT/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/OmarTools/App-Inventor-NEXT?style=for-the-badge&color=6366f1&labelColor=0b1026"></a>
  <a href="LICENSE"><img alt="License: Apache 2.0" src="https://img.shields.io/badge/License-Apache_2.0-22d3ee?style=for-the-badge&labelColor=0b1026"></a>
  <img alt="Platform: Windows x64" src="https://img.shields.io/badge/Platform-Windows_x64-22d3ee?style=for-the-badge&labelColor=0b1026">
  <img alt="Templates: 20" src="https://img.shields.io/badge/Templates-20-8b5cf6?style=for-the-badge&labelColor=0b1026">
  <img alt="MCP server 0.13.0" src="https://img.shields.io/badge/MCP-0.13.0-8b5cf6?style=for-the-badge&labelColor=0b1026">
  <img alt="Patches: 86" src="https://img.shields.io/badge/Patches-86-ec4899?style=for-the-badge&labelColor=0b1026">
</p>

<h1 align="center">Build apps with blocks. Run the editor on your PC.</h1>

<p align="center">
  <b>App Inventor-NEXT</b> is a community fork of <a href="https://appinventor.mit.edu">MIT App Inventor</a>.<br>
  It hardens the server, adds a portable Windows editor, improves the template gallery, and connects AI coding tools with an MCP server.
</p>

> [!IMPORTANT]
> This fork is not affiliated with, authorized by, or endorsed by MIT or the MIT App Inventor team.
> "MIT" and "MIT App Inventor" are trademarks of MIT. "App Inventor-NEXT" is a working name.
> See [NOTICE](NOTICE), [docs/BRANDING.md](docs/BRANDING.md), and [docs/LICENSE-REVIEW.md](docs/LICENSE-REVIEW.md).

## Download the local editor

<p>
  <a href="https://github.com/OmarTools/App-Inventor-NEXT/releases/latest"><b>Get the latest Windows release</b></a>
</p>

The release includes:

| Download | Size | What it is |
|---|---|---|
| `AppInventor-NEXT-Local-Windows.zip` | 406 MB | Full local editor: Jetty, PostgreSQL, Java 21 runtime, buildserver, launcher, 20 templates |
| `AppInventor-NEXT.exe` | 9.2 MB | Launcher only, for a portable folder that is already set up |
| `AppInventorNEXT-MCP.exe` | 9.3 MB | One-file MCP server for AI coding tools |
| `AppInventor-NEXT-v0.1.27-patches.zip` | 24 MB | All 86 patches for the upstream source tree |

### Run it

1. Unzip `AppInventor-NEXT-Local-Windows.zip`.
2. Open the `AppInventor-NEXT-Local` folder.
3. Double-click `AppInventor-NEXT.exe`.
4. Wait for the first run. It creates fresh session keys and a PostgreSQL database.
5. The browser opens `http://localhost:8888`. Click **Continue Without An Account**.

Keep the console window open. Press `Ctrl+C` to stop the server.
`AppInventor-NEXT.exe --check` starts the server, checks HTTP, and stops it.

> [!NOTE]
> The local editor uses ports `8888` (editor), `9990` (buildserver), and `5432` (PostgreSQL).
> It is for local use only. Do not expose it to the internet.
> To reset all local accounts and projects, stop the server and delete `pgdata/`.

## What is inside

- **Designer and Blocks editor** — the full App Inventor GWT client, loaded from a local server.
- **Android builds** — build an APK from the Build menu. The editor receives progress and the signed APK.
- **20 built-in templates** — with categories, search, badges, previews, Starter/Complete labels on every template, and working **Use template**.
- **Starter and Complete pairs** — HelloPurr / HelloPurrStarter and HelloCodi / HelloCodiComplete.
- **Button loading state** — the `Button` component has a new `Loading` property. When it is true, the button is disabled and dimmed while work is in progress, so a user cannot tap it twice.
- **Empty state view** — the new `EmptyStateView` component shows an icon, a title, a short hint, and an option button when a list has no data yet. Use `Show(title, message, buttonText)`, `Hide()`, and the `ActionClicked` event.
- **Network monitor** — the new non-visible `NetworkMonitor` component (Connectivity palette) fires `Online` and `Offline` events and has an `IsOnline()` check and an `Enabled` property, so an app can show or hide an offline banner.
- **Skeleton loader** — the new `SkeletonLoader` component (User Interface palette) shows gray placeholder bars while data loads. It has `Rows`, `Lines`, `Animated`, `BaseColor`, and `CornerRadius` properties, and `Show()`, `Hide()`, `SetRows()`, and `SetLines()` blocks.
- **Pull-to-refresh on `ListView`** — the new `PullToRefresh` property (default `False`) turns on a swipe-down gesture at the top of the list. It fires the `RefreshRequested` event, and the new `StopRefresh` block hides the spinner.
- **Snackbar with action on `Notifier`** — the new `ShowSnackbar(text, actionText)` block shows a small bar at the bottom of the screen. It hides by itself after 4 seconds. When the user taps the action button, the new `SnackbarActionClicked` event fires.
- **Offline banner** — the new visible `OfflineBanner` component (Connectivity palette) shows a red bar at the top of your screen when the phone has no internet connection, and hides it when the connection comes back. It has `Text`, `BackgroundColor`, `TextColor`, and `Enabled` properties, plus `IsOffline()` and `Check()` blocks.
- **Splash screen** — the new non-visible `Splash` component shows a full screen splash with a logo, the app name, and a background color. `Show(logo, backgroundColor, minimumMillis, keepUntilReady)` shows it, and `Done()` hides it when data or login is ready.
- **Android 12+ splash theme and themed icon** — built apps now get a `values-v31` theme with the app primary color and the launcher icon for the Android 12+ system splash screen. The adaptive icon has a new monochrome layer for Android 13+ themed icons, and its background color is now the app primary color (was white).
- **Theme bar colors** — built apps now set the status bar and navigation bar color to the app's `PrimaryColorDark`. On Android 6+ a light bar automatically gets dark status bar icons.
- **Onboarding pages** — the new non-visible `Onboarding` component (User Interface palette) shows a full screen first-run introduction with a few pages. Each page has a title, a text, and an optional image asset. Use `Show(pages)` or `ShowOnce(pages)`; the user taps Next or Skip, and the `Finished` event fires. `HasFinished()` and `Reset()` read and clear the saved flag, and the `Remember` property sets whether finishing saves it.
- **Secure storage** — the new non-visible `SecureStorage` component (Storage palette) saves small secrets such as API tokens with AES-256-GCM encryption using a key kept in the Android Keystore (Android 6.0+). Blocks: `Save`, `Get`, `HasKey`, `Remove`, `Clear`, and `Keys`. On older Android versions values are saved without encryption.
- **System notifications** — the new non-visible `SystemNotification` component (User Interface palette) shows status bar notifications. Blocks: `Show(title, message)` returns an ID, `ShowWithId(id, title, message)`, `Cancel(id)`, `CancelAll()`, and `CanNotify()`. It uses a notification channel on Android 8.0+ and asks for the notification permission on Android 13+ (fires `PermissionDenied` if the user says no). Tapping a notification opens the app.
- **Web per-request headers and response headers** — `Web` adds `GetWithHeaders(url, headers)` and `PostTextWithHeaders(url, text, headers)` to send headers for one request without changing `RequestHeaders`, plus a `GotResponseHeaders(url, headers)` event that fires before `GotText` or `GotFile` with the response headers as `[name, value]` pairs. New `MaxRetries` (default 0, up to 10) and `RetryDelayMs` (default 1000, up to 60000) properties retry a request after a connection error or timeout with growing waits (delay, 2x, 4x, up to 60 s). HTTP error codes such as 500 are responses and are not retried.
- **Session helper** — the new non-visible `Session` component (Storage palette) keeps a sign-in token and user ID in `SecureStorage`. Blocks: `SaveSession(token, userId)`, `SaveSessionFor(token, userId, lifetimeSeconds)` to set an expiry time, `ExpiresAt()`, `IsExpired()`, `Restore()`, `IsSignedIn()`, `GetToken()`, `GetUserId()`, `SignOut()`, and `RequireLogin()`, which opens the screen named in `LoginScreen` when there is no token. After the expiry time, `IsSignedIn` and `Restore` return false and `GetToken` returns empty text. The `SignedOut` event fires on `SignOut`. It stores the session locally and does not refresh or check the token with a server.
- **Local SQLite database** — the new non-visible `SQLite` component (Storage palette) stores rows in a local SQLite database file on the phone. `Execute(sql, bindArgs)` runs CREATE TABLE, INSERT, UPDATE, and DELETE and returns the number of rows changed. `Query(sql, bindArgs)` runs SELECT and returns a list of rows as dictionaries. Use `?` placeholders with `bindArgs`, and listen to the `ErrorOccurred` event for SQL errors. The `DatabaseName` property sets the file name.
- **16 KB page alignment** — built APKs are zip-aligned with 16 KB page alignment for native libraries (`zipalign -P 16`), as Android 15+ and Google Play require for apps with native code. Built apps target Android 16 (API 36), the level Google Play requires for new apps and updates since 31 August 2026.
- **Hardened server and buildserver** — 86 patches for URL fetching, uploads, cookies, build callbacks, dependencies, logging, and more.
- **MCP server** — gives AI coding tools grounded facts about components, blocks, docs, templates, and `.aia` files.

## MCP server

The MCP server uses only the Python standard library and speaks MCP over stdio.
It is read-only by default. Write mode adds safe template copy and `.aia` export tools.

```bash
python mcp/appinventor_mcp.py --root "C:/path/to/appinventor"
```

Or set `APP_INVENTOR_ROOT`. Check all templates with:

```bash
python mcp/appinventor_mcp.py --root "C:/path/to/appinventor" --check-templates
```

Run the tests with:

```bash
python mcp/test_appinventor_mcp.py
```

On Windows, use the one-file `mcp/AppInventorNEXT-MCP.exe` with no Python install.
See [mcp/README.md](mcp/README.md) for client setup and all tools.

## Templates

The gallery has 20 built-in templates in these categories: Getting started, Reading, Media literacy, Civics, Health, Productivity, AI, Photo, Music, and Language.

- **Starter** templates give ready UI and media with empty events to fill in.
- **Complete** templates are working apps.
- Every template passes checks for metadata, files, zip layout, screen JSON, assets, secrets, private URLs, and personal paths.
- Use the authoring guide in the template README or `tools/make_template.py` to add a template.

## Build from source

The upstream source snapshot is about 759 MB, so it is not stored in this repository.
Clone the upstream source, apply the patches, then build with JDK 21 and Ant:

```bash
git clone https://github.com/mit-cml/appinventor-sources.git
cd appinventor-sources
git apply /path/to/App-Inventor-NEXT/patches/*.patch

cd appinventor
ant -Dskip.ios=true noplay
cd starter && ant && cd ..
ant package
```

Build the launcher and portable folder with `tools/full_launcher.py` and
`tools/build_full_launcher.py`:

```bash
python tools/build_full_launcher.py --output "C:/path/to/AppInventor-NEXT-Local"
```

The portable folder needs this layout:

```text
AppInventor-NEXT.exe
jre/                  bundled Java runtime
postgres/             PostgreSQL bin, lib, and share
pgdata/               database cluster (created on first run)
appinventor/          Jetty home, start.d, resources, buildserver
appinventor/webapps/  appinventor.war, starter.jar, appinventor.ini (keys are created on first run)
logs/                 server and PostgreSQL logs
```

## Repository map

| Path | Purpose |
|---|---|
| `assets/` | New App Inventor-NEXT logo and README banner |
| `PLAN.md` | Audit findings, decisions, checks, and open items |
| `patches/` | Ordered patches for the upstream App Inventor source tree |
| `mcp/` | Dependency-free MCP server, tests, exe, and setup notes |
| `tools/` | Launcher, release packager, template authoring tool, and tests |
| `docs/` | License review, trademark notes, branding rules, and the backend security checklist ([docs/SECURITY-CHECKLIST.md](docs/SECURITY-CHECKLIST.md)) |
| `LICENSE` / `NOTICE` | Apache License 2.0 and fork attribution |

## Status

Early work, tested on Windows x64 with JDK 21:

- Full source build, WAR package, and portable release pass.
- Live browser test passes for login, project creation, Designer, Blocks, template gallery, template copy, and APK build and download.
- Server, shared, buildserver, common, and GWT client tests pass. Component tests hit Windows/JDK environment failures; see `PLAN.md` section 103.
- Not tested yet: a second Windows PC, installing the APK on a device or emulator, iOS/Play/Emulator targets, and `BuildDocs`.

See [PLAN.md](PLAN.md) for every check and every open item.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
Third-party libraries in the upstream source keep their own licenses.
