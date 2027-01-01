# App Inventor-NEXT - Plan and Findings

This is the plan for **App Inventor-NEXT**, a fork of MIT App Inventor under the Apache
License 2.0. It is not affiliated with or endorsed by MIT. See `NOTICE` and
`docs/LICENSE-REVIEW.md`.

Scope: audit of `C:\Users\aottw\Downloads\appinventor-sources-master\appinventor-sources-master`
and first implementation steps. Status key: [ ] open, [x] verified/done, [~] needs decision.
Phases 1-8 come from reading source. Phase 9 records the first implementation batch and its
checks.
Project size: 1,408 Java files, 288 Swift files (242 iOS component sources), 30 iOS test files,
104 Android/appengine/buildserver test files, 61 docs markdown files.

## Phase 1 - First pass (done, most items re-verified)

### 1. Security (high priority)
- [x] `server/DownloadServlet.java`: reflects any `Origin` with `Access-Control-Allow-Credentials: true`. CORS policy is attacker-controlled.
- [x] `server/DownloadServlet.java`: `content-disposition` has operator-precedence bug (`? "inline" : "attachment" + "; filename=..."`). Filename is not escaped (header injection risk).
- [x] `server/LoginServlet.java` (lines ~520, ~571, ~628): open redirect via unvalidated `redirect` parameter.
- [x] `server/LoginServlet.java`: `getQueryMap` uses `split("=")` with no limit and default-charset `URLDecoder.decode`.
- [x] `server/LoginServlet.java`, `AdminInfoServiceImpl.java`, `OdeAuthFilter.java`, `LogoutServlet.java`: cookies set only `setPath("/")`. Missing `HttpOnly`, `Secure`, `SameSite`. Fixed by `CookieUtil`; `HttpOnly` turned on in section 97 with the asset-token flow.
- [x] `server/util/PasswordHash.java`: PBKDF2WithHmacSHA1, 1000 iterations, 24-byte salt/hash. Weak.
- [x] `server/util/PasswordHash.java`: `validatePassword` calls `split(":")`, `Integer.parseInt`, `fromHex` without checks. Bad hash throws unchecked exceptions.
- [x] `shared/util/AccountUtil.java`: `new Random()` for account IDs. Use `SecureRandom`.
- [x] `components/runtime/ReplForm.java` line 401: hard-coded HMAC key `"emulator"` in USB mode.
- [x] `components/runtime/ReplForm.java`: hard-coded rendezvous host `rendezvous.appinventor.mit.edu`.

### 2. Correctness and robustness
- [x] `buildserver/util/ProjectUtils.java` lines 88-97: zip slip in `extractProjectFiles`. Copy the canonical-path check from `AARLibrary.java:236-240`.
- [x] `server/ReceiveBuildServlet.java`: unauthenticated callback; no zip limit (`ByteStreams.toByteArray`), `build.status` `parseInt` can throw, `buildFileDirPath` from URI used in path.
- [x] `server/FileImporterImpl.java`: no decompressed-size cap; arbitrary entry names accepted.
- [x] `buildserver/BuildServer.java` lines 962-965: `isBuildRequestAllowed` allows all requests when no password is set. `requiredHosts` defaults to null. Patch 18 (section 56) adds a constant-time password compare and a startup warning when no password is set; the open default is kept for local use.
- [x] `buildserver/BuildServer.java` lines 685-688: retry/failure callback TODOs.
- [x] `components/runtime/Web.java` line 1089: `XMLTextDecodeAsDictionary` SAX parser without XXE hardening.
- [x] `components/runtime/BarChartDataModel.java` lines 32-34, 177-182: O(n) operations and sorted-x assumptions (TODO).
- [x] `server/RestServlet.java` lines 110-122: token expiry check misses far-future timestamps.
- [ ] `server/project/youngandroid/YoungAndroidProjectService.java` line 439: `convertCodeblocksToBlockly` is a stub.
- [x] `server/storage/PostgreSQLStorageIo.java`: 4,191 lines; TODOs at 1542, 2379, 3525; `XXX` returns at 3721-3724.
- [x] `shared/util/AccountUtil.java` line 101: deprecated `new Long(...)`. Fixed in patch 1 (section 34): now `Long.toString(accountId)`.

### 3. Dead or deprecated code and dependencies
- [ ] `components/runtime/FusiontablesControl.java`: dead since Google shut down Fusion Tables (2019). ~937 lines.
- [x] `components/runtime/MediaStore.java`: default http endpoint + deprecated `DefaultHttpClient`. Patch 20 (section 58) switches the default to HTTPS and replaces Apache HttpClient with `HttpURLConnection`.
- [~] `components/runtime/Twitter.java`: twitter4j 3.0.5, old API. Patch 31 (section 70) upgrades the library to twitter4j 4.0.6. The component is still `@Deprecated` and calls the old Twitter API endpoints.
- [x] `HttpUtil.java`, `CloudDB.java`, `AppinvSslSocketFactory.java`: hard-coded root certs (Comodo/MIT/ISRG/DST) in custom KeyStore. Patch 19 (section 57) removes the two expired AddTrust/Comodo certs from `HttpUtil` and `AppinvSslSocketFactory`; ISRG Root X1 and the MIT CA stay.
- [ ] `components/tests/.../ChartData2DTest.java` lines 714-718: disabled test (CloudDB mock issue).
- [~] `appinventor/lib/`: old jars (GWT 2.8.1-patched, Guava 14/20/27 mixed, Gson 2.1, commons-fileupload 1.2.2, commons-io 2.0.1, commons-codec 1.7, keyczar 0.66, Jetty 6.1.26, protobuf 3.0.0, twitter4j 3.0.5). Patch 25 (section 64) upgrades commons-fileupload, commons-io, commons-codec, and Gson. Patch 26 (section 65) replaces log4j 1.2.16 with reload4j 1.2.27. Patch 29 (section 68) regenerates the three token classes for protobuf 4.28.1 and removes `protobuf-java-3.0.0.jar`. Patch 30 (section 69) upgrades Bouncy Castle to 1.87 (`bcprov`, `bcutil`, `bcpkix` jdk18on) and removes the old 1.49 and 1.66 jars. Patch 31 (section 70) upgrades twitter4j to 4.0.6. Patch 32 (section 71) removes the unused Jetty 6 and `google-oauth-client-jetty` jars. Patch 34 (section 73) removes four unused old OAuth/Jackson jars. Patch 35 (section 74) removes a duplicate copy of Commons Pool already bundled in the Jedis jar. Patch 37 (section 76) removes eight unused old files from `lib/`. Patch 38 (section 77) upgrades the buildserver from Guava 14 to Guava 27 and deletes `guava-14.0.1.jar`. Patch 39 (section 78) upgrades the appengine server WAR and server test paths to Guava 27. Still open: keyczar 0.66, Guava 20 (now only the GWT client compile/tests use `guava-20.0.jar` with `guava-gwt-20.0.jar`; robolectric tests use 31), and GWT.
- [ ] `@Deprecated` in Android runtime: Camera, ChartData2D, Ev3ColorSensor, Ev3GyroSensor, Ev3UltrasonicSensor, FileBase, FileUtil, FusiontablesControl, Image, ImageBot, JsonUtil, ListView, MapFactory, MediaUtil, Pedometer, Twitter, Web.

### 4. CI, tests, docs
- [x] `.github/workflows/ant.yml`: only `on: push`; no PR trigger, no checkstyle, no cache.
- [x] `appinventor/package.json`: mocha ^7.1.1, chai ^4.2.0, karma ^6.4.4 (old). Patch 33 (section 72) updates mocha to ^11.8.2 and chai to ^4.5.0, and updates `package-lock.json`. Karma 6.4.4 is still the latest release but is deprecated; the tests still need Firefox.
- [x] `README.md` vs `AGENTS.md`: Java version drift (11/17 vs 17). Fixed 2026-12-28 in patch 21: the source `README.md` now says Java 17.
- [ ] Test gaps: iOS has 27 test files for 242 component sources; Android side has 104 test files total.

### 5. Local blockers for any future build
- [ ] No `ant` installed. Local Java is 21 (docs say 17).
- [ ] `schemekit/src/picrin` is empty.
- [ ] No `authkey` in `appengine/war/WEB-INF`.

## Phase 2 - Deeper scan (done)

### 6. New findings: server and tools
- [x] `server/BuildOutputServlet.java`: nonce timeout is `7200 * 1024` seconds (about 85 days), not 2 hours. Likely a typo for `7200` seconds.
- [x] `server/BuildOutputServlet.java`: `store=1` branch builds HTML with raw `req.getRequestURI()` (no HTML escape). Content type is `text/html`.
- [x] `server/BuildOutputServlet.java`: `getManifest` puts the raw `Host` header into the manifest URLs (host header injection in iOS OTA plist).
- [x] `server/BuildOutputServlet.java`: `System.err.println("Parts: ...")` debug output on every request.
- [x] `server/tokenauth/TokenAuthServiceImpl.java`: `clouddb.secret`, `clouddb.uuid.secret`, `translator.secret`, `chatbot.secret` default to `""`. HMAC tokens are signed with an empty key when flags are unset. No startup check.
- [x] `server/LogoutServlet.java`: logout only deletes the client cookie. No server-side revocation, so a copied cookie stays valid until idle timeout.
- [x] `server/project/utils/Security.java`: `decryptUserId`/`decryptProjectId` only catch `NumberFormatException`. Short input makes `substring` throw `StringIndexOutOfBoundsException` (HTTP 500).
- [x] `appengine/war/WEB-INF/web.xml`: no global security headers (CSP, X-Content-Type-Options, frame options). Login uses GET requests that change state (CSRF risk). Fixed for headers in patch 13 (section 51). Section 95 removes the login side effect from GET `/login/<uid>/setpw`; GET `/login/token` and `/login/stoken` links still log in with a token in the URL, and `/login/sendlink` only shows the form.
- [x] `misc/emulator-support/aiStarter.py`: route `/replstart/:device` puts the URL path value into a shell command with `shell=True`. Command injection from any local web page (CORS `*`).
- [x] `misc/emulator-support/aiStarter.py`: `/reset/` is unauthenticated and kills adb and the emulator. CORS `*` allows other sites to call it.
- [x] `misc/emulator-support/bottle.py`: vendored Bottle 0.12.13 (2013).
- [x] `misc/rendezvous/rendezvous.js`: `JSON.parse(data)` without try/catch can crash the server. No request body size limit. Trusts `X-Forwarded-For`. CORS `*`.
- [x] `starter/StartSystem.java`: `--dexCacheDir /tmp/dxcache` is hard-coded on Windows too.
- [x] `buildserver/util/Execution.java`: on Windows, rewrites quotes in command args in place. Can change argument values. Fixed in patch 15 (section 53): quotes are escaped in a copy.

### 7. New findings: iOS (Swift)
- [x] `components-ios/src/ChartDataBase.swift`: `copy()` returns `-1`. `ChangeDataSource` and `RemoveDataSource` call `fatalError` (app crash). `ImportFromWeb` is TODO. Fixed in patch 12 (section 50).
- [x] `components-ios/src/Chart.swift`: container methods `add`, `setChildWidth`, `setChildHeight` are empty no-ops.
- [x] `components-ios/src/PhoneStatus.swift`: `installUrl` is not implemented (sends error).
- [x] `components-ios/src/BluetoothLE.swift`: 18 TODOs; many error paths are ignored or only logged.
- [x] 49 TODO/FIXME comments in iOS Swift sources (top files: BluetoothLE 18, Ev3Constants 6, FilePicker 3, File 2, Navigation 2, Posenet 2).
- [x] `components-ios/src/assets/`: old TensorFlow.js bundles `tfjs-1.5.2.js` and `tf-core-1.7.4.min.js`.
- [x] `aicompanionapp/src/ViewController.swift`: logs rendezvous seed and pairing code with `NSLog` (secret in device log). Rendezvous host is hard-coded (`kDefaultRendezvousServer`). The log lines are removed in patch 12 (section 50).
- [x] `aicompanionapp/src/Info.plist`: no App Transport Security settings found; check before adding cleartext endpoints.

## Phase 3 - Feature and block ideas (deeper scan)

Goal: find blocks and features that are missing or weak, and that would make App Inventor easier and better.
All items below come from reading the block definitions, the Android runtime, the iOS sources, and the two `runtime.scm` files.

### A. New built-in blocks (high value, low risk)
- [x] **Try/Catch blocks (error handling).** No try/catch block exists in `blocks/control.js` (only if, for, while, choose, do-then-return, run-in-background, run-after-period). The runtime already has `try-catch` support (`buildserver/.../runtime.scm` lines 431-493) and iOS has `*exception-message*`. A `try ... catch e ... finally` block set would stop app crashes and give beginners a safe path.
- [x] **Switch/Case block.** Only `controls_if` with elseif exists. A switch/case/default block could compile to the same if/elseif code. It is easier to read for menus and state machines.
- [x] **Text helper blocks.** Current Text blocks: join, length, isEmpty, compare, trim, changeCase, starts_at (boolean), contains, split, split_at_spaces, segment, replace_all, is_string, reverse, replace_mappings. Missing and not exposed anywhere as blocks: find position of text (`indexOf`), character at index, repeat text N times, pad text left/right, Base64 encode/decode, URL encode/decode, hex/format, and regular expression match/replace. `yail-indexof` exists in the runtime but only for lists; Base64 and URL encoding are internal to a few components only.
- [x] **Math helpers.** `math_bitwise` has only AND, IOR, XOR. Add NOT, shift left, shift right. Add a clamp block (`min`/`max` pair exists, so clamp is a convenience block). `math_on_list` covers list statistics, so mean/median already exist.
- [x] **Identity/utility blocks.** No block returns a random UUID, app version/name, or package name (UUID is not used in the runtime at all). Clock covers time, but a `format date/time` convenience block could help.
- [x] **Dictionary convenience.** Add "get with default" and "merge (combine) dicts" is already present as combine; a default-value lookup block would save an `is key in` check.

### B. New or improved components
- [x] **Clipboard read.** `Sharing.CopyToClipboard` exists, but there is no block or component method to read the clipboard (`getPrimaryClip` is not used). Add GetFromClipboard (and a change event) on Android and iOS.
- [x] **System notifications.** No core component uses `NotificationChannel` or `NotificationCompat` (only `Texting` uses NotificationManager). Add a Notification component with channels, title/body, tap action, and cancel. Notifier only shows in-app alerts/dialogs.
- [x] **Feature parity: iOS has components that Android core lacks.** `BluetoothLE`, `Microbit_Uart_Simple`, `MicroBlocks`, `PersonalImageClassifier`, `PersonalAudioClassifier`, `PosenetExtension`, `FaceExtension` are in `components-ios/src` but not in the Android core component list. Port them to Android core (or share a common component layer).
- [x] **Feature parity: Android components missing on iOS.** `BluetoothServer`, `FirebaseDB`, `GameClient`, `Nxt*` (6 components), `LightSensor`, `Thermometer`, `Hygrometer`, `Serial`, `NearField`, `MediaStore`, `Twitter`, `Voting` have no iOS source file. Prioritize sensors, Serial, BluetoothServer, FirebaseDB, GameClient. (`CheckBox` and `Ev3*` exist on iOS under other file names.)
- [x] **iOS broken or stubbed features.** `ChartDataBase.ChangeDataSource`/`RemoveDataSource` call `fatalError`. `ChartDataBase.copy` returns `-1`. `ImportFromWeb` is TODO. `AssetFetcher.loadExtensions` ignores extensions on iOS ("Loading extensions is not supported on iOS"). `Canvas` container methods are no-ops. `FilePicker` PickNewFile is a placeholder. `Ev3Motors` line 267 always returns 0. `Ev3Commands` firmware version is always empty. `Trendline` stroke style/width TODO. `BluetoothLE` has 18 TODOs with ignored errors. `Map` marker feature functions TODO. These are real feature gaps on iOS.
- [x] **Replace dead or aging components.** `FusiontablesControl` is dead (service shut down), `Twitter` uses old API, `MediaStore` uses default `http://ai-mediaservice.appspot.com` and deprecated `DefaultHttpClient`, `YandexTranslate` may be retired. Replace with a generic cloud database/REST component and an HTTPS media storage component.
- [x] **Web/JSON helpers.** Web already does JSON decode in Android; check iOS parity. A JSON encode block is missing from the block set (only `JsonUtil` exists internally). Add JSON encode/decode blocks.

### C. Block ergonomics and polish (small changes)
- [x] `lists_add_items` dynamic connections are disabled (TODO at `blocks/lists.js` line 122). Re-enable.
- [x] `controls_choose` (if-return expression) has no elseif mutator (TODO at `blocks/control.js` line 24). Add it to match the `controls_if` statement block.
- [x] `math_compare` equality/warning sockets TODO (`blocks/math.js` line 123); `math.js` line 38 number parsing TODOs.
- [x] `warningHandler.js`: duplicate singleton components are not blocked (TODO line 640). Add a design-time warning.
- [x] `blocks/procedures.js` TODOs: abstract string labels and clean up duplicated code; `text_join` multiple-argument TODO (`blocks/text.js` line 121).
- [x] Android/iOS runtime mismatch: `buildserver/.../runtime.scm` has `yail-indexof`, `yail-take`, `yail-drop`, `yail-merge`, `string-to-upper-case`, `string-replace`, matrix rotate left/right, `random-fraction`; `components-ios/src/runtime.scm` uses shorter names (`indexof`, `take`, `merge`, etc.) and lacks `string-to-upper-case`. Check generated code for iOS against these names so built-in blocks do not fail.

### D. Suggested feature order
1. P1: Try/Catch blocks and Switch/Case block (largest beginner value, runtime support exists).
2. P1: Text helper blocks (find position, char at, repeat, pad, Base64, URL encode, regex).
3. P1: iOS crash/stub fixes (Chart data sources, copy, extensions loading, FilePicker).
4. P2: Clipboard read, Notification component, JSON encode block, Math bit shifts.
5. P2: Port Android-only sensors/Serial/BluetoothServer/FirebaseDB/GameClient to iOS.
6. P2: Port iOS BLE/micro:bit/AI components to Android core.
7. P3: Replace dead components and block polish items.

## Phase 4 - App look and feel: what makes apps look old (done)

Goal: find UI and feature gaps that make apps built with App Inventor look old, basic, or dated.
All items come from reading the theme builder, runtime widgets, bundled libraries, and designer preview.

### 8. Theme, colors, dark mode
- [x] Default project theme is `AppTheme.Light.DarkActionBar` -> parent `Theme.AppCompat.Light.DarkActionBar`. Default colors are the 2014 Material 1 palette: primary `#3F51B5`, dark `#303F9F`, accent `#FF4081` (`ComponentConstants.java`). This is the biggest reason apps look dated.
- [x] Only 4 theme choices: Classic, Device Default, Black Title Text, Dark (`YoungAndroidThemeChoicePropertyEditor.java`). No DayNight (follow phone dark mode), no Material 3 theme, no dynamic color (Material You), no high-contrast/AMOLED black option. Theme is set at compile time only.
- [x] Bundled AndroidX libraries are 2018 versions: `appcompat-1.0.0`, `cardview-1.0.0`, `recyclerview-1.0.0`, `coordinatorlayout-1.0.0`, `core-1.9.0`, `constraintlayout-1.1.3` (`lib/android/support`). There is no `com.google.android.material` library.
- [x] Because there is no Material Components library, apps cannot use MaterialButton, TextInputLayout, MaterialDatePicker/TimePicker, BottomNavigationView, DrawerLayout navigation, FloatingActionButton, Chip, Snackbar, BottomSheet, MaterialCardView, SearchView, or NavigationRail.
- [x] `XmlConfig.java` writes `AppTheme` with only colorPrimary, colorPrimaryDark, colorAccent, actionBar, and dialogTheme. No per-theme statusBarColor/navigationBarColor, no light status bar flag, no splash screen theme, no ripple color, no shape appearance, no font family. Splash theme added by patch 0076 (section 124); the rest is still open.

### 9. Widgets that look old or basic
- [x] `Notifier.java`: uses platform `android.app.AlertDialog` and deprecated `ProgressDialog.show()`. `ShowAlert` is a plain Toast (`toastNow`). No AppCompat/Material dialog, no Snackbar, no system notification component, no action buttons on the toast. Dialog button text is hard-coded "OK" (line 374).
- [x] `DatePicker.java`, `TimePicker.java`: platform `DatePickerDialog`/`TimePickerDialog`. No min/max date range, no 24-hour format property, no inline picker.
- [x] `Spinner.java`: platform `android.widget.Spinner` with `simple_spinner_item` and `select_dialog_singlechoice` layouts.
- [x] `Slider.java`: platform `SeekBar`. Defaults are old colors: left `#FFC800`, right `#888888`, thumb `#444444`. No tick marks or value labels.
- [x] `CircularProgress.java`, `LinearProgress.java`: platform `ProgressBar` with `android.R.attr.progressBarStyle*`; defaults hard-coded blue `#0000FF`. No Material 3 indicator.
- [x] `ListPickerActivity.java`: full-screen plain LinearLayout with `ListView` + `EditText`. Search hint is hard-coded English "Search list...". EditText background is forced white in non-Classic mode (breaks dark theme). Rows use `simple_list_item_1`. No bottom sheet or search dialog.
- [x] `ListAdapterWithRecyclerView.java`: rows are `CardView` with `setContentPadding(15, 15, 15, 15)` px, max elevation 3, elevation 0, `setClickable(true)` but no ripple foreground. Selection is only a background color change. No dividers, swipe actions, section headers, or animations.
- [x] `ButtonBase.java`: Material shadow and ripple exist, but rounded corner radius is hard-coded 100f. No icon property, no elevation property, no loading state. Shape choices: default, rounded, rect, oval.
- [x] `Image.java`: no corner radius, circle crop, or border properties.
- [x] `TextBoxBase.java`: default EditText background. Hint, TextColor, BackgroundColor exist. No outline/filled Material style, no max length, no character counter, no error state, no leading/trailing icons. Text suggestions are disabled on API 24+ by `EclairUtil.disableSuggestions` (keyboard autocomplete is off).
- [x] Hard-coded user-visible strings in runtime: "Search list..." (`ListPickerActivity.java:121`, `ListView.java:184`), "OK" (`Notifier.java:374`), "Permission Request", "Allow", "Refuse" (`EclairUtil.java:171-179`), plus Toasts in `Texting.java`. Not localized.
- [x] `FontTypeface`: only 4 fonts (default, sans-serif, serif, monospace). No custom font asset (`Typeface.createFromAsset` is not used). No letter spacing, line height, or text style presets.
- [x] `SplashActivity.java` is only for the Companion/REPL. No Android 12+ SplashScreen API theme. `XmlConfig.writeLauncher` writes background and foreground only, no `<monochrome>` layer for Android 13 themed icons; icon background is hard-coded white `#ffffff`.

### 10. Third-party UI libraries are old
- [x] `lib/osmdroid/osmdroid-5.6.6.aar` (2019) for Map. Old tile look and controls. No Google Maps or Mapbox option.
- [x] `lib/mpandroidchart/mpandroidchart.jar` old. Chart views have no entry animation found in the runtime.
- [x] ZXing barcode scanner uses old embedded capture activity (`com/google/zxing/client/android/AppInvCaptureActivity.java`). Not CameraX or ML Kit.
- [x] iOS: UIKit only, no SwiftUI. `Notifier.swift` custom dialog radius 6, `UIView+Toast` old toast library, min iOS 12.0.

### 11. Designer preview follows the same old look
- [x] `YaVisibleComponentsPanel.java`: phone preview list has only "Android Material", "Android Holo", "iOS". The "Android Material" mockup is the 2014 Material look. No Android 15 / Material 3 preview, no light/dark toggle for the app preview.
- [x] `Mock*.java` components in the designer mirror the same old widget styles.

### 12. Modern UI features that are missing (ideas)
- [ ] Bundle Material Components library; add `Theme.Material3.DayNight.NoActionBar` theme option and dynamic color support; choose a new default palette.
- [ ] Follow system dark mode: DayNight themes and default colors that come from theme attributes.
- [ ] New widget components: Card, Bottom Navigation/Tabs, Navigation Drawer, FAB, Snackbar, Chip, Bottom Sheet, Material Text Field (outline, helper text, error, max length, counter), Segmented Button, Number Stepper, Range Slider, Search Bar.
- [~] Modernize existing widgets: Material date range picker + 24-hour option; Material slider with ticks; Material 3 progress; ripple on ListView rows; ListPicker as bottom sheet; Button icon/elevation/loading; Image corner radius/circle/border; custom fonts from assets; status bar and nav bar color control. Done: Button `Loading` (patch 0068, section 116), status and navigation bar colors (patch 0077, section 125). The rest is open.
- [x] System notifications component with channels (`NotificationCompat`) and Android 13 permission. Added as `SystemNotification` (patch 0085, section 134): `Show`, `ShowWithId`, `Cancel`, `CancelAll`, `CanNotify`, `ChannelId`, `ChannelName`, event `PermissionDenied`. Still open: notification actions/buttons, reply actions, custom small icon choice, grouping, and an iOS version.
- [~] Splash screen API and themed (monochrome) app icon done in patch 0076 (section 124, verified in a real APK build); better generated adaptive icons still open.
- [ ] Predictive back and edge-to-edge on all supported versions (currently SDK 35+ inset handling only).
- [ ] Move hard-coded runtime strings to resources and localize them.
- [ ] Charts: upgrade MPAndroidChart, add animations and modern palette defaults.
- [ ] iOS: SwiftUI or modern UIKit components, system materials, SF Symbols, Dynamic Type.
- [ ] Designer preview: add Material 3 phone preview and a dark/light preview toggle.

### 13. Suggested UI improvement order
1. P1: Material Components library + Material 3 DayNight theme + dynamic color + new default palette.
2. P1: Fix hard-coded strings and white EditText in ListPicker; switch Notifier/DatePicker/TimePicker to Material/AppCompat dialogs; turn text suggestions back on in TextBox.
3. P1: Modernize main widgets (ListView ripple, Slider/Progress defaults, Spinner, TextBox max length/counter/error).
4. P2: Card, FAB, Bottom Navigation, Snackbar, Search Bar, Notifications components.
5. P2: Custom fonts, Image shapes, Button icons/elevation, Splash screen API, monochrome icon.
6. P3: Map/chart/ZXing upgrades, iOS UI update, Material 3 designer preview.

## Phase 5 - Modern devices, games, ads, and monetization (done)

Goal: check what apps and games need today: ads and income, modern input, background work, push, auth, ML, and current device features.
All items come from reading the runtime, buildserver, manifest writer, and bundled libraries.

### 14. Ads and monetization (biggest gap)
- [x] No ad support anywhere. No AdMob / Google Mobile Ads, no Google Play Services (`com.google.android.gms`), no `AdView`, no consent (UMP), no mediation or bidding. `lib/` has no ads, billing, or Play Services library.
- [x] No in-app purchases or subscriptions. No Google Play Billing library. No product query, purchase, restore, or subscription flow.
- [x] No Monetization category in `ComponentCategory.java`. The palette has no ad component.
- [x] Ad SDKs cannot be added today without manual work. The buildserver only uses jars/AARs present in `lib/` via `@UsesLibraries`. It does not resolve Maven/Gradle dependencies. There is no `AD_ID` permission handling, no consent flow, no test ad IDs, and no ad pause/resume/destroy lifecycle.
- [x] Extensions exist (buildserver handles `.aix` extensions), so AdMob could come as an extension today. But there is no official MIT ad or billing extension. A core component is better for beginners.
- [x] No analytics or crash reporting for built apps. ACRA 4.4.0 is used only by the Companion. No Firebase Analytics, Crashlytics, or Play Console crash hook.
- [x] No push notifications. No FCM (`firebase-messaging`), no device token, no topic subscriptions.
- [x] No Google Play Games Services: no sign-in, achievements, leaderboards, saved games, or multiplayer. `GameClient` uses Apache HTTP and an old `code.google.com` game server. Treat it as dead.
- [x] No in-app review or update flow (Play Core `ReviewManager`, `AppUpdateManager`).
- [ ] Suggest: new `Monetization` category with these core components:
  - `AdMob`: banner, interstitial, rewarded, rewarded interstitial, app open ads. Test mode property. Load/failed/closed events. Automatic UMP consent. Child-directed setting. Manifest entry for `APPLICATION_ID`. Test IDs in Companion. `AD_ID` handling.
  - `PlayBilling`: products, subscriptions, purchase/restore events, purchase history.
  - `Consent`: UMP privacy options and consent status.
  - `Analytics` and crash reporting wrapper.
  - `PushNotifications` (FCM): Android 13 permission request, token, topic subscribe, `MessageReceived` event.
- [ ] Or ship signed official MIT extensions first (faster), then move them to core.
- [ ] Build system work: bundle Play Services AARs and transitive libraries in `lib/`, add R8 keep rules, and merge the ads `APPLICATION_ID` meta-data. Add libraries only when the ad component is used, so ad-free apps stay small.

### 15. Games: what is missing
- [x] Input is single-touch only. `Canvas.MotionEventParser` uses `event.getAction()`, `getX()`, `getY()`. There is no `ACTION_POINTER_DOWN`, no `getPointerCount`, no pointer index. Two-finger controls (move + jump or shoot) do not work. Verified: 0 matches for pointer APIs in the runtime.
- [x] No keyboard, D-pad, or gamepad input. 0 matches for `onKeyDown`, `onGenericMotion`, `KEYCODE_DPAD` in the runtime.
- [x] No frame-synced game loop. `Clock` / `TimerInternal` uses `Handler.postDelayed` (default 1000 ms). It drifts and does not align to display frames. `Choreographer` / vsync is not used. No delta time.
- [x] No sprite animation, tilemap, camera/viewport, layers, or particles. `ImageSprite` has no frame animation or sprite sheet support. `Ball` is a simple circle. Collision is AABB only. Rotated sprites collide on unrotated bounds (`Sprite.java` line 469 TODO).
- [x] No physics helper, pathfinding, or tile grid. Only `TableArrangement` and `AbsoluteArrangement` exist for layout.
- [x] Sound is already low latency (`SoundPool` in `Sound.java`). Vibration exists in `Sound` and `Player`. This is a good base.
- [x] No haptics API beyond `Vibrator.vibrate`: no vibration effects or amplitude control.
- [ ] Suggest: `FrameClock` (Choreographer-based, delta seconds), multi-touch events on `Canvas` (events with pointer ID), keyboard/gamepad events, `SpriteSheet` animation on `ImageSprite`, `TileMap` component (Tiled JSON import), `Joystick` and `D-Pad` UI components, `ParticleEmitter`, haptics, and simple physics blocks (velocity, gravity, bounce).
- [ ] Add Play Games achievements and leaderboards for games (see section 14).
- [~] Performance: avoid per-frame object allocation in `Canvas`/`Sprite` draw and collision paths. Profile 60 fps on low-end devices. Native libs 16 KB page size: checked in section 127 (WebRTC `.so` ELF LOAD segments are 64 KB aligned; patch 0079 adds `zipalign -P 16`). Still open: profiling and allocation work, and a real WebRTC APK check.

### 16. Modern device and platform support
- [x] Target SDK is 36 (good) and AAB build exists. Predictive back is handled in `Form`, `ListPickerActivity`, full-screen video, and the scanner (API 33+ callbacks).
- [x] Edge-to-edge insets are handled only on Android 15+ (SDK 35, `VANILLA_ICE_CREAM`). Older versions keep old status/nav bar coloring. No per-screen bar color control.
- [x] `Permission` enum stops at Android 13 (`READ_MEDIA_*`). Missing `POST_NOTIFICATIONS`, `READ_MEDIA_VISUAL_USER_SELECTED` (Android 14 partial photo access), `BODY_SENSORS`, `SCHEDULE_EXACT_ALARM`, `USE_EXACT_ALARM`, `FOREGROUND_SERVICE*`, `NEARBY_WIFI_DEVICES`. `Texting` requests `POST_NOTIFICATIONS` as a raw string.
- [x] Camera uses `MediaStore.ACTION_IMAGE_CAPTURE` with `MediaStore.Images.Media.DATA` and `INTERNAL_CONTENT_URI`, plus deprecated `ACTION_MEDIA_SCANNER_SCAN_FILE` (`Camera.java` lines 188-254). No CameraX, no in-app preview. `ImagePicker` uses `ACTION_PICK` on `INTERNAL_CONTENT_URI` (old gallery intent; scoped storage risk). No Android 13+ Photo Picker.
- [x] No background execution. `TimerInternal` is an in-process `Handler`. Built apps have no WorkManager, AlarmManager, JobScheduler, foreground service, or boot receiver (`CreateManifest.java` writes no `<service>`). Timers stop when the app is killed. Clock `TimerAlwaysFires` only works while the process lives.
- [x] No foreground service types or notification flow for long tasks (music, tracking, uploads).
- [x] `android:requestLegacyExternalStorage="true"` is still written in the manifest. It is ignored on Android 11+.
- [x] Runtime still uses Apache HTTP legacy (`<uses-library org.apache.http.legacy>`). `GameClient`, `Camera`, and old auth helpers depend on it.
- [x] Auth: only old Google `AccountManager` (ClientLogin) helpers (`AccountChooser`, `ClientLoginHelper`, `OAuth2Helper`, `FusiontablesControl`). Google deprecated this. No OAuth2 browser flow, Google Sign-In, Sign in with Apple, passkeys/Credential Manager, or biometric app lock.
- [x] Networking: `Web` uses `HttpURLConnection`. There is no WebSocket client, no HTTP/2 client (OkHttp), no server-sent events. `WebViewer` has `CookieManager`, but no `WebViewAssetLoader`, file chooser, or modern WebView permission flow.
- [x] `FirebaseDB` uses legacy `firebase-client-android-2.5.0.jar` (2016 SDK, `com.firebase.client.*`). Modern Firebase SDKs (Realtime Database/Firestore, Auth, Analytics, FCM) are absent.
- [x] No ML on Android core. iOS has `PersonalImageClassifier`, `PersonalAudioClassifier`, `PosenetExtension`, `FaceExtension`. Android has no TFLite or ML Kit dependency. `lib/` has only old TensorFlow.js bundles and a mobilenet model.
- [x] No adaptive layouts: no `WindowSizeClass`, foldable/posture handling, display cutout mode, or tablet/TV/Wear layouts. `Sizing` is fixed/responsive only at the Form level.
- [x] No app shortcuts, widgets, quick settings tiles, share-target registration, or App Links/universal links by default.
- [x] Bluetooth: classic `BluetoothClient`/`BluetoothServer` exist with Android 12 permission handling. No Android BLE component (iOS has `BluetoothLE`).
- [ ] Suggest: Photo Picker, CameraX, and modern MediaStore APIs. WorkManager + exact alarm + foreground service components. FCM push. Credential Manager/passkeys, Google Sign-In, and Sign in with Apple. OkHttp/WebSocket. Modern Firebase SDK. TFLite/ML Kit components on Android. `WindowSizeClass`/adaptive layout and cutout support. App Links, shortcuts, widgets. Android BLE. Play In-App Updates and Review.

### 17. Order for this phase
1. P1: Monetization foundation. Play Services dependency pipeline, official AdMob component with consent and test mode, Play Billing component, `AD_ID` and privacy manifest entries.
2. P1: Ads safety: UMP consent, child-directed flag, test IDs in Companion, data safety and ads policy notes in docs.
3. P1: Games: multi-touch Canvas, FrameClock/Choreographer loop, sprite sheet animation, keyboard/gamepad, joystick component.
4. P2: Live services: FCM push, modern Firebase SDK, Play Games services (achievements, leaderboards, multiplayer), analytics.
5. P2: Modern device: Photo Picker, CameraX, WorkManager/background tasks, foreground services, permission enum update.
6. P2: Platform: auth (Credential Manager/passkeys, Google Sign-In, Apple sign-in), adaptive layouts, App Links, widgets/shortcuts, Android BLE.
7. P3: ML on Android (ML Kit/TFLite), tilemap/physics, WebSocket/OkHttp, in-app review/update.
8. P3 iOS: StoreKit in-app purchases, App Tracking Transparency consent for ads, Sign in with Apple, push.

## Phase 6 - App Inventor editor UI/UX and database/backend connections (done)

Goal: plan an update for the App Inventor editor itself, and check how built apps connect to databases, Firebase, Supabase, and other backend services.
All items come from reading the editor client code, Blockly setup, CSS, runtime components, and bundled libraries.

### 18. App Inventor editor UI/UX: current state
- [x] Tech base: GWT 2.8.1-patched (`lib/gwt`) plus compiled Blockly (`lib/blockly`), built with Ant. No modern frontend framework or component build. Hard to change and slow to evolve.
- [x] Default UI is "neo" (`Ode.getUserNewLayout()` returns true). "Classic" is still available. `UISettingsWizard` switches classic/modern and light/dark.
- [x] Dark mode exists for neo (`darkNeo.css`, `DarkModeImagesNeo.java`) and for Blockly (`themes/darkTheme.js`). Good base.
- [x] Palette search exists (`AbstractPalettePanel.java`: `TextBox searchText`, `Filter`). Good, but it only filters component names; no fuzzy match or recent/favorite list.
- [x] Autosave exists (`BlocksEditor`, `DesignerEditor`, `ProjectEditor`, `YaBlocksEditor`). Shortcut help dialog exists (`ShowShortcutsAction.java`).
- [x] No responsive layout. `@media` rules are missing in `neo.css`, `darkNeo.css`, and the classic CSS (only `bootstrap.min.css` has them). `index.jsp` has a viewport meta tag, but the editor is fixed for desktop. Editing on tablets and phones is not practical.
- [x] No PWA or offline mode. No service worker and no web app manifest in `appengine/war`. The editor needs network for every load. It cannot be installed or used offline.
- [x] Designer has no undo/redo (only Reset). The blocks editor has Blockly undo/redo, so the design side is weaker.
- [x] No real-time collaboration, comments, or version history/restore in the project editor (no collaborator or comment code under `client/editor/youngandroid`).
- [x] Designer preview: phone preview is only "Android Material" (2014 look), "Android Holo", or "iOS". No dark preview and no Android 15/Material 3 or modern iOS preview.
- [x] Blockly themes are Classic and Zelos plus dark. No high-contrast/large-text theme option, no color-blind-safe block palette option.
- [x] Dialogs/panels are hand-built GWT widgets (`Dialog.java`, `*.ui.xml`), so styling is spread across Java and CSS. Hard to keep consistent.

### 19. Editor UI/UX update plan
P1 - quick wins on the current stack:
- [ ] Better palette search: fuzzy match, synonyms, recent and favorite components, keyboard navigation, and show the matching category.
- [ ] Designer undo/redo: snapshot project state on component/property change; keep Reset as a separate command.
- [ ] Responsive neo layout: add CSS breakpoints; collapse palette/properties into drawers; touch targets of 44 px; read-only phone/tablet preview mode.
- [ ] PWA: add a web app manifest and service worker caching static JS/CSS/images/fonts; offline banner; never queue project saves silently.
- [ ] Accessibility pass (WCAG 2.2 AA): focus rings, ARIA labels on icon-only buttons, dialog focus trap, contrast in dark mode, larger-text setting, reduced-motion support.
- [ ] Preview upgrade: light/dark toggle for the app preview and new Material 3 / Android 15 and current iOS mockups that match the runtime.
- [ ] Blockly polish: persist zoom/theme per user, add high-contrast and color-blind-safe themes, show build/error badges on blocks.
- [ ] Onboarding: optional guided tour, templates gallery, contextual help and docs links in the property panel.

P2 - structural changes:
- [ ] Replace the classic/neo switch with one theme system (light/dark/system) and retire classic to cut code.
- [ ] Move the GWT client to a modern frontend (TypeScript + React/Svelte), or migrate screen by screen. Keep the server API, add a JSON RPC layer; drop GWT permutations for faster builds.
- [ ] Single design system: shared design tokens (color, spacing, type, radius), Material Symbols icons, reusable components for dialogs, tables, property editors.
- [ ] Real-time collaboration: presence, shared cursors, comments on blocks and components, version history with restore (needs backend support).
- [ ] Optional AI helper panel: explain errors, suggest blocks, draft small procedures; opt-in with teacher controls.
- [ ] Performance: code-split Blockly and designer bundles, lazy-load translations/tutorials, add long cache headers, faster project list.
- [ ] Add visual regression and accessibility tests (Playwright + axe) in CI for main editor flows.

P3 - ecosystem:
- [ ] Extension/component marketplace inside the editor: browse, one-click install, permission preview, update/version checks.
- [ ] Command palette (Ctrl/Cmd+K) for common actions and keyboard-first editing.
- [ ] Offline-first local projects with explicit sync (large work; decide after PWA cache).

### 20. Database and backend connections: current state
- [x] TinyDB: local key-value store on `SharedPreferences` (JSON text). Good for settings and high scores. No queries, no relations, no encryption. Values with secrets are stored in plaintext on the device.
- [x] No local SQL database component. `SQLiteDatabase` is used only internally (`HashDatabase`, CloudDB offline cache). No Room, no SQL query blocks.
- [x] DataFile: reads CSV/JSON assets into rows/columns for charts and lists. Read-only, not a database.
- [x] TinyWebDB: old demo key-value web service. Default `http://tinywebdb.appinventor.mit.edu/`, Apache HTTP legacy, no authentication, cleartext HTTP.
- [x] CloudDB: Redis key-value with realtime listener and offline sync. Uses Jedis. Properties: `RedisServer` (DEFAULT = MIT server configured by `clouddb.server` in `appengine-web.xml`), `RedisPort` (default 6381), `ProjectID`, `Token` (auto-filled for DEFAULT), `UseSSL`. Self-hosted Redis is possible. Takes a whole project ID and token; no per-user auth, no SQL, no queries or relations. Adds hard-coded legacy root certificates (COMODO/AddTrust, DST X3) plus system certs.
- [x] FirebaseDB: legacy `firebase-client-android-2.5.0.jar` (2016, `com.firebase.client.*`). Properties `FirebaseURL` (DEFAULT uses a server-provided URL), `ProjectBucket`, `FirebaseToken`. Android only: no `FirebaseDB.swift` on iOS. No modern Firebase SDK: no Firestore, Firebase Auth, Storage, Cloud Functions, or Remote Config.
- [x] Spreadsheet: Google Sheets API with a service-account JSON asset. Works, but setup needs a Google Cloud project and service account; pulls in 11 libraries (Google API client, Jackson, Guava, gRPC context, etc.). Patch 32 (section 71) removes the unused `google-oauth-client-jetty`, `jetty`, and `jetty-util` jars from this component. Permissions include `ACCOUNT_MANAGER` and `GET_ACCOUNTS` though the service account flow does not need them. No in-app OAuth flow.
- [x] Web: general HTTP client over `HttpURLConnection`. Methods: `Get`, `PostText`, `PostFile`, `PutText`, `PutFile`, `PatchText`, `PatchFile`, `Delete` (encoding variants too). `RequestHeaders` is a list of `[name, value]` pairs with no restrictions, so `apikey` and `Authorization: Bearer ...` can be set. Also cookies, timeout, `JsonTextDecode*`, `JsonObjectEncode`, `XMLTextDecode*`, `UriEncode`/`UriDecode`.
- [x] So Supabase (PostgREST) or any REST API can work today through `Web` + `RequestHeaders`, but only partially. Limits: one global `RequestHeaders` list shared by all requests; no query builder; no multipart upload; no retry/backoff; no WebSocket/realtime; no Supabase Storage; no RLS guidance (see `docs/SECURITY-CHECKLIST.md`). Done since: per-request headers and a response-headers event (patch 0083, section 132: `GetWithHeaders`, `PostTextWithHeaders`, `GotResponseHeaders`); local session helper `Session` (patch 0082, section 131).
- [x] Missing in core on both platforms (search found no code): Supabase, Firestore, Realtime Database (modern SDK), Firebase Auth, Postgres, MySQL, MongoDB, Airtable, Notion, GraphQL, WebSocket, MQTT, Redis client outside CloudDB.
- [x] iOS parity: CloudDB, TinyWebDB, Spreadsheet, Web exist; `Web.swift` has `RequestHeaders`. `FirebaseDB` does not exist on iOS. No Supabase etc. on either platform.
- [x] ChatBot (Experimental): MIT proxy, default provider ChatGPT, API key/model fields, conversation reset; `CreateImage` only supports Gemini; uses protobuf 4.28.1.
- [x] Key safety: keys and tokens put in Designer properties or blocks are stored in the project file and inside the APK/AAB, where anyone can extract them. No secure storage component (Android Keystore / iOS Keychain) existed. Patch 0080 (section 128) adds the Android Keystore based `SecureStorage` component for tokens saved at run time; Designer properties are still stored in the project file and the APK.

### 21. Database and backend plan
P1 - foundation:
- [x] Secure storage component: patch 0080 (section 128) adds the Android `SecureStorage` component (Android Keystore AES-256-GCM, `Save`, `Get`, `HasKey`, `Remove`, `Clear`, `Keys`). Still open: EncryptedSharedPreferences, iOS Keychain, and the security docs (never to ship service-role/admin keys; Row Level Security and Firebase rules).
- [~] Upgrade `Web`: per-request headers (new call variant), response status and headers events, retries/timeout defaults, multipart file upload, binary/base64 body, `Content-Type` handling; optional OkHttp/HTTP2 and WebSocket. Done: `GetWithHeaders(url, headers)`, `PostTextWithHeaders(url, text, headers)`, `GotResponseHeaders(url, headers)` event (patch 0083, section 132); response status is already in `GotText`/`GotFile`; retries with growing waits via `MaxRetries` and `RetryDelayMs` for connection errors and timeouts (patch 0086, section 135). Still open: timeout defaults, multipart upload, binary/base64 body, `Content-Type` helper, OkHttp/HTTP2/WebSocket, status-only event.
- [ ] Supabase component: URL + anon key, auth (sign up/in/out, session refresh, magic link), select/insert/update/delete/upsert with filter/order/limit, JSON decode to App Inventor lists/dicts, Storage upload/download, Realtime via WebSocket later.
- [ ] Modern Firebase components: Firestore read/write/query/listen, Firebase Auth (email, Google, anonymous), Storage; replace legacy `FirebaseDB` with a migration path; add iOS sources.
- [x] Local SQL component: patch 0081 (section 129) adds the Android `SQLite` component (`Execute`, `Query`, `bindArgs` with `?` placeholders, `ErrorOccurred`, `DatabaseName`, `Close`). Still open: a guided no-SQL API, transactions helper, and iOS parity. The user writes SQL text; the blocks show how to use `bindArgs`, but nothing stops string concatenation.
- [ ] Real-time sync layer: shared interface (store/get/remove/listen, offline queue) with CloudDB, Firebase, and Supabase implementations; use WorkManager for retry.

P2 - wider integrations:
- [ ] GraphQL client block (query/mutation, variables, headers).
- [ ] WebSocket client block and MQTT client block (IoT).
- [ ] "Connect to REST API" wizard: base URL, default headers, sample request, JSON path picker, test button, generated block call. Covers Airtable, Notion, Baserow, custom servers.
- [ ] Google: in-app Google Sign-In/OAuth for Sheets and Drive; keep service account option; drop unneeded permissions from Spreadsheet.
- [ ] Redis self-host guide and connection test in CloudDB; modern TLS roots.

P3 - polish:
- [ ] Offline/local-first cache with conflict handling for REST components.
- [ ] Database export/import (JSON/CSV), backups, schema view.
- [ ] Worked examples and security notes in docs for Supabase, Firebase, Sheets, REST auth, and rules.

### 22. Order for Phase 6
1. Editor quick wins: better palette search, designer undo/redo, responsive layout with drawers, PWA cache, accessibility pass, light/dark app preview.
2. Editor structural: one light/dark/system theme, Blockly upgrade, start frontend migration, add UI tests.
3. Backend P1: `Web` upgrade, `SecureStorage`, Supabase component, modern Firebase, local SQLite component.
4. Backend P2: GraphQL, WebSocket, MQTT, REST setup wizard, Google OAuth, sync layer.
5. Editor P2/P3: collaboration/comments/version history, AI helper, extension marketplace, command palette.

## Phase 7 - Trendy and profitable app/game template plan (done)

Goal: plan a set of modern, useful, and income-friendly templates (apps and games) that fit App Inventor, and upgrade the template system that shows them.
All items come from reading `appengine/war/templates/`, `TemplateUploadWizard.java`, `ProjectServiceImpl.java`, and `NoProjectDialogBox.java`.

### 23. Template system: current state
- [x] 12 built-in templates live in `appengine/war/templates/<Name>/`: HelloCodi, HelloPurr, HelloPurrStarter, MoodRing, MyToDoList, SoundLibrary, DontGetFaked, DIYBookClub, MapTheMovement, SnapchatRemix, SimpleChatbot, TranslateApp. Most are school/beginner tutorials. No monetized business or arcade-game templates.
- [x] Each template has `<Name>.json`, `<Name>.zip` (a normal project export with `youngandroidproject/project.properties`, `src/.../*.bky/.scm/.yail`, `assets/`), `screenshot.png`, and `thumbnail.png`. Optional `<Name>.asc` is base64 of the AIA for direct URL open. `TemplateUploadWizard` expects `.zip` and `.asc`.
- [x] JSON fields are fixed: `name`, `subtitle`, `description`, `screenshot`, `thumbnail`. `TemplateInfo(JSONObject)` strips quotes by hand (`substring(1, len-1)`) and reads every key with no null check, so one missing key breaks parsing.
- [x] No metadata for category, tags, difficulty, components used, backend, monetization, required new components, version, or language. No filtering or search in the template dialog.
- [x] Entry points: the Projects toolbar "Import template" button (`ImportTemplateAction` -> `TemplateUploadWizard`), plus `NoProjectDialogBox` with three fixed buttons: HelloCodi, SimpleChatbot, and a remote YR translate tutorial loaded from `appinventor.mit.edu/yrtoolkit/yr/aiaFiles/hello_bonjour/translate_tutorial.asc` (breaks if the host is unreachable).
- [x] External template repositories by URL are supported (`templates.json` + per-template folders, CORS needed).
- [x] No automated validation for templates; broken zips, personal paths (`ai_test`), missing assets, dead links, or embedded keys would not be caught.
- [x] No template-level build test and no check that a template uses the current theme/components.

### 24. Template system upgrades (do first)
- [x] Extend JSON (backward compatible, null-safe parser in `TemplateInfo`): add `id`, `category`, `tags[]`, `level` (Beginner/Intermediate/Advanced), `minutes`, `components[]`, `backend` (none/TinyDB/CloudDB/Supabase/Firebase/Sheets/REST), `monetization` (none/ads/rewarded/IAP/subscription), `requires[]` (e.g. Ads, Billing, Push, background timer), `appTheme` (light/dark), `screenshot`, `thumbnail`, `screenshotDark`, `screenshots[]`, `version`, `updated`, `languages[]`, `license`. Patch 40 (section 79) adds all fields to `TemplateInfo` and to the MCP template checks/list output. Section 86 adds the optional `screenshots[]` list of extra preview images to the MCP checks, the authoring tool, and the gallery multi-screen preview. Section 89 adds the optional `variant` field (`Starter` or `Complete`).
- [~] New template gallery UI in `TemplateUploadWizard` / New Project dialog: category tabs or filters, search, larger preview with 2-3 screens, badges ("Needs Ads component", "Uses CloudDB", "Beginner - 30 min"), "what you will build" and "components used" sections, light/dark screenshot switch, and a "Use template" button that makes a copy. Patch 44 (section 84) adds template search, a category drop-down, metadata badges, a components/theme/license details section, and a light/dark screenshot switch using `screenshotDark`. Patch 45 (section 85) adds the "What you will build" heading and renames the confirm button to "Use template", with a guard when no template is selected. Patch 46 (section 86) adds the optional multi-screen preview with `screenshots[]` and Previous/Next controls. Patch 48 (section 88) moves the new gallery and template button labels into `OdeMessages`. Still open: the gallery inside the New Project dialog as a full tab layout. Section 93 translates the new labels into `es_ES`, `pt_BR`, `fr_FR`, `de`, `ja`, and `zh_CN`; section 94 translates the other 14 locale files, so all 20 locale files now have the new labels.
- [~] Add a "Templates" tab to New Project flow and a "Browse templates" shortcut on the welcome screen. Bundle the YR tutorial locally instead of a live remote URL. Patch 42 (section 82) changes the welcome dialog to use the local built-in `TranslateApp` template. Patch 43 (section 83) adds the "Browse templates" button to the welcome dialog. Patch 47 (section 87) adds a "Templates" button to the New Project dialog that opens the template gallery. Still open: a true tab layout in the New Project flow. The new labels now use `OdeMessages` keys (section 88). Section 93 adds translations to 6 locales, and section 94 adds the remaining 14, so all 20 locale files now have the new labels.
- [~] Variants per template: `Starter` (UI and empty events to fill in) and `Complete` (working app). Both use the same metadata family. Section 89 adds the optional `variant` field, MCP validation, the authoring `--variant` flag, and a gallery badge. Section 92 tags the existing `HelloPurrStarter` folder as `Starter` and `HelloPurr` as `Complete`. Still open: Starter and Complete folder pairs for more templates.
- [x] Authoring tool: a CLI script (or Designer "Export as template" action) that takes an .aia + metadata + screenshots and writes the template folder. Add `README.md` in `appengine/war/templates/` for authors. Done in section 81: `tools/make_template.py` and patch 41 (`appengine/war/templates/README.md`).
- [~] Validation test in CI: for every template folder check JSON parses, required files exist, zip structure is valid, `project.properties` is clean, assets listed exist, no keys/emails/personal package paths/private URLs, screenshot and thumbnail sizes, no placeholder ad unit IDs, and run at least one build per template on the buildserver. Section 80 adds all offline checks to `validate_template` and `--check-templates` (MCP server 0.8.0). Still open: run the check on real source in CI (the source tree is not in this repo yet) and run one build per template on a buildserver.
- [x] Template QA checklist: tested in Companion and packaged build on Android 10+ and Android 15 (edge-to-edge, dark mode), large text and screen reader labels, no hard-coded secrets, assets are CC0/OFL or original, no real brand logos, no trademarked clones (avoid names like "Wordle" or "Flappy"), Play families/ads policy notes for kid-facing templates, simple "edit me" comments inside blocks. The checklist is in `appengine/war/templates/README.md`. Section 92 adds the edge-to-edge check, the trademarked-name examples, and the Play Families ad note.
- [~] Keep a `how-to-publish.md` in every commercial template: store listing text, privacy policy points, permissions used, ad/IAP placement, test plan. Section 91 adds a check for this file when `monetization` is `ads`, `rewarded`, `IAP`, or `subscription`, plus `--publish-doc` in the authoring tool. Still open: no commercial template folders exist yet.

### 25. Template catalog plan (trendy and income-friendly)
Monetization patterns: rewarded ads (extra life/hint), banner/interstitial ads, "remove ads" and premium packs via in-app purchases, subscriptions, or selling the template/source to small businesses. Ads and billing need Phase 5 components first; templates below note dependencies.

Pack A - AI and creator apps (trendy, needs ChatBot key handling):
- [ ] **AI Study Buddy** - AI chat, saved history, quiz/flashcards from notes. ChatBot + TinyDB + ListView. Income: rewarded ad for extra questions, premium study packs. Requires: secure key storage, text formatting.
- [ ] **AI Caption and Hashtag Maker** - pick photo, write caption and hashtags, copy/share. ChatBot (image), Sharing. Income: rewarded ads, remove-ads IAP.
- [ ] **AI Story Maker for Kids** - prompt -> short illustrated story (text + stock images). ChatBot. Income: one-time IAP unlock; no ads for kids (families policy).
- [ ] **AI Interview/Resume Helper** - form questions -> drafted answers, copy/share. ChatBot. Income: premium templates IAP.

Pack B - Productivity and learning (steady demand):
- [ ] **Habit Tracker with Streaks** - daily check-ins, streaks, charts, reminders. TinyDB + charts. Income: premium themes/analytics IAP, optional ads. Requires: notifications, background timer.
- [ ] **Budget and Expense Tracker** - categories, monthly budget, pie/bar charts, CSV export. TinyDB dicts + charts + File. Income: remove-ads IAP, premium reports. Requires: modern UI, local SQLite later.
- [ ] **Focus Timer (Pomodoro)** - timer, breaks, stats, dark theme. TinyDB. Income: ads or IAP. Requires: foreground timer/notifications.
- [ ] **Flashcards with Spaced Repetition** - decks, TTS pronunciation, speech practice, translator. TextToSpeech + SpeechRecognizer + Translator + TinyDB. Income: premium decks IAP. Works mostly today.
- [ ] **Meal Planner and Shared Shopping List** - recipes, weekly plan, shared list. TinyDB + CloudDB. Income: ads/premium packs.
- [ ] **To-Do and Reminders (upgrade of MyToDoList)** - due dates, priorities, filter, dark/light, multi-list. TinyDB + ListView. Income: premium themes; requires notifications.
- [ ] **Class Quiz / Teacher Sheet Sync** - load questions from Google Sheet or CSV, timer, scores. DataFile/Spreadsheet. Income: school packs.

Pack C - Small business starter apps (high willingness to pay; good as sold templates):
- [ ] **Local Shop Catalog and Order** - product list with images and prices, cart, order via WhatsApp/email (or Sheets). TinyDB + ListView + Sharing/Web. Income: business pays for branding, online catalog add-on.
- [ ] **Appointment Booking (salon/clinic)** - services, choose date/time, request booking. DatePicker/TimePicker + CloudDB or Sheets. Income: paid template, SMS/notification reminders via later phase.
- [ ] **Event RSVP and QR Check-In** - invite form, guest list, QR scan entry, CSV export. BarcodeScanner + CloudDB/Sheets + File. Income: paid template per event.
- [ ] **Loyalty Stamp Card** - QR code or 4-digit code stamp per visit. TinyDB/CloudDB. Income: subscription for shop.
- [ ] **Community/Church Announcement Hub** - announcements, events, map, contact buttons. Sheets/CloudDB + Map. Income: low-cost paid template; easy monthly updates.
- [ ] **Receipt/Invoice Maker** - item list, totals, share text/HTML, print via WebViewer. TinyDB + Sharing. Income: paid pro version. Requires: PDF component (Phase 5 idea) for a clean PDF.

Pack D - Arcade and casual games (ads-friendly; works with current Canvas now, better with Phase 5):
- [ ] **Tap Reflex Arcade** - targets appear, tap fast, 30s rounds, high scores. Canvas + Sprite + Clock + Sound + vibration. Income: rewarded ad for extra round, remove-ads IAP. Works today with single touch. Upgrade to FrameClock.
- [ ] **Endless Jumper (side-scroller)** - one-tap jump over gaps, distance score, revive. Canvas + ImageSprite + collision + TinyDB. Income: rewarded revive ads, IAP. Requires: FrameClock, sprite animation.
- [ ] **2048-style Merge Puzzle** - 4x4 grid, swipe merge, undo. TableArrangement/Canvas + gestures + TinyDB. Income: rewarded undo, IAP. Requires: smooth animations.
- [ ] **Daily Word Puzzle (original name)** - 5-letter daily word, emoji share text, streaks. TinyDB + Sharing. Income: rewarded hint ads, remove-ads IAP. Requires: bundled word list asset; avoid the Wordle trademark.
- [ ] **Trivia Quiz Rush** - AI-generated or bundled questions, lifelines, leaderboard. ChatBot + TinyDB/CloudDB + charts. Income: rewarded lifelines, ads, IAP.
- [ ] **Brain Trainer (memory, math, reaction mini-games)** - 3 mini-games, progress charts. Canvas + TinyDB + charts. Income: ads, premium modes.
- [ ] **Tic-Tac-Toe / Connect Four with Friends** - room code, turn sync, rematch. CloudDB. Income: rewarded rematch ads, IAP. Works today with CloudDB; better with Supabase later.
- [ ] **Brick Breaker / Pong Retro** - paddle by touch, bricks/paddle with Ball/Canvas. Income: ads, IAP levels.
- [ ] **Idle Clicker / Virtual Pet** - tap to earn, upgrades, save. TinyDB + Clock. Income: rewarded boost ads, IAP. Requires: offline/background progress timer and notifications.
- [ ] **Party Quiz Show** - host screen + phones as buzzers via CloudDB. Income: event/party paid pack.

Pack E - Health and lifestyle (simple, ad/IAP-friendly):
- [ ] **Water and Fitness Log** - reminders, daily goals, charts. TinyDB + charts. Income: ads, premium themes. Requires: notifications.
- [ ] **Breathing / Sleep Relax Timer** - guided timer with sounds, dark UI. Player/Sound + Clock. Income: ads or IAP packs.

### 26. Template rollout order
1. P1 (works today, no new components): Tap Reflex Arcade, 2048-style Merge (basic), Memory Match, Brick Breaker, Daily Word Puzzle, Flashcards, Budget Tracker, Habit Tracker (in-app reminders), To-Do Reminders, Local Shop Catalog, Community Hub, Meal Planner + shared list, Tic-Tac-Toe with Friends, Group Trip Splitter.
2. P1 template system: metadata schema + gallery filters + authoring script + CI validation + bundle YR link locally.
3. P2 (after Phase 5 ads/billing/push/UI): add ad/IAP placements to all game and app templates; AI templates with secure keys and consent; booking/RSVP/reminders with notifications; Pomodoro/Idle with background timers; Endless Jumper with FrameClock.
4. P3 (after Phase 6 backend and ML work): Supabase-backed templates (shared lists, rooms, auth), modern Firebase templates, local SQLite apps, GraphQL/WebSocket examples, ML camera templates (object/face/plant ID).

## Phase 8 - Extra sweep: security, dependencies, build, CI, accessibility (done)

Goal: read the parts not covered in earlier phases: server-side URL fetch, account security, build/release setup, CI, dependency versions, manifest defaults, and WebViewer settings.
All items come from reading source and listing bundled jars. No build or test was run.

### 27. Security and server (new findings)
- [x] **Server-side URL fetch can be abused (SSRF and local file read).** `UrlImportWizard` sends the URL typed by the user to `ProjectService.importMedia`. `CommonProjectService.importMedia` (lines 409-435) does `new URL(urlString).openStream()` with no scheme or host allowlist, no timeout, and no size cap, then returns the bytes (base64) to the caller. A logged-in user can make the server open internal URLs or `file://` paths. Fix: allow only http/https, block loopback/private/link-local addresses and re-check after redirects, set connect/read timeouts, and cap the size.
- [x] `YoungAndroidProjectService.getURLContents` (line 1009) also opens arbitrary URLs for gallery/import content (`content.getUrlcontent()` line 815) with the same missing checks. Apply the same guard.
- [x] **No explicit CSRF protection found in server RPC code** (0 matches for XSRF/CSRF tokens in `appengine/src`), while auth cookies miss `SameSite` (Phase 1 item). GWT RPC needs its own content type, which lowers the risk, but add `SameSite=Lax/Strict`, origin checks, and a token for state-changing servlets.
- [x] **Account security gaps:** no password reset, email verification, login attempt throttling/lockout, CAPTCHA, or 2FA flow found in server code. Account deletion exists (`UserInfoServiceImpl.deleteAccount`, flag `auth.deleteaccountallowed`, default true). Add reset, email verify, login throttling, and optional 2FA. Login throttling added in patch 14 (section 52); password reset request throttling added in patch 23 (section 62); email verification and 2FA are still open.
- [x] **AIA signature check is off by default.** `FileImporterImpl` only calls `ZipSigner.verifyZip` when `aia.verify_key` is set; the default is empty. Good optional hardening for hosted sites.
- [x] **WebViewer hardening:** `WebViewer.java` sets `setAllowFileAccess(true)` while JavaScript is on and a JS bridge (`AppInventor`) is attached. Set `allowFileAccess(false)` unless needed, keep the bridge minimal (it is used for `WebViewString`), and set a strict mixed-content policy.
- [x] **Generated-app manifest defaults are unsafe.** `CreateManifest.java` writes no `android:allowBackup`, so it defaults to true (TinyDB data can go to cloud backup), and writes no `dataExtractionRules`/`fullBackupContent` for Android 12+. `network_security_config` sets cleartextTrafficPermitted="true" for all hosts, so apps allow plain HTTP everywhere. Consider `allowBackup=false` (or explicit rules) and cleartext off by default with per-domain opt-in.
- [x] **End-of-life jars in use:** `log4j-1.2.16.jar` is copied into the server WAR for keyczar (`appengine/build.xml:291`). Log4j 1.x is EOL since 2015 and has known CVEs. `keyczar-0.66-080111` (2008 crypto library) depends on it. Also old or duplicated: `commons-fileupload-1.2.2` (2011, CVE-2014-0050), `commons-io-2.0.1`, `commons-codec-1.7`, `gson-2.1`, `bcprov-jdk15on-149` and `bcprov-jdk15to18-166` both present, Guava 14/20/27 and protobuf 3.0.0/4.28.1 mixed, and `jetty-6.1.26` inside the Google Sheets libs. Patch 26 (section 65) replaces `log4j-1.2.16.jar` with `reload4j-1.2.27.jar`, a maintained drop-in replacement with the same `org.apache.log4j` API. Still open: replace keyczar with JDK `KeyStore`/standard crypto (keyczar 0.66 is still the old jar, now running on reload4j), and remove duplicate old jars. Patch 29 (section 68) removes the old `protobuf-java-3.0.0.jar` and regenerates the ChatBot, ImageBot, and Translator token classes with protoc 28.1 for `protobuf-java-4.28.1.jar`. Patch 30 (section 69) replaces the old Bouncy Castle 1.49 and 1.66 jars with Bouncy Castle 1.87 (`bcprov`, `bcutil`, `bcpkix` jdk18on). Patch 31 (section 70) upgrades twitter4j from 3.0.5 to 4.0.6. Patch 32 (section 71) removes the unused Jetty 6 jars and the `google-oauth-client-jetty` jar from the Google Sheets runtime libraries. Patch 34 (section 73) removes four unused old jars from `lib/oauth`.
- [x] Self-hosted server Jetty is 10.0.19 (December 2023) in `image/opt/appinventor/jetty-home`; update to the current 10.0.x or 12 line.
- [x] Pattern scan for common hard-coded secrets (`AIza...`, `sk-...`, PEM private keys, literal passwords) in appinventor sources found no matches. Good baseline. This was a simple pattern scan, not a full audit.

### 28. Build, release, and CI
- [x] Only one workflow, `.github/workflows/ant.yml`. It runs on push only (no PR trigger, no manual dispatch), has no dependency cache, sets JDK 17, runs `MakeAuthKey`, `ant noplay`, `ant tests`, `ant PlayApp`, and uploads reports and the Companion APK. Missing: checkstyle/static analysis, dependency and secret scanning, iOS build, docs build, template validation, and a release/signing dry run. Upgraded in patch 16 (section 54): PR and manual triggers, read-only permissions, concurrency cancel, timeout, template check step, report upload on failure. Still missing: checkstyle/static analysis, dependency and secret scanning, iOS build, docs build, release dry run.
- [x] Code shrinking and obfuscation are opt-in. `RunR8` is used only for AAB builds and only when the buildserver starts with `--enable-r8` (`AndroidBuildFactory.enableR8`, default false). APK builds use D8 with no shrinking. Consider enabling R8 by default for AAB and adding an APK/AAB size check in CI.
- [x] Project size quota exists (`MAX_PROJECT_SIZE` in `YoungAndroidProjectService`) and `FileImporterImpl` caps each asset at `min(maxAssetSizeBytes, storage job size)`. The decompressed-zip cap is still missing (Phase 1 item).
- [x] No top-level NOTICE file; 31 license files exist under `lib/` for a mix of jars. Add an automated third-party license/NOTICE report.

### 29. Other product and UX gaps found
- [x] The URL media import dialog (`UrlImportWizard.java`) is a bare text field labeled "Url:" plus an Import button. No progress display, URL validation, preview, or size info. Improve it together with the server guards from section 27.
- [x] Accessibility of generated apps is thin: only 4 runtime source files directly implement `AccessibleComponent` (screen-reader label support). Most components have no description/label API. Add broad content-description support and tests.
- [x] Account deletion is behind one flag and a simple action; check that it explains what is removed and what is kept.
- [x] The missing `allowBackup` default also has a privacy side: app data may be restored to another device without the user knowing. Document it once changed.

### 30. Suggested order for Phase 8
1. P1: fix `importMedia` SSRF/file read and the gallery fetch; add size and timeout limits.
2. P1: secure defaults: `allowBackup=false` (or rules), cleartext off by default, WebViewer `allowFileAccess(false)`, SameSite cookies and CSRF check.
3. P1: remove log4j 1.2.16 and keyczar usage, upgrade commons-fileupload/io/codec, gson, BouncyCastle, and Jetty; add dependency scanning to CI.
4. P1: CI upgrades: PR trigger, cache, checkstyle, secret scan, template validation, docs build.
5. P2: password reset, email verification, login throttling, optional 2FA; AIA verify-key docs; URL import UX.
6. P2: enable R8 by default for AAB with size tracking; add NOTICE/license report; add accessibility labels to more components.

## Phase 9 - MCP, license check, rename, first implementation batch (started)

### 31. MCP plan (worth adding)
- [x] Decision: yes. An MCP server gives AI tools grounded, read-only facts from the source instead of guesses.
- [x] Implemented v0.1 in `mcp/appinventor_mcp.py`: Python standard library only, MCP over stdio, protocol version 2024-11-05. Tools: `list_components`, `get_component_docs` (includes inherited members), `search_blocks`, `list_templates`, `validate_template`, `inspect_aia`. CLI option `--check-templates` for CI.
- [x] Tests in `mcp/test_appinventor_mcp.py` (6 tests) pass. Real-source runs: all 12 built-in templates pass checks; component, docs, and block lookups work.
- [x] P2 MCP tools done: docs search over `docs/markdown` (v0.2), `list_extensions`, and project directory check (v0.3).
- [x] P2 MCP tool done: template-based project creation with opt-in write mode (v0.5, see section 48).
- [x] Safety for write tools done for the one write tool: opt-in flag, path sandbox inside one output folder, no secrets in output, audit log.
- [x] P2 MCP tool done: `build_from_zip` (v0.6, section 60). Opt-in with write mode and `--buildserver-url` (or `APP_INVENTOR_BUILDSERVER_URL`); calls `/buildserver/build-all-from-zip` on a build server that runs with `--debug`.

### 32. License and trademark check
- [x] Root `LICENSE` is Apache License 2.0. It allows modification, redistribution, and commercial use. We must keep the license and copyright notices, add a NOTICE, mark changed files, and keep third-party licenses. See `docs/LICENSE-REVIEW.md`.
- [x] Added `NOTICE` (upstream had none at the root) with attribution, change notice, and trademark disclaimer.
- [x] Modified Java files carry `Modified by App Inventor-NEXT contributors, 2026.`
- [x] Third-party licenses in `lib/`: `lib/proguard/LICENSE.md` is GNU GPL v2 (build tool, separate program); `lib/kawa/LICENSE` is a permissive MIT-style license. Other jars need a license/notice report before shipping binaries.
- [x] Trademark risk: Apache 2.0 section 6 gives no trademark rights. "MIT" and "MIT App Inventor" are MIT trademarks. The name "App Inventor-NEXT" still contains "App Inventor". Added a non-affiliation disclaimer. Recommendation: use a distinct name or get written permission before a public launch; never use MIT logos.
- [x] Result: the plan does not violate Apache 2.0 if the rules are followed. The open risk is the name/trademark, not the license.

### 33. Rename to App Inventor-NEXT (started)
- [x] Done: root README title and fork notice, `NOTICE`, PLAN title, GitHub repository name `OmarTools/App-Inventor-NEXT`.
- [x] Kept on purpose: Java packages `com.google.appinventor.*`, class names, and `.aia` format, for compatibility with extensions, projects, and upstream patches. See `docs/BRANDING.md`.
- [ ] Later: product branding strings in the editor UI and generated docs from one central place.

### 34. Implementation batch 1 (done in local source tree; saved as a patch)
Patch: `patches/0001-security-and-correctness-fixes.patch` (applies cleanly with `git apply --check`).
- [x] New `SafeHttpFetcher`: http/https only; blocks loopback, private, link-local, carrier-grade NAT, cloud metadata, multicast, reserved, and IPv6 local addresses; validates every redirect (max 5); 15 s connect/read timeouts; 20 MB size cap.
- [x] `CommonProjectService.importMedia` uses `SafeHttpFetcher` and rejects `.`/`..` asset names. Fixes the server-side request forgery and local file read from section 27.
- [x] `YoungAndroidProjectService.getURLContents` uses `SafeHttpFetcher`; removed debug `LOG.info` noise.
- [x] `BuildOutputServlet`: nonce timeout fixed from `7200*1024` ms (~85 days) to 2 hours; HTML-escaped request URI in the store=1 page; Host header pattern check; removed `System.err` debug line.
- [x] `Security`: decrypt methods now turn malformed base64 and short strings into `EncryptionException` instead of unchecked runtime errors.
- [x] `AccountUtil`: `SecureRandom` for anonymous account IDs; replaced deprecated `new Long(...)` with `Long.toString(...)`.
- [x] Checks run: `javac` compile of `SafeHttpFetcher` and `AccountUtil` (Java 21), blocked-URL test harness (9 cases, all blocked), MCP unit tests (6 pass), template check on real source (12/12 pass), `git apply --check` on the patch (pass).
- [ ] Not run: full `ant` build, server Java tests, app runtime tests (no `ant`, no authkey, empty picrin submodule).

### 35. Repository and next steps
- [x] GitHub CLI is logged in as `OmarTools`. Repository `OmarTools/App-Inventor-NEXT` is now public (changed from private on 2026-12-28 at the owner's request). See the trademark note in section 32.
- [x] Repo contains the plan, license review, branding notes, MCP server and tests, and patch files. The 759 MB upstream snapshot is not uploaded yet.
- [x] Rename + MCP + patch are pushed in separate commits.
- [x] Next patch batch done: see section 36 (CORS, headers, cookies, zip import limits, REST token checks).
- [~] Still open: keyczar 0.66 replacement (log4j 1.2.16 is already replaced by reload4j in patch 26, section 65; server logging moved to `java.util.logging` in section 96, so reload4j now only serves keyczar). The `HttpOnly` cookie flag is done in section 97.
- [x] CI workflow for MCP tests and template check: `.github/workflows/mcp-tests.yml` in this repo runs the MCP tests and `python tools/test_make_template.py`. Patch 16 (section 54) adds a `Validate built-in templates` step to the source `.github/workflows/ant.yml`; it runs `python3 mcp/appinventor_mcp.py --root appinventor --check-templates` when `mcp/` is present in the source checkout. GitHub Actions itself was not run here (no source tree in this repo).
- [ ] Decide whether to import the full upstream source into the repository (about 759 MB; largest jar 79 MB).

### 36. Implementation batch 2 (done in local source tree; saved as a patch)
Patch: `patches/0002-http-security-and-import-hardening.patch` (applies cleanly on top of batch 1 with `git apply --check`).
- [x] `DownloadServlet` CORS: no longer reflects any `Origin` with credentials. It only allows the request's own origin, plus an optional comma-separated allowlist from the `download.cors.origin` flag. Also removed the wildcard CORS header on the 404 security response, and added `Vary: Origin`.
- [x] `DownloadServlet` `content-disposition`: fixed the ternary precedence bug so `attachment; filename=...` is sent when `inline` is absent. File names are cleaned by new `HttpHeaderUtil.sanitizeFileName` (also used in `BuildOutputServlet`).
- [x] Cookie flags: new `CookieUtil` sets `SameSite=Lax` and `Secure` on HTTPS (checks `X-Forwarded-Proto`). Used in `LoginServlet` (7 places), `OdeAuthFilter`, `AdminInfoServiceImpl`, and `LogoutServlet` (clear with `Max-Age=0`).
- [x] `HttpOnly` turned on in section 97 (`patches/0056-httponly-asset-token.patch`). `blocklyeditor/src/replmgr.js` now asks `/ode/assettoken` for a short-lived token and no longer reads `document.cookie`.
- [x] `FileImporterImpl` (AIA import): rejects unsafe zip entry names (leading `/`, `\\`, `..`, `.`, NUL, names over 1024 chars). Caps entry count (flag `max.project.import.entries`, default 5000) and total extracted bytes in a streaming loop (flag `max.project.import.megs`, default 100 MB). Fixes zip slip and zip bombs.
- [x] `RestServlet`: rejects tokens more than 60 s in the future (was only checking the 120 s age limit); JSON responses are built with `JSONObject` (no string concatenation injection); query params split on the first `=` and decode with UTF-8, with safe handling of bad percent escapes.
- [x] Checks run: `javac` compile of `CookieUtil` and `HttpHeaderUtil` (with small servlet stubs), `CookieUtil` header output check (HTTP, HTTPS, clear), `HttpHeaderUtil.sanitizeFileName` check (paths, traversal, empty), `git apply --check` (pass), grep for old cookie code (none left).
- [ ] Not run: full `ant` build, server Java tests, live login/download flow in a browser.

### 37. Implementation batch 3 (done in local source tree; saved as a patch)
Patch: `patches/0003-open-redirect-fix.patch` (applies cleanly on top of batch 2 with `git apply --check`).
- [x] `LoginServlet`: the `redirect` parameter is now limited to local paths by `sanitizeRedirect` (must start with one `/`, not `//`, no backslash, no control characters). External URLs and protocol-relative URLs are ignored. Applied in `doGet` and `doPost` (covers anonymous login, code login, and password login).
- [x] `LoginServlet.getQueryMap`: splits on the first `=`, decodes with UTF-8, and handles bad percent escapes safely.
- [x] `OdeAuthFilter`: the login redirect now URL-encodes the `redirect` parameter, so a crafted URI cannot add extra query parameters.
- [x] Checks run: `git apply --check` on patch 3 (pass); 2 files changed, +32/-6. Not run: full `ant` build or live login test.

### 38. MCP server v0.2 (done and pushed)
- [x] Added `search_docs` tool: case-insensitive search over `docs/markdown/**/*.md`, returns file, line, and a short snippet (max 3 hits per file, default limit 10).
- [x] `inspect_aia` now parses each screen `.scm` `$JSON` block and returns a sorted `components` list (from `$Type` values) and a `block_count` from `.bky` files. Unparsable screens are reported as issues.
- [x] Tests: 8 tests pass, including an optional real-source test (`APP_INVENTOR_ROOT`): all 12 templates pass, docs search works, and `HelloPurr.zip` returns components `[Button, Form, Sound]` with 4 blocks.
- [x] Next MCP ideas done in v0.3: project directory check and extension listing (see section 46).
- [x] MCP resources for component docs, templates, and docs done in v0.4 (see section 47).
- [x] Optional write tool with limits done in v0.5: `create_project_from_template` (see section 48).
- [x] Build submission through the buildserver API is done in MCP v0.6 (section 60). Section 98 adds `export_project_to_aia` (v0.12.0). Still open: more write tools with the same safety rules.

### 39. Implementation batch 4 (done in local source tree; saved as a patch)
Patch: `patches/0004-build-receive-and-token-hardening.patch` (applies cleanly on top of batch 3 with `git apply --check`).
- [x] New `ZipEntryUtil.isSafeEntryName`: rejects empty names, names over 1024 chars, leading or trailing `/`, backslashes, NUL/control characters, and `.`/`..` segments. `FileImporterImpl` now uses it (private copy removed).
- [x] `ReceiveBuildServlet`: checks the URI has 5 parts and the build folder name is safe; validates every zip entry name; skips directories; caps entries (flag `max.build.receive.entries`, default 1000) and total bytes (flag `max.build.receive.megs`, default 100 MB); ignores invalid `build.status` numbers instead of throwing.
- [x] `TokenAuthServiceImpl`: refuses to sign CloudDB, translation, or ChatBot tokens when the matching secret flag is empty (logs a severe message and returns null) instead of using an empty HMAC key.
- [x] Checks run: `javac` compile of `ZipEntryUtil` plus a test harness (bad and good names, passes); `git apply --check` on patch 4 (pass); MCP tests 8/8 pass with real source. Not run: full `ant` build, server Java tests.

### 40. Implementation batch 5 (done in local source tree; saved as a patch)
Patch: `patches/0005-buildserver-xxe-and-starter-fixes.patch` (applies cleanly on top of batch 4 with `git apply --check`).
- [x] `buildserver/util/ProjectUtils.extractProjectFiles`: skips directory entries, resolves canonical paths, rejects zip entries whose canonical path is outside `projectRoot`, and compares source files using canonical paths. Fixes the buildserver zip slip.
- [x] `Web.XMLTextDecodeAsDictionary`: new `createSafeSaxParser()` disables DOCTYPE declarations where supported, disables external general/parameter entities and external DTD loading, disables XInclude, and adds an `EntityResolver` that returns empty input. Fixes XXE.
- [x] `starter/StartSystem.java`: DEX cache directory now uses `java.io.tmpdir` + `dxcache` instead of hard-coded `/tmp/dxcache`, so it works on Windows.
- [x] Checks run: `git apply --check` on patch 5 (pass). Not run: full `ant` build or device XXE runtime test.

### 41. Implementation batch 6 (done in local source tree; saved as a patch)
Patch: `patches/0006-aistarter-hardening.patch` (applies cleanly on top of batch 5 with `git apply --check`).
- [x] `misc/emulator-support/aiStarter.py`: ADB calls now use argument lists without `shell=True`; `/replstart/:device` validates the device serial (first char alphanumeric, then letters/digits/`._:-`, max 128 chars) and returns 400 on bad input. Fixes shell command injection.
- [x] State-changing routes (`/start/`, `/emulatorreset/`, `/reset/`, `/replstart/`) now require the `Origin` (or `Referer`) host to be localhost/127.0.0.1, `*.appinventor.mit.edu`, or in `AISTARTER_ALLOWED_ORIGINS`; otherwise they return 403.
- [x] Checks run: helper tests passed for device and origin allow/deny lists (with a stub `bottle` module). New finding: vendored Bottle 0.12.13 imports removed modules (`imp`, `cgi`), so `aiStarter.py` cannot start on Python 3.12+ (fails on local Python 3.14).
- [ ] Open: upgrade vendored Bottle or replace it with a small stdlib server. Not run: real aiStarter start and browser flow.

### 42. aiStarter stdlib server (done in local source tree; saved as a patch)
Patch: `patches/0007-aistarter-stdlib-server.patch` (applies cleanly on top of batch 6 with `git apply --check`).
- [x] Replaced vendored Bottle usage in `aiStarter.py` with the Python standard library `http.server.ThreadingHTTPServer`. All routes are kept: `/ping/`, `/utest/`, `/ucheck/`, `/echeck/`, `/start/`, `/emulatorreset/`, `/reset/`, `/replstart/<device>`, plus `OPTIONS`.
- [x] Kept device validation, origin checks, and no-shell ADB calls from patch 6. Added `make_server(host, port)` and `main()` so tests can start the server on any port.
- [x] Check run: live local HTTP test on an ephemeral port (real server thread, Python 3.14). `/ping/` returns 200 JSON with CORS; unknown route 404; evil Origin on `/start/` and `/reset/` returns 403; encoded `;` in device name returns 400; empty device returns 400; valid `emulator-5554` returns 200 with 3 mocked adb calls checked; `/reset/` returns 200 JSON and calls shutdown. All pass.
- [x] Vendored `misc/emulator-support/bottle.py` was removed in patch 11 (section 49). Real browser flow with adb/emulator was not run.

### 43. Password hashing upgrade and bad-hash handling (done in local source tree; saved as a patch)
Patch: `patches/0008-password-hash-upgrade.patch` (applies cleanly on top of batch 7 with `git apply --check`).
- [x] New password hashes use PBKDF2-HMAC-SHA256 with 120,000 iterations and a 32-byte hash, in the format `sha256:iterations:salt:hash` (`PasswordHash.createHash`).
- [x] `PasswordHash.validatePassword` still accepts old `iterations:salt:hash` hashes (PBKDF2-HMAC-SHA1) and checks them with the stored iteration count.
- [x] Bad stored hashes (null, empty, wrong part count, bad hex, odd hex length, too-short or too-long salt/hash, iteration count outside 1000..10,000,000) return `false` now. Before, some of these threw `NumberFormatException` or index errors.
- [x] Null password returns `false`. Hex parsing is strict (no silent truncation of odd-length strings).
- [x] `LoginServlet` re-hashes an old-format hash to the new format after a good login. A failure here is logged and does not block the login.
- [x] License note: `PasswordHash.java` is BSD 3-Clause (Taylor Hornby). The original notice stays. Added to `docs/LICENSE-REVIEW.md`.
- [x] Check run: `javac -Xlint:all` passes; a Java test verified new hash good/bad, legacy SHA1 hash good/bad, and 12 bad-hash inputs (all return false without an exception). `createHash` took about 0.19 s and validation about 0.006 s on this machine. `LoginServlet` was not compiled (full appengine build needs the full toolchain).

### 44. Rendezvous server hardening (done in local source tree; saved as a patch)
Patch: `patches/0009-rendezvous-hardening.patch` (applies cleanly on top of batch 8 with `git apply --check`).
- [x] `misc/rendezvous/rendezvous.js`: POST body limit is 64 KB; larger bodies get 413. Before, there was no limit.
- [x] Bad JSON on `/rendezvous2/` gets 400 and does not crash the server. JSON must be an object (not null, string, or array).
- [x] `key` must match `^[A-Za-z0-9_.:-]{1,128}$` on POST and GET. Bad keys get 400. Repeated `key` fields in the form body are rejected.
- [x] `/rendezvous2/` queue keeps at most 100 entries. Bad stored queue JSON resets to an empty list instead of throwing.
- [x] IP from `X-Forwarded-For` takes the first value and is limited to 2..64 hex/dot/colon characters. Bad values become `unknown`. Text fields passed to the log worker are trimmed and length-capped (ip 64, version/api 64, user agent 512).
- [x] GET paths ignore query strings. Empty memcache results return an empty body. Log lines are capped at 200 characters.
- [x] The server exports its request handler and starts listening only when run directly. Env vars `RENDEZVOUS_HOST` (default `0.0.0.0`) and `RENDEZVOUS_PORT` (default `3000`) set the listen address.
- [x] `misc/rendezvous/logworker.js`: `recordVersion` now calls `done()` on `db.all` errors and on duplicate rows. Before, the lock stayed held until timeout. Fixed a `ReferenceError` (`version` -> `versionname`) in the duplicate-rows log line. Inputs are trimmed and length-capped. The `recordLog` insert has an error callback.
- [x] Check run: `node --check` passes for both files. A Node HTTP test with stub modules passed 20 checks: root page, OPTIONS/CORS, bad JSON (3 cases), bad keys (4 cases), oversize 413, store/read 2 messages, `first` log, legacy store/read, test endpoint, missing key, bad GET key, queue cap at 100 (oldest dropped), and 404. A worker test with a fake database passed the error, duplicate-row, and sanitize paths.
- [ ] Not checked: real memcached, workerpool processes, and SQLite. The Docker image still uses Ubuntu 16.04 and old Node, so a later update is needed.

### 45. Manifest safe defaults and label escaping (done in local source tree; saved as a patch)
Patch: `patches/0010-manifest-allowbackup-and-escape.patch` (applies cleanly on top of batch 9 with `git apply --check`).
- [x] `CreateManifest.java` now writes `android:allowBackup="false"` on the `<application>` element. App data (TinyDB, files) no longer goes to cloud backup by default.
- [x] New helper `buildserver/.../util/XmlEscape.java` escapes `&`, `<`, `>`, `"`, `'` for XML attributes. It drops control characters that are not valid in XML 1.0 and keeps valid surrogate pairs (emoji).
- [x] `cleanName` (app name and version name) and the project-name fallback label now use `XmlEscape.escapeAttribute`. Before, a quote or `<` in the app name could break the generated `AndroidManifest.xml`. `cleanName` still turns `&` into `and` for app and version names.
- [x] Check run: `javac` passes for `XmlEscape.java`; a Java test escapes a string with all five special characters, an emoji, and a control character, then parses the result with the JDK XML parser and gets the expected attribute value back. Null returns an empty string.
- [ ] Not checked: `CreateManifest` was not compiled (full buildserver build needs the full toolchain and Android SDK), and no APK was built. Android 12+ device-to-device transfer may still copy data with `allowBackup=false`; strict `dataExtractionRules` needs build resource files. Cleartext HTTP stays allowed for now (`network_security_config`); changing it breaks existing apps that use `http://` URLs.

### 46. MCP server v0.3: extensions and project folders (done and pushed)
- [x] `list_extensions`: finds `.aix` files under the source root, skipping `.git`, `node_modules`, `build`, `dist`, `.gradle`, `__pycache__`. Optional `directory` (must be inside the source root), `query` (path, component name, type, description), and `limit` (1..500, default 100).
- [x] Each `.aix` result shows: path, size, ok flag, issues, components (name, type, version, description, method/property/event counts), and Android permissions from `component_build_info.json`. Checks: unsafe zip paths, total size cap, `classes.jar`, `extension.properties` (type must be `external` when set), `components.json` or `component.json` present and valid JSON. Bad zip files become issues, not crashes.
- [x] `validate_project_dir`: checks an unpacked project folder. Checks: `youngandroidproject/project.properties` exists and has `main=`, source and assets folders exist, at least one screen `.scm` exists, each `.scm` `$JSON` block parses, each `.bky` file is valid XML, and file count and size stay under limits (5000 files, 200 MB). Returns properties, screens, components, `unknown_components` (types not found in the runtime source, e.g. extension components), block count, assets, file count, and total bytes.
- [x] Tool schemas, `call_tool`, server instructions, and `VERSION = "0.3.0"` updated. `mcp/README.md` updated.
- [x] Tests: 10 tests pass, including real-source checks. Real source: `list_extensions` finds 17 `.aix` files (3 are test fixtures that fail checks on purpose, e.g. `Bad-Extension.aix`); `validate_project_dir` on extracted `HelloPurr.zip` returns ok, components `[Button, Form, Sound]`, no unknown components, 4 blocks, assets `[kitty.png, meow.mp3]`. Template check still passes (12/12). 
- [x] Not run: MCP client UI (Claude Desktop, VS Code, and others); only stdio JSON-RPC tests were run. Extension scanning covers `.aix` files only; there is no extension component source in this snapshot.

### 47. MCP server v0.4: resources (done and pushed)
- [x] New resource support, read-only: `initialize` now reports `resources: {subscribe: false, listChanged: false}`. Methods: `resources/list`, `resources/templates/list` (empty list), and `resources/read`.
- [x] Resource URIs: `appinventor://components/<Name>` (component docs JSON, same as `get_component_docs`), `appinventor://templates/<Name>` (template check JSON, same as `validate_template`), and `appinventor://docs/<path>` (one Markdown file inside `docs/markdown`, returned as `text/markdown`).
- [x] Safety: URI prefix and kind are checked with a regex; doc paths are URL-decoded and must resolve inside `docs/markdown` (so `..` and absolute paths are rejected); template and component names use the same name checks as the tools. A missing or invalid resource returns JSON-RPC error code `-32002`.
- [x] `VERSION = "0.4.0"`. `mcp/README.md` has a new Resources section.
- [x] Tests: 11 tests pass with real source. Real source resource list: 107 components, 12 templates, 61 docs. The stdio test checks `resources/list`, `resources/read` (good and missing), and that unknown methods still return `-32601`.
- [x] Not run: a real MCP client UI. Only the stdio JSON-RPC tests were run.

### 48. MCP server v0.5: template-based project creation with write mode (done and pushed)
- [x] New CLI flags `--allow-write` and `--output-dir PATH`. Both are needed. If one is missing, the server exits with code 2. Without these flags, the server stays read-only.
- [x] New write tool `create_project_from_template(template, project_name)`. It is listed in `tools/list` only in write mode. Calls in read-only mode fail with a clear error.
- [x] Flow: check `project_name` (starts with a letter, letters/digits/underscore, max 48 chars), check template name, run `validate_template` (must pass), find the single template `.zip`, resolve target as `<output-dir>/<project_name>` (must be directly inside the output folder and must not exist), extract with unsafe-path and entry-count checks (max 2000 entries, 200 MB total), set `name=` in `youngandroidproject/project.properties`, then run `validate_project_dir` on the new folder.
- [x] Failure cleanup: if the call fails after creating the folder, the new folder is removed. Existing folders are never removed or overwritten.
- [x] Audit log: every call appends one JSON line to `<output-dir>/.mcp-audit.log` with UTC time, tool, template, project, target, ok, error, and file count. No secrets are logged.
- [x] `VERSION = "0.5.0"`. `mcp/README.md` has a new Write mode section.
- [x] Tests: 14 tests pass with real source. New tests cover: read-only default (tool hidden, call fails, flag checks exit 2), good creation (files, `name=` update, validation result, audit line), no overwrite, bad names, bad/unsafe templates (`Bad`, `Evil` with `../evil.txt`, `../Good`, missing), no file escapes the output folder, failed calls logged with `ok=false`, and a full stdio session in write mode.
- [ ] Not done: build submission through the buildserver API. Not run: a real MCP client UI.

### 49. Remove unused vendored Bottle (done in local source tree; saved as a patch)
Patch: `patches/0011-remove-unused-bottle.patch` (applies cleanly on top of batch 10 with `git apply --check`).
- [x] Deleted `appinventor/misc/emulator-support/bottle.py` (vendored Bottle 0.12.13, 3760 lines). Patch 7 moved `aiStarter.py` to the Python standard library, so nothing imports Bottle now. A tree search for `bottle` in Python, docs, build files, and scripts found matches only inside `bottle.py` itself.
- [x] No build file lists `bottle.py`; `aiWinDaemonService.py` and `config.py` do not import it.
- [x] Checks run: `git apply --check` on patch 11 with the original file present (pass); started `aiStarter.py` with `bottle.py` gone and requested `/ping/` on a local port (HTTP 200, `{"status": "OK", "version": "26.255.0"}`); Python did not write a `__pycache__` folder into the source tree (`PYTHONDONTWRITEBYTECODE=1`).
- [ ] Not run: real browser flow with adb and an emulator. The emulator-support folder still has the old Windows service file `aiWinDaemonService.py` and a tiny `config.py`; they were not changed.

### 50. iOS chart data source crash fix and log secret removal (done in local source tree; saved as a patch)
Patch: `patches/0012-ios-chart-datasource-and-log-secrets.patch` (applies cleanly on top of batch 11 with `git apply --check`).
- [x] `components-ios/src/ChartDataBase.swift`: `copy(with:)` now returns `self` like `NonvisibleComponent`, `ViewComponent`, `Trendline`, and `MapFeatureBase`, instead of `-1`.
- [x] `ChangeDataSource` no longer calls `fatalError`. It unregisters the old observer if the old source is an `ObservableDataSource`, stores the source and key, reads the current value with `getDataValue`, registers as an observer when the source is observable, and refreshes the chart.
- [x] `RemoveDataSource` no longer calls `fatalError`. It unregisters the observer, clears the source, key, and last value, and refreshes the chart. Existing entries stay, as on Android.
- [x] `onDataSourceValueChange` now ignores other components, updates the last value with the existing private `updateCurrentDataSourceValue`, and refreshes the chart. Spreadsheet is the only `ObservableDataSource` in the iOS sources; DataFile and Web import are still not implemented.
- [x] `aicompanionapp/src/ViewController.swift`: removed the three `NSLog` lines that wrote the rendezvous seed, pairing code, and full request values (which include the key) to the device log. The connect request itself is unchanged.
- [x] Checks run: `git apply --check` on patch 12 (pass). Text review of the changed Swift code against the protocols `DataSource`, `ObservableDataSource`, and `DataSourceChangeListener`, and against `Spreadsheet` methods.
- [ ] Not checked: Swift compile or app run. There is no Swift toolchain on this Windows machine, so the iOS changes were not built or tested. Manual test on a Mac and iOS device is needed. `ImportFromWeb`, DataFile import, and chart data sources other than Spreadsheet are still missing on iOS.

### 51. Global security headers filter (done in local source tree; saved as a patch)
Patch: `patches/0013-security-headers-filter.patch` (applies cleanly on top of batch 12 with `git apply --check`).
- [x] New `appengine/src/com/google/appinventor/server/SecurityHeadersFilter.java`: a servlet filter that adds six headers to every HTTP response: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`, `Content-Security-Policy: frame-ancestors 'self'; object-src 'none'`, `Strict-Transport-Security: max-age=31536000`, and `Permissions-Policy: camera=(), microphone=(), geolocation=()`.
- [x] A header that a servlet or container already set is left alone, so one page can override a default. Non-HTTP responses pass through without changes.
- [x] `web.xml`: the filter is registered and mapped to `/*`. Its mapping is the first filter mapping, so headers apply before `odeAuthFilter` and to static files too.
- [x] The CSP is kept small on purpose. A full `script-src`/`style-src` policy can break the GWT editor and Blockly (inline scripts and eval), so it needs a separate test pass before it is added.
- [x] Checks run: `javac -Xlint:all` passes for the new filter (against `jetty-servlet-api-4.0.6.jar`). A Java test with proxy responses passed 12 checks: chain is called, all six headers have the expected values, an existing `X-Frame-Options: DENY` is kept while the other five headers are added, and a plain non-HTTP response passes through. The `web.xml` file parses with ElementTree, has two filters with unique names, and `securityHeadersFilter` mapped to `/*` is the first mapping.
- [ ] Not run: full `ant` build, deployment on App Engine, or a browser check of the editor with the headers active. A browser check is needed before release to confirm no page breaks.

### 52. Password login throttling (done in local source tree; saved as a patch)
Patch: `patches/0014-login-throttling.patch` (applies cleanly on top of batch 13 with `git apply --check`).
- [x] New `appengine/src/com/google/appinventor/server/util/LoginThrottle.java`: in-memory limiter. After 5 failures inside 15 minutes, the key is blocked until the window ends. A good login clears the key. The map holds at most 10000 keys and drops the least recently used key when full. Key text is trimmed, capped at 300 chars, and `null` maps to an empty key.
- [x] `LoginServlet` password login (`doPost`): the key is the lowercased email plus the client IP (`email|remoteAddr`). A blocked request gets HTTP header `Retry-After` (seconds, at least 1) and an error page without checking the password. A missing password hash and a wrong password both count as failures; a good password clears the record.
- [x] Checks run: `git apply --check` on patch 14 (pass). `javac -Xlint:all` on `LoginThrottle` passes. A Java test passed 25 checks: block at the 5th failure, `Retry-After` rounding (60 s, 1 s, 0 s), window expiry and count restart, success clears the record, key trimming, null and long keys, LRU eviction at the key limit, and bad constructor arguments.
- [ ] Not checked: `LoginServlet` was not compiled (needs the full server classpath) and no live login test was run. The limiter is per server instance in memory; a multi-instance App Engine deployment needs a shared store (for example memcache) for a global limit. Password reset, email verification, CAPTCHA, and 2FA are still open.

### 53. Build server command arguments are no longer changed in place (done in local source tree; saved as a patch)
Patch: `patches/0015-windows-command-args-copy.patch` (applies cleanly on top of batch 14 with `git apply --check`).
- [x] New `buildserver/src/com/google/appinventor/buildserver/util/CommandLineUtil.java`: `forPlatform(String[] command, boolean windows)` always returns a new array. On non-Windows it copies the values; on Windows it copies and changes each `"` to `\"`, which keeps the old escape behavior. A null command gives an empty array and null elements stay null.
- [x] `Execution.execute(File, String[], PrintStream, PrintStream, int)`: calls `CommandLineUtil.forPlatform(...)` and passes the new array to `Runtime.exec`. The caller's `command` array is no longer changed, so later logging or reuse in the caller sees the original values.
- [x] Checks run: `git apply --check` on patch 15 (pass). `javac -Xlint:all` passes for `CommandLineUtil.java`. A Java test passed 14 checks: equal values on non-Windows with a new array, quote escaping on Windows for args with spaces, single quotes, empty string, plain text, and null, and the input array is unchanged in both modes.
- [ ] Not checked: `Execution.java` was not compiled (the buildserver needs its full classpath) and no Windows APK build was run. Process argument quoting on Windows is still the same legacy behavior; this patch only stops the in-place change.

### 54. CI workflow upgrade (done in local source tree; saved as a patch)
Patch: `patches/0016-ci-workflow-upgrade.patch` (applies cleanly on top of batch 15 with `git apply --check`).
- [x] `.github/workflows/ant.yml`: runs on `push`, `pull_request`, and `workflow_dispatch` (before: push only).
- [x] Added `permissions: contents: read`, a `concurrency` group per workflow and ref with `cancel-in-progress: true`, and `timeout-minutes: 90` on the build job.
- [x] New step "Validate built-in templates" runs `python3 mcp/appinventor_mcp.py --root appinventor --check-templates`. It is skipped when `mcp/appinventor_mcp.py` is not in the tree (`hashFiles` check), so an upstream checkout still works.
- [x] Report upload now runs with `if: always()` so failing test runs still upload `appinventor/reports`. Both artifact steps use `if-no-files-found: ignore`, so a failed build does not add a second error for a missing file.
- [x] No cache step was added: this Ant build uses jars checked in under `appinventor/lib/` and has no, for example, Gradle or npm download step to cache.
- [x] Checks run: `git apply --check` on patch 16 (pass). The new YAML parses with PyYAML; a script checked the three triggers, permissions, concurrency, timeout, the 11 step names, and the `always()` condition on the report upload.
- [ ] Not run: the GitHub Actions job itself (the full `ant` build is not possible on this machine). Checkstyle, dependency and secret scanning, iOS build, and docs build are still open.

### 55. WebViewer secure WebView settings (done in local source tree; saved as a patch)
Patch: `patches/0017-webviewer-secure-settings.patch` (applies cleanly on top of batch 16 with `git apply --check`).
- [x] `components/runtime/WebViewer.java`: after `setAllowFileAccess(true)`, the code now turns off cross-origin file access on API 16+ (`setAllowFileAccessFromFileURLs(false)` and `setAllowUniversalAccessFromFileURLs(false)`). These calls only run inside a `Build.VERSION.SDK_INT >= JELLY_BEAN` check because the app minimum SDK is 14.
- [x] On API 21+, `setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW)` is set. This is already the default for modern target SDKs; the explicit call keeps that default if a project lowers its target.
- [x] `setAllowFileAccess(true)` is kept on purpose. Apps and the Companion use local file and asset URLs in the WebViewer (for example `/sdcard/AppInventor/assets/` and `file:///android_asset/`), so turning file access off by default would break existing apps. Local assets also still work without file access. A follow-up could add an opt-in property for apps that do not need local files.
- [x] Checks run: `git apply --check` on patch 17 (pass). `javac` compiles `WebViewer.java` with zero errors against `lib/android/android-35/android.jar` and the jars in `lib/`, with the runtime sources on the source path and a small stub for the build-generated `GitBuildId` class.
- [ ] Not run: App Inventor full build or a device/emulator test with a WebViewer app. Cleartext HTTP in the generated manifest stays allowed for now.

### 56. Build server password check and empty-password warning (done in local source tree; saved as a patch)
Patch: `patches/0018-buildserver-secret-compare.patch` (applies cleanly on top of batch 17 with `git apply --check`).
- [x] New `buildserver/util/SecretUtil.java`: `constantTimeEquals(expected, actual)` compares UTF-8 bytes with `MessageDigest.isEqual`, which does not stop at the first different byte. A null value never matches; two empty strings match.
- [x] `BuildServer.isBuildRequestAllowed`: the `Password ` header value is now compared with `SecretUtil.constantTimeEquals` instead of `String.equals`.
- [x] `BuildServer.main`: logs a warning at startup when `--buildserverPassword` is null or empty, because in that case every build request is allowed. The behavior is kept for local setups that do not set a password.
- [x] Checks run: `git apply --check` on patch 18 (pass). `javac -Xlint:all` on `SecretUtil` passes. A Java test passed 13 checks: equal strings, last-byte and case differences, longer/shorter values, empty strings, null values, and non-ASCII UTF-8 text.
- [ ] Not checked: `BuildServer.java` was not compiled (needs the full buildserver classpath). The default open server without a password is still open on purpose; `--requiredHosts` also still defaults to null for callback URLs.

### 57. Remove expired AddTrust TLS certificates from the Android client trust store (done in local source tree; saved as a patch)
Patch: `patches/0019-remove-expired-tls-roots.patch` (applies cleanly on top of batch 18 with `git apply --check`).
- [x] `HttpUtil.java` and `AppinvSslSocketFactory.java` both bundled two certificates that expired on 2020-05-30: the AddTrust External CA Root (`COMODO_ROOT`) and its cross-signed USERTrust RSA intermediate (`COMODO_USRTRUST`). Both are removed, including the parsing code and the KeyStore entries `comodo` and `inter`.
- [x] Kept: `ISRG_ROOT_X1` (valid to 2035-06-04) in both files, `MIT_CA` (valid to 2027-12-20) in `HttpUtil`, and all device system certificates, which are still loaded first into the KeyStore.
- [x] `CloudDB.java` has no certificate constants of its own; it did not need a change.
- [x] Checks run: `git apply --check` on patch 19 (pass). `javac` compiles both changed files with zero errors against `android-35/android.jar`, the jars in `lib/`, the runtime source path, and the build-generated `GitBuildId` stub. Date check on the PEM data in the source: the two removed certs end at `200530104838Z` (2020), ISRG X1 ends at `350604110438Z` (2035), MIT CA ends at `271220223929Z` (2027).
- [ ] Not run: device or emulator TLS test against Let's Encrypt and App Inventor services. The MIT CA expires on 2027-12-20 and needs a replacement before then. `CloudDB` still trusts the same system store; no live check was made.

### 58. Modernize the MediaStore HTTP client and default to HTTPS (done in local source tree; saved as a patch)
Patch: `patches/0020-mediastore-https-urlconnection.patch` (applies cleanly on top of batch 19 with `git apply --check`).
- [x] Default `ServiceURL` and the designer default now use `https://ai-mediaservice.appspot.com` (was `http://`).
- [x] Removed the `@UsesLibraries("httpmime.jar")` annotation and the `httpmime.jar` copy step in `components/build.xml` (no other component used it).
- [x] Removed the Apache `DefaultHttpClient`, `HttpPost`, and `MultipartEntityBuilder` imports. `PostMedia` now writes a `multipart/form-data` body directly to an `HttpURLConnection`, using a boundary, a guessed content type, and 8 KB streaming. `getUploadUrl` now checks the URL scheme (`http`/`https`), sets 30 s connect and 60 s read timeouts, and fails on non-2xx replies or an empty upload URL.
- [x] `PostMedia` now calls `WebServiceError` for HTTP 4xx/5xx replies, a missing file, or a bad upload URL. It calls `MediaStored` only for 2xx replies. This is a behavior change from the old code, which sent any error body to `MediaStored`.
- [x] Checks run: `git apply --check` on patch 20 (pass). `javac` compiles `MediaStore.java` with zero errors against `android-35/android.jar`, the jars in `lib/`, and the runtime sources. `components/build.xml` parses as XML.
- [ ] Not run: the remote MediaStore service (`ai-mediaservice.appspot.com`) is still expected to return 503. I did not run an on-device upload test against a live or local test service.

### 59. Remove the dead Windows service file and align the Java version text (done in local source tree; saved as a patch)
Patch: `patches/0021-remove-dead-service-and-java-doc.patch` (applies cleanly on top of batch 20 with `git apply --check`).
- [x] Deleted `appinventor/misc/emulator-support/aiWinDaemonService.py` (58 lines). It imports `win32service` and the removed Python 2 module `string`, and it starts `aiWinDaemon.exe`, which is not in the source tree. No build file or script in the source tree refers to it. `aiStarter.py` and `config.py` stay.
- [x] Changed the source `README.md` line from "tested and known to work with Java 11 and 17" to "tested and known to work with Java 17". This agrees with `AGENTS.md` and `.github/workflows/ant.yml`, which both use Java 17.
- [x] Checks run: `git apply --check` on patch 21 (pass). Read back the `README.md` line (correct).
- [ ] Not run: a full `ant` build. It is still not possible on this machine (no `ant`, local Java is 21).

### 60. MCP build submission tool (done in the fork repo)
- [x] Added MCP tool `build_from_zip` (version 0.6.0). It appears only when write mode is on (`--allow-write --output-dir`) AND a build server URL is set (`--buildserver-url` or `APP_INVENTOR_BUILDSERVER_URL`). Input: `path` to a project zip (App Inventor source zip format), optional `name` (default `mcpBuild`).
- [x] Calls `POST <base>/buildserver/build-all-from-zip?uname=<name>&ext=apk` with body `application/zip`. Sends `Authorization: Password <value>` only when a password is set (`--buildserver-password` or `APP_INVENTOR_BUILDSERVER_PASSWORD`). The build server must run with `--debug`, because that endpoint is debug-only.
- [x] URL rules: `https` required; plain `http` allowed only for `localhost`, `127.0.0.1`, and `::1`. Credentials in the URL, query strings, and fragments are rejected.
- [x] Safety: zip file must exist, be a zip, and be at most 100 MB. Result must be at most 200 MB and start with the zip signature. Saved directly in the output folder as `<name>-build.zip`, `<name>-build-1.zip`, ... with exclusive create (never overwrites). Each call logs a JSON line to `.mcp-audit.log` with tool, name, server, source, target, bytes, sha256, ok, error. The password is never logged or returned.
- [x] README updated (`mcp/README.md`).
- [x] Checks run: `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` set: 16 tests pass. New tests use a local mock HTTP server on `127.0.0.1` to check the request path, query, header, body, saved zip, hash, audit log, 403 error handling, URL checks, and input checks. `--version` prints `0.6.0`.
- [ ] Not run: a real build server build. No build server is running on this machine, and the source tree cannot be built here. Real `/buildserver/build-all-from-zip` behavior with a source zip or `.aia` file is not tested.

### 61. Restore missing Cookie import in OdeAuthFilter (done in local source tree; saved as a patch)
Patch: `patches/0022-restore-odeauth-cookie-import.patch` (applies cleanly with `git apply --check`).
- [x] Patch 2 removed `import javax.servlet.http.Cookie;` from `OdeAuthFilter.java` together with the cookie write code. But `getUserInfo` still reads `request.getCookies()` as `Cookie[]`, so the file did not compile. Added the import back.
- [x] Checked the other three files changed in patch 2 (`LoginServlet.java`, `AdminInfoServiceImpl.java`, `LogoutServlet.java`): they no longer use `Cookie` and do not need the import.
- [x] Checks run: `git apply --check` on patch 22 (pass). `javac` compiles `LoginServlet.java` and its dependency source files (`OdeAuthFilter.java` and others) with zero errors, using `jetty-servlet-api-4.0.6.jar`, `protobuf-java-4.28.1.jar`, the jars in `lib/` and `appengine/war/WEB-INF/lib/`, the appengine source path, and the `GitBuildId` stub. Before this fix, the same compile failed on `OdeAuthFilter.java` lines 371 and 373.
- [ ] Not run: full `ant` build and server tests.

### 62. Throttle password reset email requests (done in local source tree; saved as a patch)
Patch: `patches/0023-throttle-password-reset-requests.patch` (applies cleanly with `git apply --check`).
- [x] `LoginServlet.doPost` `sendlink` now rejects an empty or blank email.
- [x] Added two in-memory `LoginThrottle` limits: 5 reset requests per email address in 15 minutes, and 20 per client IP address in 15 minutes. Blocked requests get a `Retry-After` header and the message "Too many password reset requests. Try again later." No email is sent.
- [x] This reduces password reset email spam to one address and mass reset requests from one IP. It does not add CAPTCHA or email verification, and the limits reset when the server restarts and are per server instance.
- [x] Checks run: `git apply --check` on patch 23 (pass). `javac` compiles `LoginServlet.java` with zero errors with the same classpath as section 61. `LoginThrottle` has an earlier 25-check standalone test (section 52).
- [ ] Not run: server-side request test without a full build or servlet container. The throttle helper (email + IP keys) is not covered by a separate unit test.

### 63. Expire password reset links and clear them after use (done in local source tree; saved as a patch)
Patch: `patches/0024-expire-and-clear-password-reset-tokens.patch` (applies cleanly with `git apply --check`).
- [x] `LoginServlet` `setpw` GET now rejects a reset link when `data.timestamp` is null or older than 24 hours (`PW_RESET_LINK_MAX_AGE_MILLIS`). Before this, an old row in `pwData` could still log the user in once before `cleanuppwdata()` deleted it.
- [x] Added `clearPWDataForEmail(String email)` to `StorageIo` and `PostgreSQLStorageIo` (`DELETE FROM pwData WHERE lower(email) = lower(?)`). `LoginServlet` `setpw` POST calls it after `setUserPassword`, so all reset links for that email stop working after a new password is set.
- [x] Checks run: `git apply --check` on patch 24 (pass). `javac` compiles `LoginServlet.java` and `PostgreSQLStorageIo.java` with zero errors with the appengine classpath from section 61. This also checked the interface change in `StorageIo.java`. `Web.java`, `HttpUtil.java`, `AppinvSslSocketFactory.java`, `MediaStore.java`, `WebViewer.java`, `StartSystem.java`, and all appengine Java files changed by patches 1-23 compile with zero errors in the local `javac` checks.
- [ ] Not run: a PostgreSQL database test for `clearPWDataForEmail`. The SQL is not executed here. Buildserver files from patches 4, 10, 15, 18 are still not compiled because a standalone buildserver classpath was not assembled (Jersey/Grizzly and jar version conflicts). Full `ant` build and server tests not run.

### 64. Upgrade commons-fileupload, commons-io, commons-codec, and Gson (done in local source tree; saved as a patch)
Patch: `patches/0025-upgrade-jars.patch` (binary patch; applies cleanly with `git apply --check`).
- [x] Replaced jars with Maven Central releases. SHA-1 checksums matched the `.sha1` files on Maven Central:
  - `commons-fileupload` 1.2.2 -> 1.6.0 (sha1 `2392704cccb4632b3ccd9b8cfbe2943cca6fc455`).
  - `commons-io` 2.0.1 -> 2.22.0 (sha1 `5b1e18bc0ad651ed878029d83f88d9c8189fd51e`).
  - `commons-codec` 1.7 -> 1.23.0 (sha1 `11adf2daaeb941e80599a3e8010d63aed995f509`).
  - `gson` 2.1 -> 2.10.1 (sha1 `b3add478d4382b78ea20b1671390a858002feb6c`). Chose 2.10.1, not 2.15.0, to keep the Java 7 bytecode baseline for apps that package Gson.
- [x] Removed the old jar files. Updated `LICENSE.txt`, `NOTICE.txt`, and `README` in the three commons lib folders from the new jars; updated the Gson `README`.
- [x] Updated jar paths in `appengine/build.xml`, `blocklyeditor/build.xml`, `buildserver/build.xml`, and `components/build.xml`, and the `@UsesLibraries` name in `FusiontablesControl.java` (`gson-2.10.1.jar`).
- [x] Checks run: `git apply --check` on patch 25 (pass). `javac` compiles `UploadServlet.java`, `CredentialsEncryptor.java`, `LoginServlet.java`, `CommonProjectService.java`, `YoungAndroidProjectService.java`, `FileImporterImpl.java`, and `FusiontablesControl.java` with zero errors against the new jars. All 4 changed `build.xml` files parse as XML. No old jar name is referenced in XML or Java files.
- [ ] Not run: full `ant` build and server tests. `commons-io`/`fileupload` streaming and Gson at runtime are not tested. `buildserver/build.xml` changed paths are not exercised by a build. Keyczar with Gson 2.10.1 is not tested at runtime.

### 65. Replace log4j 1.2.16 with reload4j (done in local source tree; saved as a patch)
Patch: `patches/0026-replace-log4j-with-reload4j.patch` (binary patch; applies cleanly with `git apply --check`).
- [x] Replaced `lib/log4j/log4j-1.2.16.jar` with `reload4j-1.2.27.jar` from Maven Central (sha1 `1d054224924da9a0fcca4f4f7db501012c44a927`, matches the published `.sha1`). Reload4j 1.2.27 uses the same `org.apache.log4j` package and is a maintained fork of log4j 1.2 with security fixes.
- [x] Updated `appengine/build.xml` so `WarLibs` copies the new jar. No other build file or Java source referred to `log4j-1.2.16.jar`.
- [x] Updated `lib/log4j/LICENSE`, added `lib/log4j/NOTICE`, and updated the `README`.
- [x] Kept Gson 2.10.1 from patch 25 for keyczar.
- [x] Checks run: `git apply --check` on patch 26 (pass). `javac` compiles `CrashReport.java`, `RestServlet.java`, `GalleryToken.java`, and `LoginServlet.java` with zero errors with reload4j on the classpath. A small Java program using `org.apache.log4j.Logger` compiled and ran against `reload4j-1.2.27.jar` (`LOGGER_OK org.apache.log4j.Logger`). `appengine/build.xml` parses as XML. No `log4j-1.2.16` reference remains in XML or Java files.
- [ ] Not run: full `ant` build, server startup, and keyczar crypto operations with reload4j. Keyczar 0.66 remains old and should still be replaced later.

### 66. Block cross-site logout requests (done in local source tree; saved as a patch)
Patch: `patches/0027-block-cross-site-logout.patch` (applies cleanly with `git apply --check`).
- [x] `LogoutServlet.doGet` now checks the `Sec-Fetch-Site` request header. A request with `Sec-Fetch-Site: cross-site` gets HTTP 403 and the text "Cross-site logout is not allowed." No cookie is cleared. Same-site, same-origin, `none` (address bar), and missing header requests still log out as before.
- [x] This stops a page on another site from logging out a user with a link or top-level navigation in browsers that send Fetch Metadata headers. Browsers that do not send the header behave as before.
- [x] Checks run: `git apply --check` on patch 27 (pass). `javac` compiles `LogoutServlet.java` with zero errors with the appengine classpath. A standalone Java test with proxy servlet objects checked 3 cases: `cross-site` gave 403 with no `Set-Cookie`; `same-site` and no header gave `AppInventor=; Path=/; Max-Age=0` and redirect to `/`.
- [ ] Not run: a real browser test and the full server. This does not add a CSRF token. Logout is still a GET request, as the GWT editor link expects.

### 67. Block cross-site POST requests to the login servlet (done in local source tree; saved as a patch)
Patch: `patches/0028-block-cross-site-login-posts.patch` (applies cleanly with `git apply --check`).
- [x] `LoginServlet.doPost` now rejects requests with `Sec-Fetch-Site: cross-site` with HTTP 403 and the text "Cross-site request is not allowed." This covers the password-set form, anonymous login, revisit codes, password reset email requests, and Google token login posts.
- [x] Same-origin form posts and XHR calls from the editor, and browsers without the Fetch Metadata header, behave as before. `doGet` is not changed, because reset and login links open from email as top-level cross-site navigations.
- [x] Checks run: `git apply --check` on patch 28 (pass). `javac` compiles `LoginServlet.java` with zero errors. A standalone Java test with proxy servlet objects and an allocated `LoginServlet` instance (no database) checked a cross-site POST: HTTP 403, `text/plain; charset=utf-8`, body "Cross-site request is not allowed."
- [ ] Not run: a real browser test, same-origin form flow with a running server, and full `ant` build. This is header-based protection, not a per-form CSRF token. Browsers that do not send `Sec-Fetch-Site` are not protected.

### 68. Regenerate protobuf token classes for protobuf 4.28.1 (done in local source tree; saved as a patch)
Patch: `patches/0029-regenerate-protobuf-tokens-for-4.x.patch` (applies cleanly with `git apply --check`).
- [x] `ChatBotToken.java`, `ImageBotToken.java`, and `TranslatorToken.java` were generated with protobuf 3.0.0. Protobuf Java 4.28.1 does not keep the `makeExtensionsImmutable` method that the old generated code calls, so the old token classes fail at run time on the new runtime.
- [x] Regenerated the three classes with `protoc` 28.1 (SHA-1 `3b58ba0a1143efda8175c879e1e5a4a04f0b439b`, verified against Maven Central). `ChatBotToken` and `ImageBotToken` use the component `.proto` files. `TranslatorToken` uses the server `tr.proto` with the component `java_package` option, because the component `tr.proto` message names differ in case from the Java code.
- [x] Removed `appinventor/lib/protobuf/protobuf-java-3.0.0.jar`. Updated `@UsesLibraries` in `ChatBot.java`, `ImageBot.java`, and `Translator.java`, and the copy line in `components/build.xml`, to use `protobuf-java-4.28.1.jar`.
- [x] Checks run: `git apply --check` on patch 29 (pass). `javac` compiles `ChatBot.java`, `ImageBot.java`, and `Translator.java` with zero errors with only `protobuf-java-4.28.1.jar` (bundletool's bundled protobuf classes excluded from the test classpath). A Java smoke test parsed and re-serialized empty tokens, then parsed the output, for all three classes with only `protobuf-java-4.28.1.jar`; it printed `CHATBOT=0`, `IMAGEBOT=0`, `TRANSLATOR=0` and exited 0. `components/build.xml` parses as valid XML. Search finds no remaining reference to `protobuf-java-3.0.0`.
- [ ] Not run: full `ant` build, full component tests, and a live ChatBot/ImageBot/Translator request through the proxy server.

### 69. Upgrade Bouncy Castle to 1.87 (done in local source tree; saved as a patch)
Patch: `patches/0030-upgrade-bouncycastle-1.87.patch` (applies cleanly with `git apply --check`).
- [x] Removed the four old Bouncy Castle jars: `bcprov-jdk15on-149.jar`, `bcpkix-jdk15on-149.jar`, `bcprov-jdk15to18-166.jar`, and `bcpkix-jdk15to18-166.jar`. Two versions were mixed in one folder. The server copied the 1.66 jars to the WAR, while the build server and component tests used 1.49.
- [x] Added `bcprov-jdk18on-1.87.jar` (7,337,657 bytes, SHA-1 `3cf2bbc1280a743fd3d4d7d556883c13e5d28be5`), `bcutil-jdk18on-1.87.jar` (804,361 bytes, SHA-1 `90400832bd1c3395f354775c0a3f18bd552fccff`), and `bcpkix-jdk18on-1.87.jar` (1,381,169 bytes, SHA-1 `ce798f0dafb058963024bbe1096f77192cf3edd7`). All three SHA-1 values match Maven Central. `bcpkix` 1.87 needs `bcutil`, and `bcutil` needs `bcprov`. These jars need Java 8 or newer. The appengine compile target is already Java 8.
- [x] Updated `appengine/build.xml` to copy `*-1.87.jar` into the WAR, `buildserver/build.xml` to copy all three jars into the run lib dir and use the new `bcprov` name in the test classpath, and `components/build.xml` to use the new `bcprov` name in the Android runtime test classpath. The source code did not change because the Bouncy Castle API calls used by the server and build server still exist in 1.87 (`PEMWriter`, `PEMParser`, `CMSSignedData`, certificate builders).
- [x] Checks run: `git apply --check` on patch 30 (pass). `javac` compiles `CertificateRequestGenerator.java`, `CredentialsEncryptor.java`, and `ProvisioningProfileUtil.java` with zero errors with only the new Bouncy Castle jars. `javac` compiles `buildserver/.../util/EncryptionUtils.java` with zero errors with the new jars and `commons-io-2.22.0.jar`. A Java smoke test with only the three new jars registered the BC provider, generated an RSA key pair, built and verified an X.509 certificate, and wrote it as PEM; it printed `BC_OK=CN=App Inventor NEXT Test PEM=true` and exited 0. All three changed `build.xml` files parse as valid XML. Search finds no reference to the old jar names.
- [ ] Not run: full `ant` build, full server/buildserver tests, and a real iOS build. `ExtractProvisioningPlist.java` was not compiled standalone because the buildserver classpath needs its own Guava 14 and common source files. It calls `CMSSignedData`, which the appengine compile and smoke test cover.

### 70. Upgrade twitter4j to 4.0.6 (done in local source tree; saved as a patch)
Patch: `patches/0031-upgrade-twitter4j-4.0.6.patch` (applies cleanly with `git apply --check`).
- [x] Replaced `twitter4j-core-3.0.5.jar` and `twitter4j-media-support-3.0.5.jar` with `twitter4j-core-4.0.6.jar` (305,357 bytes, SHA-1 `f3722af4568b96ee66739267e13211b8b66ac7d4`) and `twitter4j-media-support-4.0.6.jar` (19,705 bytes, SHA-1 `11b212d7ec6684d1f589d17984614a6040c564e6`). Both SHA-1 values match Maven Central. The jars are compiled for Java 6 (class file major version 50), so old Android versions still work.
- [x] Kept the media-support jar because `twitter4j-core` 4.0.6 does not contain the image upload classes (`twitter4j.media.ImageUploadFactory`, `twitter4j.media.MediaProvider`).
- [x] Updated the two copy lines in `components/build.xml`. `Twitter.java` uses `@UsesLibraries(libraries = "twitter4j.jar,twitter4jmedia.jar")` with the same file names, so it does not change.
- [x] Checks run: `git apply --check` on patch 31 (pass). `javac` compiles `Twitter.java` with zero errors using the new jars. A Java smoke test with only the two new jars created a `TwitterFactory` instance, set OAuth consumer and token values, created a `StatusUpdate` with an image file, and loaded `ImageUploadFactory` and `MediaProvider`; it printed `TWITTER4J_OK status=hello upload=ImageUploadFactory provider=MediaProvider` and exited 0. `components/build.xml` parses as valid XML.
- [ ] Not run: full `ant` build and a live Twitter request. The old Twitter API endpoints may still reject requests, and the component remains deprecated.

### 71. Remove unused Jetty 6 and google-oauth-client-jetty jars from Spreadsheet (done in local source tree; saved as a patch)
Patch: `patches/0032-remove-unused-jetty6-from-spreadsheet.patch` (applies cleanly with `git apply --check`).
- [x] `Spreadsheet.java` listed `google-oauth-client-jetty.jar`, `jetty.jar`, and `jetty-util.jar` in `@UsesLibraries`, but the class does not use any Jetty or `LocalServerReceiver` classes. It uses `GoogleCredential` for service account access, which only needs `google-oauth-client`. No other component, server, or buildserver source refers to these three jars.
- [x] Removed the three entries from `@UsesLibraries` in `Spreadsheet.java` and the three matching copy lines in `components/build.xml`. Deleted `appinventor/lib/googlesheets/jetty-6.1.26.jar`, `appinventor/lib/googlesheets/jetty-util-6.1.26.jar`, and `appinventor/lib/oauth/google-oauth-client-jetty-1.30.4.jar`.
- [x] Checks run: `git apply --check` on patch 32 (pass). `javac` compiles `Spreadsheet.java` with zero errors with the three jars gone from the classpath. `components/build.xml` parses as valid XML. Search finds no reference to the removed jar names in Java or build files, and no Jetty jar remains in `lib/googlesheets` or `lib/oauth`.
- [ ] Not run: full `ant` build and a live Google Sheets request with a real service account. The self-hosted server Jetty in `image/opt/appinventor/jetty-home` is separate and not changed.

### 72. Update npm test tools (done in local source tree; saved as a patch)
Patch: `patches/0033-update-npm-test-tools.patch` (applies cleanly with `git apply --check`).
- [x] Updated `mocha` from `^7.1.1` to `^11.8.2`. Mocha 11.8.2 needs Node 18.18 or newer. Mocha 12 needs Node 20.19 or newer, so 11.8.2 keeps support for Node 18. Mocha 11.8.2 is the latest 11.x release.
- [x] Updated `chai` from `^4.2.0` to `^4.5.0`, the latest 4.x release. Chai 5 and 6 are ESM only. `karma-chai` 0.1.0 is the latest release and expects a CommonJS module and the browser global `chai`, so chai 4.5.0 is the safe choice.
- [x] Kept `karma` at `^6.4.4` (latest release, now deprecated), `karma-chai` at `^0.1.0`, `karma-firefox-launcher` at `^2.1.3`, and `karma-mocha` at `^2.0.1`. Updated `appinventor/package-lock.json` (lockfile version 3).
- [x] Checks run: `git apply --check` on patch 33 (pass). In a temporary folder, `npm install --package-lock-only` resolved `chai` 4.5.0 and `mocha` 11.8.2. Then `npm ci --ignore-scripts` installed 234 packages, `npx mocha --version` printed `11.8.2`, `npx karma --version` printed `6.4.4`, and `node -e` loaded `chai` and `mocha` and printed `4.5.0 11.8.2`. `package.json` and `package-lock.json` are valid JSON.
- [ ] Not run: the Karma test suite. It needs Firefox and built Blockly files (`build/blocklyeditor/...`), which are not present in the source snapshot.

### 73. Remove unused old OAuth and Jackson jars (done in local source tree; saved as a patch)
Patch: `patches/0034-remove-unused-oauth-jars.patch` (applies cleanly with `git apply --check`).
- [x] Removed the unused `google-oauth-client-java6.jar` copy line from `components/build.xml` and deleted `appinventor/lib/oauth/google-oauth-client-java6-1.30.4.jar`. No component lists it in `@UsesLibraries` and no code imports it.
- [x] Deleted three more jars in `appinventor/lib/oauth` that no build file or source file refers to: `google-http-client-1.10.3-beta.jar`, `google-http-client-1.16.0-rc.jar`, and `jackson-core-2.10.0.jar`. The active Google libraries use newer jars in the same folder (`google-http-client-1.35.0.jar`, `google-api-client-1.30.2.jar`, `jackson-core-2.1.3.jar` in `lib/gcs`).
- [x] Checks run: `git apply --check` on patch 34 (pass). `javac` compiles `Spreadsheet.java` with zero errors with the four jars gone. `components/build.xml` parses as valid XML. Search finds no reference to the removed jar names in Java or build files.
- [ ] Not run: full `ant` build and a live Google Sheets request. Other unused-looking jars in `lib/` remain for a later check.

### 74. Remove duplicate Commons Pool jars (done in local source tree; saved as a patch)
Patch: `patches/0035-remove-unused-commons-pool.patch` (applies cleanly with `git apply --check`).
- [x] `components/build.xml` copied `commons-pool2-2.0.jar` to `public.deps.dir` as `commons-pool.jar`, but no component lists `commons-pool.jar` in `@UsesLibraries` and no code refers to it. `CloudDB` lists `jedis.jar`, and `jedis-3.0.0-SNAPSHOT-jar-with-dependencies.jar` already contains the `org/apache/commons/pool2` classes (71 class files).
- [x] Removed the copy line from `components/build.xml` and deleted `appinventor/lib/commons-pool/` (`commons-pool2-2.0.jar`, `commons-pool2-2.0-sources.jar`, and `commons-pool2-2.0-javadoc.jar`). The source and documentation jars were not used by any build file.
- [x] Checks run: `git apply --check` on patch 35 (pass). `components/build.xml` parses as valid XML. Search finds no reference to `commons-pool` in Java or build files. A jar listing shows the pool classes inside the Jedis jar.
- [ ] Not run: full `ant` build. A standalone `javac` compile of `CloudDB.java` hit an unrelated pre-existing compile error (uncaught `JSONException` at line 1466); see section 75.

### 75. Fix uncaught JSONException in CloudDB.getDataValue (done in local source tree; saved as a patch)
Patch: `patches/0036-fix-clouddb-jsonexception.patch` (applies cleanly with `git apply --check`).
- [x] `CloudDB.java` line 1466 called `JsonUtil.getObjectFromJson(valueString)` inside the `Callable.call()` method without a `try`/`catch` block. `getObjectFromJson(String)` declares `throws JSONException`, and `org.json.JSONException` is a checked exception. `javac` rejected the file with `unreported exception JSONException; must be caught or declared to be thrown`.
- [x] Wrapped the call in a `try`/`catch (JSONException e)` block that logs the error and returns `YailList.makeEmptyList()`. This matches the method Javadoc: "If the value is not a List object, or it does not exist, an empty List is returned." The same pattern is used in `FirstRemoved` in the same file.
- [x] Checks run: `git apply --check` on patch 36 (pass). `javac` compiles `CloudDB.java` with zero errors with the Android runtime classpath. `JSONException` was already imported at line 73; no import change was needed.
- [ ] Not run: full Android runtime tests and a live CloudDB request with malformed JSON data. A focused unit test for `getDataValue` needs a Redis-backed CloudDB, which is not available here.

### 76. Remove unused old jars and files from lib (done in local source tree; saved as a patch)
Patch: `patches/0037-remove-unused-old-jars.patch` (applies cleanly with `git apply --check`).
- [x] Deleted `lib/guava/guava-gwt-14.0.1.jar` and `lib/guava/guava-trimmed.jar`. The GWT build uses `guava-gwt-20.0.jar`; nothing refers to the 14.0.1 GWT jar or the trimmed jar.
- [x] Deleted `lib/apache-http/httpcore-4.3.2.jar` and `lib/apache-http/httpmime-4.3.4.jar` and removed the folder. Patch 20 removed the HTTP client code that used this library; no build file or source file refers to these jars now.
- [x] Deleted `lib/tablelayout/TableLayout-jdk1.5-2007-04-21.jar` and its `LICENSE` and removed the folder. The runtime uses the Android `TableLayout` class; the editor has its own `MockTableLayout`.
- [x] Deleted `lib/QRGenerator/javase.jar` and `lib/android/tools/ddmlib_2.2.jar`. The QR component uses `lib/QRGenerator/core.jar`; `ddmlib_2.2.jar` is an old duplicate with no references. `ddmlib.jar` is kept for now.
- [x] Checks run: `git apply --check` on patch 37 (pass). After the deletion, `javac` compiles all Android runtime component sources (without `components/scripts`) with zero errors and all component script sources with zero errors. No build file or Java file refers to the deleted files.
- [x] Wider compile check after patch 36: all 512 files under `appinventor/components/src` compile with zero errors (runtime with `android.jar` first, scripts with `json.jar` first as in `components/build.xml`). All 93 Java files under `appinventor/appengine/src/com/google/appinventor/server` compile with zero errors with the appengine classpath. The earlier errors in `CloudDB.java` and `ComponentDescriptorGenerator.java` are gone. The `ComponentDescriptorGenerator` errors were only from using the wrong JSON jar (`android.jar` has a checked `JSONException`; the build uses `lib/json/json.jar`).
- [ ] Not run: full `ant` build, Robolectric/JUnit tests, GWT client compile, and a live server. Some directories (`lib/robolectric`, `lib/mocklibs`, `lib/android/support`) are used through wildcard filesets and were not changed.

### 77. Upgrade buildserver Guava to 27 (done in local source tree; saved as a patch)
Patch: `patches/0038-upgrade-buildserver-guava-27.patch` (applies cleanly with `git apply --check`).
- [x] Changed `buildserver/build.xml` to copy and use `guava-27.1-android.jar` instead of `guava-14.0.1.jar`. Deleted `appinventor/lib/guava/guava-14.0.1.jar`. The buildserver now uses the same Guava jar as `common` and `components`.
- [x] Replaced three removed Guava 14 APIs with Guava 27 or JDK equivalents:
  - `ProjectUtils.extractProjectFiles`: removed `com.google.common.io.InputSupplier` and the anonymous class. It now uses a try-with-resources `InputStream` and `java.nio.file.Files.copy(..., StandardCopyOption.REPLACE_EXISTING)`. The extracted stream is now closed, which the old code did not do.
  - `Resources.loadResource`: replaced `Files.copy(Resources.newInputStreamSupplier(url), file)` with `com.google.common.io.Resources.asByteSource(url).copyTo(Files.asByteSink(file))`.
  - `SetupLibs.ensureLib`: replaced `Files.copy(Resources.newInputStreamSupplier(url), outFile)` with `Resources.asByteSource(url).copyTo(Files.asByteSink(outFile))`.
- [x] Checks run: `git apply --check` on patch 38 (pass). `javac` compiles every Java file under `appinventor/buildserver/src` (including `tasks/ios`) with zero errors with Guava 27.1-android only and the buildserver classpath from `build.xml`. `buildserver/build.xml` parses as valid XML. Search finds no remaining reference to `guava-14.0.1.jar`.
- [ ] Not run: full `ant` build, buildserver tests, a real Android/iOS build, and the appengine GWT compile. `guava-20.0.jar` and `guava-gwt-20.0.jar` stay because the appengine server and GWT client still use them.

### 78. Upgrade appengine server Guava to 27 (done in local source tree; saved as a patch)
Patch: `patches/0039-upgrade-appengine-server-guava-27.patch` (applies cleanly with `git apply --check`).
- [x] Changed `appengine/build.xml` so the WAR copies `guava-27.1-android.jar` instead of `guava-20.0.jar`, and so the `AiServerLibTests` and `AiSharedLibTests` classpaths use Guava 27. This matches the Guava jar now used by `common`, `components`, and the buildserver. `guava-20.0.jar` no longer goes into the server WAR.
- [x] Kept `guava-20.0.jar` and `guava-gwt-20.0.jar` in the three client/GWT compile and test classpaths (`AiClientLib`, `YaClientApp`, `AiClientLibTests`). The GWT client sources import `com.google.common.*` classes, and the GWT compile uses `guava-gwt-20.0.jar`. Changing those without a matching GWT library upgrade would be unsafe.
- [x] Checks run: `git apply --check` on patch 39 (pass). `javac` compiles all 93 Java files under `appengine/src/com/google/appinventor/server` with zero errors with Guava 27.1-android only (the classpath excludes Guava 20, Guava GWT, and bundletool). `appengine/build.xml` parses as valid XML. Search shows the only remaining `guava-20.0.jar` lines in `appengine/build.xml` are the three client/GWT paths (lines 610, 661, and 751).
- [ ] Not run: full `ant` build, `AiServerLibTests`, `AiSharedLibTests`, and the GWT client compile (`YaClientApp`). Those tests need the full ant build and the GWT SDK.

### 79. Add optional template metadata fields (done in local source tree; saved as a patch)
Patch: `patches/0040-template-metadata-fields.patch` (applies cleanly with `git apply --check`).
- [x] `TemplateUploadWizard.TemplateInfo` now parses 15 optional fields from the template JSON: `id`, `category`, `tags[]`, `level`, `minutes`, `components[]`, `backend`, `monetization`, `requires[]`, `appTheme`, `screenshotDark`, `version`, `updated`, `languages[]`, and `license`. Old template JSON files without these fields still load with empty strings or empty arrays. `minutes` is stored as a string and accepts a JSON string or number.
- [x] The MCP server validates the optional fields in `template_issues`: string fields must be non-empty strings; list fields must be arrays of non-empty strings; `minutes` must be a positive integer; `level`, `backend`, `monetization`, and `appTheme` must use the allowed values; `screenshotDark` must point to a non-empty file. `list_templates` includes the optional fields when present. MCP server version is now 0.7.0, and `mcp/README.md` documents the fields.
- [x] Checks run: `git apply --check` on patch 40 (pass). `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` set: 16 tests pass. The test fixture now gives `Good` all 15 optional fields and checks that `list_templates` returns them. A temporary `BadMeta` template checks rejection of an unknown `level`, negative `minutes`, a string `tags`, an empty `requires` item, and a missing dark screenshot. `python mcp/appinventor_mcp.py --check-templates` passes for all built-in templates. `--version` prints `0.7.0`. `javac` against the GWT user jar reports zero errors in `TemplateUploadWizard.java` (the rest of the client compile needs the generated i18n classes from the full build).
- [ ] Not run: full `ant` build and GWT browser compile. The template gallery UI that shows these fields is still open (next line in this section).

### 80. Stronger template validation (MCP server 0.8.0)
- [x] `template_issues` now checks the template `.zip` and metadata in more depth. `project.properties` must have `main`, `name`, `assets`, `source`, and `build`; `main` must be an `appinventor.*` package; path keys must be relative and must not use backslashes. Every `.scm` screen must parse as JSON. Every string that looks like an asset file name in a screen must exist in `assets/` and must not use an unsafe path. Empty assets are flagged.
- [x] Templates are scanned for Google API keys, `sk-` API keys, PEM private keys, placeholder ad or API values (including Google test ad unit `ca-app-pub-3940256099942544` and `YOUR_API_KEY`/`YOUR_AD_UNIT_ID`), email addresses, local or private URLs, and personal paths (`C:\Users\`, `/Users/`, `/home/`). Emails are skipped in `.bky` files to avoid false hits in block code. Text scans cover the template JSON and zip text files (`.scm`, `.bky`, `.yail`, `.properties`, `.json`, `.txt`, `.csv`, `.html`).
- [x] Screenshots, thumbnails, and dark screenshots must be PNG, JPEG, GIF, or WebP files with a valid header; PNG, GIF, and JPEG dimensions are read from the file. Files must not be empty, larger than 10 MB, or wider or taller than 10000 pixels.
- [x] Checks run: `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT`: 16 tests pass. Tests now use a valid minimal PNG for template images and add a `BadContent` template that checks the Google API key, bad image, missing `main`, unsafe path, missing asset, and placeholder ad unit checks. `python mcp/appinventor_mcp.py --check-templates` passes for all 12 built-in templates. `python mcp/appinventor_mcp.py --version` prints `0.8.0`.
- [ ] Not run: one build per template on a buildserver. CI does not run `--check-templates` on the real source yet, because the source tree is not in this repository.

### 81. Template authoring tool and guide
Patch: `patches/0041-template-authoring-guide.patch` (applies cleanly with `git apply --check`).
- [x] New `tools/make_template.py` (Python standard library only). Inputs: `--templates-dir`, `--aia`, `--metadata`, `--screenshot`, `--thumbnail`, and optional `--screenshot-dark`. It reads the metadata JSON, checks the name (1-64 letters, digits, dash, underscore) and image files, makes the template folder, copies the project as `<Name>.zip`, copies images to `screenshot.<ext>`, `thumbnail.<ext>`, and `screenshot-dark.<ext>`, and writes `<Name>.json` with the image fields set. It then runs `mcp.template_issues`. On failure it removes the new folder. It never overwrites an existing folder. It does not overwrite existing templates and has no force flag.
- [x] New `appengine/war/templates/README.md` (patch 41) explains the folder layout, required and optional JSON fields, the authoring command, the check command, and a template quality and safety checklist. The local source tree has the README applied.
- [x] New `tools/test_make_template.py`: 8 tests pass. They cover normal creation, dark screenshot, CLI return code, existing folder protection, bad names, missing required metadata, missing dark arg, bad zip cleanup, missing asset cleanup, and CLI errors.
- [x] CI workflow `.github/workflows/mcp-tests.yml` now triggers on `tools/**` and runs `python tools/test_make_template.py` after the MCP tests.
- [x] Checks run: `python tools/test_make_template.py` (8 tests pass); `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` (16 tests pass); `python mcp/appinventor_mcp.py --check-templates` with the new README in the source tree (12 templates, 0 failures); `git apply --check` on patch 41 (pass); `python -m py_compile` on the new tool and test (pass).
- [ ] Not run: CI on GitHub, a Designer "Export as template" action, and template variant folders (`Starter` and `Complete`). The template gallery UI is still open. (The authoring tool now has 11 tests after sections 86, 89, and 91.)

### 82. Bundle the YR translate tutorial locally
Patch: `patches/0042-bundle-translate-tutorial.patch` (applies cleanly with `git apply --check`).
- [x] `NoProjectDialogBox.handleGoToYR` no longer loads `appinventor.mit.edu/yrtoolkit/yr/aiaFiles/hello_bonjour/translate_tutorial.asc` from the live site. It calls `TemplateUploadWizard.createProjectFromExistingZip("TranslateApp", ...)` like the HelloCodi and SimpleChatbot buttons. The dialog now works when the MIT host is down. Removed the unused `Window` import.
- [x] Checked that the local `appengine/war/templates/TranslateApp/TranslateApp.zip` has the same screen JSON, block file, and `assets/back.jpg` (same MD5) as the remote `.asc` archive. The local archive uses package `ai_bart` instead of `ai_kdclang` and already passes the template checks.
- [x] Checks run: `git apply --check` on patch 42 (pass); `javac` against the GWT user jar reports zero errors in `NoProjectDialogBox.java` (the rest of the client compile needs generated i18n classes from the full build); `--check-templates` passes for 12 templates including `TranslateApp`.
- [ ] Not run: full `ant` build, GWT browser compile, and a click test of the welcome dialog in a browser.

### 83. Add a Browse templates button to the welcome dialog
Patch: `patches/0043-welcome-browse-templates-button.patch` (applies cleanly with `git apply --check`).
- [x] `NoProjectDialogBox.ui.xml` has a new "Browse templates" button in the bottom row, before "Start a blank project". The button reuses the `ode-noDialogNewProject` style. The text uses a new `ui:msg` key `browseTemplatesButton` with description text for translation.
- [x] `NoProjectDialogBox.java` adds the `browseTemplates` field and handler. The handler hides the welcome dialog and opens the template gallery with `new TemplateUploadWizard().center()`, the same call used by the Projects toolbar action.
- [x] Checks run: `git apply --check` on patch 43 (pass); `javac` against the GWT user jar reports zero errors in `NoProjectDialogBox.java` (the rest of the client compile needs generated i18n classes from the full build); `xml.etree.ElementTree.parse` on the edited UI XML (pass).
- [ ] Not run: full `ant` build, GWT browser compile, and a browser click test of the welcome dialog button. The template gallery filters, search, badges, and dark screenshot switch are still open.

### 84. Template gallery search, category filter, badges, and dark preview
Patch: `patches/0044-template-gallery-filters-and-details.patch` (applies cleanly with `git apply --check`).
- [x] `TemplateUploadWizard` now has a filter row with a search box and a category drop-down. Search matches name, subtitle, description, category, level, backend, monetization, app theme, id, tags, components, and requirements. The category list is built from the current template repository, keeps the previous selection when possible, and resets the search when the repository changes.
- [x] `TemplateWidget` shows metadata badges from the optional JSON fields: level, minutes, category, backend, monetization, requirements ("Needs X"), and tags. It also shows a details block with components used, app theme, and license. Values are escaped for HTML.
- [x] Dark preview: a "Dark preview" button appears when `screenshotDark` is set and switches the large preview to the dark screenshot. It returns to "Dark preview" for the next template.
- [x] Empty search results show "No templates match your search." and clear the selected template name. The first matching template is selected and previewed.
- [x] Checks run: `git apply --check` on patch 44 (pass); `javac` against the GWT user jar reports zero errors in `TemplateUploadWizard.java` (the rest of the client compile needs generated i18n classes from the full build); `--check-templates` passes for 12 templates.
- [ ] Not run: full `ant` build, GWT browser compile, and browser tests of search, category filter, selection, and the dark preview button. The new UI labels are plain English strings, not yet localized. The larger multi-screen preview and "Use template" button are still open.

### 85. Template gallery "Use template" button and "What you will build" heading
Patch: `patches/0045-template-use-button-and-build-heading.patch` (applies cleanly with `git apply --check`).
- [x] `TemplateUploadWizard` renames the wizard confirm button to "Use template" and shows a "What you will build" heading above the template description.
- [x] The confirm command now stops with an alert if no template is selected. The confirm button is disabled when a search or category filter shows no templates, and enabled again when results return.
- [x] Checks run: `git apply --check` on patch 45 (pass); `javac` against the GWT user jar reports zero errors in `TemplateUploadWizard.java` (the rest of the client compile needs generated i18n classes from the full build); `--check-templates` passes for 12 templates.
- [ ] Not run: full `ant` build, GWT browser compile, and browser tests. The new labels are plain English strings, not yet localized. The multi-screen preview and the gallery inside the New Project dialog are still open.

### 86. Template multi-screen preview (`screenshots[]`)
Patch: `patches/0046-template-multi-screen-preview.patch` (applies cleanly with `git apply --check`).
- [x] Metadata field `screenshots`: optional list of extra image file names shown after `screenshot`. It is validated like the other template images. `template_issues` checks each entry for a non-empty valid image, `list_templates` includes it, and MCP server version is 0.9.0.
- [x] `tools/make_template.py` takes repeatable `--extra-screenshot PATH`. It copies files as `screenshot-2.<ext>`, `screenshot-3.<ext>`, and so on, and writes the list to `screenshots` in the template JSON. If metadata lists `screenshots` and no extra image is passed, the tool stops with an error. The source `appengine/war/templates/README.md` documents the field and flag.
- [x] `TemplateUploadWizard.TemplateInfo` parses `screenshots`. `TemplateWidget` now shows Previous screen and Next screen buttons and a counter (for example `1 / 3`) when a template has more than one light screenshot. The dark preview button hides the light pager while it is on. `javac` against the GWT user jar reports zero errors in `TemplateUploadWizard.java`.
- [x] Checks run: `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` (16 tests pass); `python tools/test_make_template.py` (10 tests pass, including extra screenshots and the missing extra error); `python mcp/appinventor_mcp.py --check-templates` (12 templates, 0 failures); `git apply --check` on patch 46 (pass); `python mcp/appinventor_mcp.py --version` prints `0.9.0`.
- [ ] Not run: full `ant` build, GWT browser compile, and browser tests of the multi-screen pager and dark preview. The new UI labels are not localized. The gallery inside the New Project dialog is still open.

### 87. Add a Templates button to the New Project dialog
Patch: `patches/0047-new-project-templates-button.patch` (applies cleanly with `git apply --check`).
- [x] `NewYoungAndroidProjectWizard.ui.xml` adds a "Templates" button to the button row, before Cancel and OK. It uses the existing `ode-TextButton` style and a new `templatesButton` text key.
- [x] `NewYoungAndroidProjectWizard.java` adds the `templatesButton` field and handler. The handler hides the New Project dialog and opens the template gallery with `new TemplateUploadWizard().center()`.
- [x] Checks run: `git apply --check` on patch 47 (pass); `javac` against the GWT user jar reports zero errors in `NewYoungAndroidProjectWizard.java` with a temporary stub for the generated `ComponentTranslationTable` class (remaining errors are other generated classes); `xml.etree.ElementTree.parse` on the edited UI XML (pass).
- [ ] Not run: full `ant` build, GWT browser compile, and a browser click test of the New Project dialog button. The unused `NewYoungAndroidProjectWizardNeo` UI was not updated. The new label is not localized. A true tab layout is still open.

### 88. Move template gallery labels into `OdeMessages`
Patch: `patches/0048-localize-template-gallery-labels.patch` (applies cleanly with `git apply --check`).
- [x] Added 18 `OdeMessages` methods with `@DefaultMessage` and `@Description`: browse and templates buttons, Use template, search label and placeholder, category label and all-categories option, no-match and choose-first messages, What you will build, Components used, App theme, License, minutes and needs badges, dark and light preview, Previous screen, and Next screen.
- [x] `TemplateUploadWizard` uses these messages instead of hardcoded strings for the filter row, empty results, confirm button, badges, details, pager, and dark preview. `NoProjectDialogBox.ui.xml` and `NewYoungAndroidProjectWizard.ui.xml` now use `{messages.browseTemplatesButton}` and `{messages.templatesButton}` instead of inline `ui:msg` keys.
- [x] Checks run: `git apply --check` on patch 48 (pass); `javac` against the GWT user jar reports zero errors in `TemplateUploadWizard.java`, `NewYoungAndroidProjectWizard.java` (with a temporary stub for the generated `ComponentTranslationTable` class), and `OdeMessages.java` (remaining errors are other generated classes); XML parse of both edited UI files (pass); search shows no hardcoded copies of the moved labels.
- [ ] Not run: full `ant` build, GWT browser compile, and browser tests. Section 93 translates the new strings into 6 locales, and section 94 translates the other 14, so all 20 locale files now have the new strings.

### 89. Template variant metadata field (`variant`)
Patch: `patches/0049-template-variant-field.patch` (applies cleanly with `git apply --check`).
- [x] Metadata field `variant`: optional string with allowed values `Starter` or `Complete`. MCP server version is 0.10.0; `template_issues` rejects other values and `list_templates` returns the field. `mcp/README.md` documents it.
- [x] `tools/make_template.py` has `--variant Starter|Complete` to set the field or override the metadata file. The source `appengine/war/templates/README.md` documents the field and flag.
- [x] `TemplateUploadWizard.TemplateInfo` parses `variant`; the gallery search matches it and shows it as a badge. `javac` against the GWT user jar reports zero errors in `TemplateUploadWizard.java`.
- [x] Checks run: `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` (16 tests pass, including good and bad `variant` values); `python tools/test_make_template.py` (10 tests pass, including CLI `--variant Complete`); `python mcp/appinventor_mcp.py --check-templates` (12 templates, 0 failures); `python mcp/appinventor_mcp.py --version` prints `0.10.0`; `git apply --check` on patch 49 (pass).
- [ ] Not run: full `ant` build, GWT browser compile, and browser tests. No real Starter/Complete template folder pairs were added yet; the field is ready for them.

### 90. Plan status cleanup
- [x] Updated section 35: log4j 1.2.16 removal is done (patch 26, section 65); server logging moved to `java.util.logging` (section 96); keyczar 0.66 and the `HttpOnly` cookie flag are still open. Marked the CI workflow item done: this repo runs MCP and authoring-tool tests in `.github/workflows/mcp-tests.yml`, and patch 16 adds the template check step to the source `ant.yml` when `mcp/` is present. Marked MCP build submission done (v0.6, section 60); more write tools remain open.
- [x] Checked the open items in sections 80, 86, 87, and 89. They still describe real remaining work (CI on real source, buildserver template build, true New Project tab layout, translations, Starter/Complete folders).
- [ ] Still open in the plan: Starter and Complete template folders for more templates, keyczar replacement, Guava 20/GWT client upgrade, and the larger UI, component, backend, and CI items. The `HttpOnly` cookie flow is done in section 97.

### 91. Publish notes for commercial templates (`how-to-publish.md`)
Patch: `patches/0050-commercial-template-publish-doc.patch` (applies cleanly with `git apply --check`).
- [x] MCP server version 0.11.0: `template_issues` now requires `how-to-publish.md` when `monetization` is `ads`, `rewarded`, `IAP`, or `subscription`. The file must be non-empty, under the text size limit, contain no secret/email/private URL/private path patterns, and have these second-level headings: `## Store listing`, `## Privacy`, `## Permissions`, `## Ads and purchases`, and `## Test plan`.
- [x] `tools/make_template.py` has `--publish-doc path/to/file.md`. It copies the file to `how-to-publish.md`, rejects a missing or non-Markdown file, and asks for the flag when metadata sets a commercial `monetization` value. The source `appengine/war/templates/README.md` (patch 50) documents the flag, the file check, and a sample section layout.
- [x] `mcp/README.md` documents the new check.
- [x] Checks run: `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` (16 tests pass; the template test now covers missing doc, missing section, email leak, and a clean doc); `python tools/test_make_template.py` (11 tests pass; CLI copies the doc, and a commercial template without the flag or with missing sections is rejected and cleaned up); `python mcp/appinventor_mcp.py --check-templates` (12 templates, 0 failures); `python mcp/appinventor_mcp.py --version` prints `0.11.0`; `python -m py_compile` on the changed Python files (pass); `git apply --check` on patch 50 (pass).
- [ ] Not run: full `ant` build, GWT browser compile, and GitHub Actions. No commercial template was added yet.

### 92. Built-in template metadata and QA checklist
Patch: `patches/0051-template-metadata-and-qa-checklist.patch` (applies cleanly with `git apply --check`).
- [x] All 12 built-in template JSON files now have `category`, `level`, `minutes`, `tags`, `version` (`1.0.0`), `updated` (`2026-12-28`), `languages` (`["en"]`), `monetization` (`none`), and `appTheme` (`light`). Some also have `components` taken from the real `.scm` screens in the template zip, and `SoundLibrary` has `backend` `TinyDB`. The gallery filters and badges now have data for every built-in template.
- [x] `HelloPurrStarter` has `variant` `Starter`; `HelloPurr` has `variant` `Complete`. The pair existed in the source tree, but the metadata did not tag the pair before.
- [x] `appengine/war/templates/README.md` adds the edge-to-edge layout check, trademarked game-name examples, and the Play Families ad note to the QA checklist.
- [x] Checks run: `python mcp/appinventor_mcp.py --check-templates` (12 templates, 0 failures); `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` (16 tests pass); `git apply --check` on patch 51 (pass).
- [ ] Not run: full `ant` build, GWT browser compile, and a browser test of the gallery filters and badges with the new metadata. Categories, minutes, and tags are estimates and need a check by a template owner.

### 93. Template gallery label translations (6 locales)
Patch: `patches/0052-template-gallery-translations.patch` (applies cleanly with `git apply --check`).
- [x] Added the 19 new template gallery and button labels to `OdeMessages_es_ES.properties`, `OdeMessages_pt_BR.properties`, `OdeMessages_fr_FR.properties`, `OdeMessages_de.properties`, `OdeMessages_ja.properties`, and `OdeMessages_zh_CN.properties` (19 keys each, with the `{0}` placeholders kept).
- [x] A script checked that each of the 6 files has all 19 keys once, no duplicate new keys, and no wrong `{0}` placeholders. `OdeMessages_es_ES.properties` has one duplicate key from before this patch; it was not touched.
- [x] `git apply --check` on patch 52 (pass).
- [ ] Not run: full `ant` build, GWT browser compile, or a browser check of the gallery in each language. A speaker of each language should review the text.
- [x] The other 14 locale files (`ca`, `hu`, `hy`, `it_IT`, `ko_KR`, `lt`, `nl`, `pl`, `pt`, `ru`, `sv`, `tr`, `uk`, `zh_TW`) are done in section 94.

### 94. Template gallery label translations (remaining 14 locales)
Patch: `patches/0053-template-gallery-translations-rest.patch` (applies cleanly with `git apply --check`).
- [x] Added the 19 new template gallery and button labels to `OdeMessages_ca.properties`, `OdeMessages_hu.properties`, `OdeMessages_hy.properties`, `OdeMessages_it_IT.properties`, `OdeMessages_ko_KR.properties`, `OdeMessages_lt.properties`, `OdeMessages_nl.properties`, `OdeMessages_pl.properties`, `OdeMessages_pt.properties`, `OdeMessages_ru.properties`, `OdeMessages_sv.properties`, `OdeMessages_tr.properties`, `OdeMessages_uk.properties`, and `OdeMessages_zh_TW.properties`. All 20 locale files now have the 19 new keys.
- [x] The script checked that each of the 14 files has all 19 keys once, no duplicate new keys, and the right `{0}` placeholders. Existing line endings kept: `OdeMessages_hu.properties` stays CRLF; the others stay LF. The `OdeMessages_ko_KR.properties` and `OdeMessages_pl.properties` files gained a missing final newline.
- [x] `git apply --check` on patch 53 (pass).
- [ ] Not run: full `ant` build, GWT browser compile, or a browser check of the gallery in each language. A speaker of each language should review the text.

### 95. No login on GET password-reset link
Patch: `patches/0054-no-login-on-setpw-get.patch` (applies cleanly with `git apply --check`).
- [x] `LoginServlet.doGet` for `/login/<uid>/setpw` no longer logs the user in and no longer sets an authentication cookie. It checks the token and shows the password form.
- [x] `LoginServlet.doPost` for `/login/<uid>/setpw` now reads the token id from the URL, re-checks the token and its 24-hour age, looks up the user by email, sets the password, clears the reset tokens, and then sets the login cookie before the redirect. A missing, invalid, or expired token now fails with "Invalid Set Password Link" before any password change.
- [x] Checks run: `javac` compiles `LoginServlet.java` with zero errors; a proxy-request harness ran 4 cases: GET setpw gives the form, no `Set-Cookie` header, and no redirect; POST with an unknown token redirects with "Invalid Set Password Link" and does not set a password; cross-site POST gets 403 with "Cross-site request is not allowed."; POST with an expired token redirects with "Invalid Set Password Link" and does not set a password; `git apply --check` on patch 54 (pass).
- [ ] Not run: full `ant` build, server tests, and a live password-reset flow in a browser. The harness could not test the successful POST cookie path because this tree has no `authkey`; the compile covers that code path.

### 96. Move server logging from log4j to java.util.logging
Patch: `patches/0055-server-logging-jul.patch` (applies cleanly with `git apply --check`).
- [x] `RestServlet` now uses `java.util.logging.Logger`; its 2 `error` calls use `severe`. `CrashReport` drops the log4j overload (all callers already pass a `java.util.logging.Logger`). `GalleryToken` drops its unused log4j import and logger field. No `org.apache.log4j` reference remains in appengine, buildserver, common, or components source.
- [x] Reload4j stays in `lib/log4j` for keyczar only, and the WAR config stays for keyczar. `lib/log4j/README` says so.
- [x] Checks run: `javac` compiles `CrashReport.java`, `RestServlet.java`, and `GalleryToken.java` with zero errors; grep finds 0 `org.apache.log4j` references in the server, buildserver, common, and component sources; `git apply --check` on patch 55 (pass).
- [ ] Not run: full `ant` build, server startup, and server tests. Keyczar still needs the reload4j jar until keyczar is replaced.

### 97. HttpOnly auth cookie with short-lived asset tokens
Patch: `patches/0056-httponly-asset-token.patch` (applies cleanly with `git apply --check`).
- [x] New `/ode/assettoken` servlet (`AssetTokenServlet`) sits behind `odeAuthFilter`. It requires a normal login cookie and returns a token that starts with `asset:`. The token is encrypted with the same keyczar key as the login cookie (flag `session.keyfile`) and holds the user ID and an expiry 2 minutes ahead. The response sets `Cache-Control: no-store`.
- [x] New `AssetTokenUtil` makes and checks the token. `OdeAuthFilter.getUserInfo` accepts an asset token only on `/ode/download/file/...` and `/ode/download/project-cached/...`; it rejects the token on every other URL, including `/ode/assettoken` and user-file downloads. An asset-token user is never an admin. Expired, tampered, and far-future tokens are rejected.
- [x] `CookieUtil` now adds `HttpOnly` to the auth cookie and the clear cookie. `blocklyeditor/src/replmgr.js` no longer reads `document.cookie`: new `Blockly.ReplMgr.getAssetToken` calls `/ode/assettoken` with XHR, and the Companion update, `connectCache`, and `putAsset` flows use the returned token. The token call is guarded against double callbacks. No `document.cookie` remains in `blocklyeditor/src` (`Ode.finish` still has an unused JS delete for the old cookie; it has no callers).
- [x] Checks run: `javac` compiles `OdeAuthFilter.java`, `AssetTokenUtil.java`, `AssetTokenServlet.java`, and `CookieUtil.java` with zero errors; `web.xml` parses as XML; `node --check blocklyeditor/src/replmgr.js` passes; a Java test harness with a fresh temporary keyczar key passes 17 of 17 checks (token make/verify, expiry, tamper, far-future token, download-only URI check, admin flag false, login cookie still accepted, servlet 200/401 and no-store); `git apply --check` on patch 56 (pass).
- [ ] Not run: full `ant` build, server startup, GWT browser compile, and a live editor-to-Companion asset download. The harness used a temporary keyczar key, not the deployment `authkey`.

### 98. MCP tool: export_project_to_aia (server 0.12.0)
- [x] Added write tool `export_project_to_aia(path, optional name)` to `mcp/appinventor_mcp.py` (version 0.12.0). It appears only in write mode. It checks the project folder with `validate_project_dir` first, then zips the files into `<output-dir>/<name>.aia`. If an archive with that name exists, it adds `-1`, `-2`, and so on. It never overwrites. The default name comes from the project `name=` entry when that name is valid; otherwise `mcpExport`.
- [x] Safety: archive names use the same rule as project names; file count and size limits match project checks; symlinks and `.mcp-audit.log` are skipped; the output folder must be outside the project folder; the new `.aia` is checked with `inspect_aia` and removed if checks fail. Each call adds a JSON line to `.mcp-audit.log` with tool, name, project, source, target, ok, error, files, bytes, and sha256. A rejected output folder inside the project folder is not touched and gets no audit file.
- [x] `mcp/README.md` documents the tool, inputs, and safety rules.
- [x] Checks run: `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` (17 tests pass, including the new export test for default and explicit names, `-1` suffix, zip contents, `inspect_aia` check, audit log, bad names, bad or missing folders, and output-folder-inside-project rejection); `python mcp/appinventor_mcp.py --version` prints `0.12.0`; an export of an unpacked real `HelloPurr` template made `HelloPurrExport.aia` with 6 files, 0 issues, components `Button`, `Form`, `Sound`, and 4 blocks.
- [ ] Not run: a real MCP client UI and an App Inventor import of the exported `.aia` in a browser.

### 99. One-file Windows exe and easy local run for the MCP server (server 0.13.0)
- [x] Added `mcp/AppInventorNEXT-MCP.exe` (9.3 MB, PyInstaller one-file build) so Windows users can run the MCP server without a Python install. `tools/build_mcp_exe.py` rebuilds it on Windows or another OS and keeps build files in a temp folder.
- [x] `find_root` now also checks the folder of the running exe (when frozen), its parent, the current working directory, and their `appinventor/` and `appinventor-sources-master/appinventor-sources-master/appinventor/` children. `--root` and `APP_INVENTOR_ROOT` still work.
- [x] When the server starts in a terminal (stdin is a TTY), it prints the version, source root, and a short "how to add to your MCP client" note, then waits for Enter. MCP clients use pipes, so they still get the normal stdin/stdout protocol.
- [x] `mcp/README.md` documents the exe, client configuration, template check command, and rebuild command; root `README.md` points to it. MCP version is now 0.13.0.
- [x] Checks run: `python tools/build_mcp_exe.py` exit 0; `mcp/AppInventorNEXT-MCP.exe --version` prints `0.13.0`; an exe stdio smoke test returned initialize (`version 0.13.0`), 9 tools, and a good `list_components` result; running the exe from the source root without `--root` with `--check-templates` checked 12 templates with 0 failures; `python mcp/test_appinventor_mcp.py` with `APP_INVENTOR_ROOT` passes 17 tests.
- [ ] Not run: a real MCP client UI, a double-click test, and a run on a second Windows PC. The full App Inventor editor is still not an exe; it needs the upstream source build (`ant`, GWT, and an auth key) and is not included in this repo.

### 100. Full local editor build and portable Windows launcher
Patch: `patches/0057-gwt-safe-secure-anon-account.patch` (applies cleanly with `git apply --check` on the state after patches 1-56).
- [x] Fixed a GWT client compile error caused by patch 1: `AccountUtil` is compiled for the browser client, and GWT has no `java.security.SecureRandom`. Moved secure random generation for anonymous account IDs into server-side `PostgreSQLStorageIo` (`SecureRandom` masked to 44 bits), and changed `AccountUtil` to a pure `accountIdFromLong` formatter. Removed the old `generateAccountId` and `main` from the shared class. The full build now compiles the GWT module.
- [x] Full source build ran with JDK 21 (Temurin 21.0.12) and Ant 1.10.15: `ant -Dskip.ios=true noplay` -> BUILD SUCCESSFUL (4m 43s); `ant` in `starter` -> BUILD SUCCESSFUL; `ant package` -> BUILD SUCCESSFUL (23s, `standalone.zip` 232 MB). `BuildDocs` failed without `bundle` (non-fatal). iOS, Play, and Emulator targets were skipped.
- [x] Built a portable local folder at `C:/Users/aottw/Downloads/AppInventor-NEXT-Local` (501 MB): Jetty home/config from `image/opt/appinventor`, `appinventor.war`, `starter.jar`, 42 buildserver jars, a jlink Java 21 runtime (62 MB), PostgreSQL 17.6 `bin`/`lib`/`share` (134 MB), `pgdata`, fresh auth/token/gallery/survey keys, and `appinventor.ini` pointing at `127.0.0.1:5432` with `require.tos = false`.
- [x] Added `tools/full_launcher.py` and `tools/build_full_launcher.py`; built the one-file `AppInventor-NEXT.exe` (9.2 MB, PyInstaller). It starts PostgreSQL if needed, starts Jetty and the buildserver, waits for port 8888, opens the browser, and stops both on Ctrl+C. `--check` starts, checks HTTP, and stops. Fixed a startup hang: `pg_ctl start` must not capture output pipes, because the postmaster inherits them.
- [x] Checks run: `AppInventor-NEXT.exe --version` prints `1.0.0`; `AppInventor-NEXT.exe --check` exit 0 (started PostgreSQL and App Inventor, `GET http://localhost:8888/` -> HTTP 200 after redirect, stopped PostgreSQL cleanly); manual live test: `POST /login` with `noaccount=true` logged in, set the HttpOnly `AppInventor` cookie (patch 56 works live), created secure anonymous account `anon-6447598210327`, returned the ODE page; `ode/ode.nocache.js`, `ode/messages.nocache.js`, and `static/css/gwt.css` returned HTTP 200; the buildserver bound port 9990.
- [ ] Not run: a real browser render/interaction of the GWT editor, creating a project in the UI, an APK build, or a run on a second PC. The full editor is a portable folder plus launcher exe, not one single file; the 501 MB folder is local only and not committed.

### 101. First-run keys and GitHub release
- [x] `tools/full_launcher.py` is now 1.1.0. It creates fresh `authkey`, `tokenkey`, `gallerykey`, and `surveykey` on first run when they are missing, and requires `appinventor.ini` before start. This lets a release zip omit keys and `pgdata`.
- [x] Added `tools/package_local_release.py`. It zips the portable folder and leaves out `pgdata`, `logs`, generated keys, and `appinventor.xml`. The launcher creates them on first run. The release zip is 406.2 MB with 2,202 files.
- [x] Fixed `--check` after the first fresh test timed out at 20s on the first HTTP request. `--check` now retries `GET /` for up to 120s.
- [x] Fresh extraction test on the final zip: extracted to a new folder, ran `AppInventor-NEXT.exe --check` -> created all four keys, created the PostgreSQL cluster and `appinventor_db`, started Jetty and the buildserver, `GET http://localhost:8888/` -> HTTP 200, exit 0, PostgreSQL stopped cleanly.
- [ ] Not run: a real browser UI test, an APK build, or a second PC test.
- [x] GitHub release: `v0.1.0` at https://github.com/OmarTools/App-Inventor-NEXT/releases/tag/v0.1.0 with `AppInventor-NEXT-Local-Windows.zip` (425,937,558 bytes), `AppInventor-NEXT.exe`, `AppInventorNEXT-MCP.exe`, and `AppInventor-NEXT-v0.1.0-patches.zip`. GitHub reports all four assets uploaded and the release published.

### 102. Live browser and APK build test; fix ReceiveBuildServlet output folder
Patch: `patches/0058-receive-build-nested-output-dir.patch` (applies cleanly with `git apply --check` on the state after patches 1-57).
- [x] Browser check with the local server: login page loaded, **Continue Without An Account** worked, the anonymous revisit code showed, **New project** created `LocalCheck`, the Designer loaded with the component palette and properties, and the Blocks editor loaded with the built-in block categories and workspace. No console errors appeared.
- [x] APK build test from the editor found a real bug from patch 4: the buildserver callback URL is `/ode2/receivebuild/<encrypted>/build/Android`, but patch 4 rejected every `uriComponents[4]` that contains `/` with HTTP 400. The buildserver compiled, dexed, zipaligned, and signed `LocalCheck.apk`, then failed to send progress and the final APK (all callbacks got 400). The editor stayed at 50 percent.
- [x] Fixed `ReceiveBuildServlet` with `isSafeBuildDir`: it requires a safe path, the `build/` prefix, no extra slash, and a target name that matches `[A-Za-z0-9_-]{1,32}`. It still rejects `..`, backslashes, absolute paths, and extra path segments. Patch 58 saved and checked.
- [x] Rebuilt with `ant -Dskip.ios=true noplay` (20s, BUILD SUCCESSFUL) and `ant package` (25s, BUILD SUCCESSFUL); replaced `appinventor.war` in the portable folder. Re-ran the APK build from the editor: progress 0 to 100 was received, `build/Android/LocalCheck.apk` and `build/Android/build.out` were saved, and the editor showed the download link. `GET /b/try1` returned HTTP 200 `application/vnd.android.package-archive`, 3.6 MB, 442 zip entries, `AndroidManifest.xml`, `classes.dex`, `classes2.dex`, and an APK Signing Block.
- [x] Repackaged `AppInventor-NEXT-Local-Windows.zip` with the fixed WAR. Fresh extraction test: `AppInventor-NEXT.exe --check` exit 0; created keys and database, returned HTTP 200, stopped PostgreSQL cleanly.
- [x] Published release `v0.1.1` at https://github.com/OmarTools/App-Inventor-NEXT/releases/tag/v0.1.1 with the fixed zip (425,937,730 bytes), launcher exe, MCP exe, and 58-patch bundle. GitHub reports all four assets uploaded. Added a note to the `v0.1.0` release that points to `v0.1.1`.
- [ ] Not run: installing the APK on a device or emulator, iOS/Play/Emulator Ant targets, `BuildDocs`, or a second Windows PC.

### 103. Upstream test suites after the full build
- [x] `appengine` `ant AiServerLibTests`: 37 tests, 0 failures, 0 errors, 1 skipped; BUILD SUCCESSFUL.
- [x] `appengine` `ant AiSharedLibTests`: 26 tests, 0 failures, 0 errors; BUILD SUCCESSFUL.
- [x] `buildserver` `ant -Dskip.ios=true tests`: 104 tests, 0 failures, 0 errors; BUILD SUCCESSFUL.
- [x] `common` `ant tests`: 10 tests, 0 failures, 0 errors; BUILD SUCCESSFUL.
- [~] `components` `ant -Dskip.ios=true tests` ran 25 test classes (618 tests, 2 failures, 39 errors) before the 5-minute tool timeout stopped it during `MarkerTest`. All failures are Windows/JDK environment issues, not patch regressions: `ClockTest.testAddSeconds` (JDK 21 uses a narrow no-break space in `AM`), and `DataFileTest`, `FileTest`, and `MapTest.save` (`URI has an authority component` for `file:///C:/...` paths, plus `file:///android_asset/` path formatting). The rest of the components suite did not run.
- [x] `appengine` `ant AiClientLibTests`: 25 tests in 7 classes, 0 failures, 0 errors; BUILD SUCCESSFUL in 2 minutes 22 seconds. Includes the GWT-compiled `OdeTest` (2 tests, 133 seconds).
- [ ] Not run: root `ant tests` (also runs Blockly Karma, iOS, and remaining components tests), template build for every built-in template, and GitHub Actions full build.

### 104. Template gallery live check; Starter labels and HelloCodiComplete
Patch: `patches/0059-template-starter-variants-and-hellocodi-complete.patch` (`git apply --check` passes on the state after patches 1-58).
- [x] Live browser check of the template gallery from **New Project -> Templates**: opened from the real New Project dialog, showed all built-in templates with categories, search, badges, "What you will build", details, and "Use template". Search `Purr` filtered to HelloPurr and HelloPurrStarter. `Use template` on HelloPurrStarter created project 2 (`HelloPurrStarter`) with `kitty.png` and `meow.mp3`. `Use template` on HelloPurr created project 3 and loaded the tabby blocks (`Button1.Click` -> `Sound1.Play` and `Sound1.Vibrate`).
- [x] Tagged the 8 built-in templates that have empty blocks as `variant` `Starter`: DIYBookClub, HelloCodi, MapTheMovement, MyToDoList, SimpleChatbot, SnapchatRemix, SoundLibrary, TranslateApp. HelloPurrStarter was already `Starter` and HelloPurr was already `Complete`. DontGetFaked and MoodRing already contain blocks, so they are left untagged.
- [x] Added `HelloCodiComplete`: metadata with `variant` `Complete`, `components` Button and Sound, and relative screenshot/thumbnail links to HelloCodi; zip built from HelloCodi with `Button1` image `codi.jpg`, `Sound1` source `Bee-Sound.mp3`, and the working Click blocks. The HelloCodi starter stays as `HelloCodi`.
- [x] Checks run: `python mcp/appinventor_mcp.py --check-templates` (13 templates, 0 failures); `python mcp/test_appinventor_mcp.py` (17 tests, 0 failures, 1 skipped); `python tools/test_make_template.py` (11 tests, 0 failures); `git apply --check` and `git apply` of patch 59 on the pre-change tree (both exit 0); copied updated templates into `appengine/build/war/templates`, `ant -Dskip.ios=true package` BUILD SUCCESSFUL, and the WAR contains the new folder and updated JSON files.
- [x] Live browser check after installing the new WAR: gallery showed 13 templates; HelloCodiComplete showed the `Complete` badge and loaded its screenshot. `Use template` created project 4 (`HelloCodiComplete`) with `codi.jpg` and `Bee-Sound.mp3`, loaded the Blocks editor with `Button1.Click` -> `Sound1.Play` and `Sound1.Vibrate`, and built an APK from the Build menu. Progress reached 100; `build/Android/HelloCodiComplete.apk` was saved; the download link `/b/402gc` returned HTTP 200, 3.7 MB, 444 zip entries, `AndroidManifest.xml`, `classes.dex`, and `classes2.dex`.
- [x] Repackaged `AppInventor-NEXT-Local-Windows.zip` (426,021,153 bytes) with the new WAR and ran a fresh extraction test: `AppInventor-NEXT.exe --check` exit 0, created keys and database, HTTP 200, PostgreSQL stopped cleanly. The extracted WAR contains HelloCodiComplete and the Starter label on HelloCodi.
- [x] Published release `v0.1.2` at https://github.com/OmarTools/App-Inventor-NEXT/releases/tag/v0.1.2 with the new zip, launcher exe, MCP exe, and 59-patch bundle. GitHub reports all four assets uploaded. Added a note to the `v0.1.1` release that points to `v0.1.2`.
- [ ] Still open: Complete partner variants for the other starters, variant labels for MoodRing and DontGetFaked, commercial template folders, running template checks in CI on the real source, and a build for every template.

### 105. Live password reset flow check (section 95 and section 97)
- [x] Started the portable editor server and created a temporary account `resetcheck@example.invalid` plus one `pwData` row directly in the local PostgreSQL database (deleted after the test). This simulates a user who clicks the reset link from email.
- [x] `GET /login/<valid-token>/setpw` with no session cookie: HTTP 200, returned the "Set Your Password" form with `action="/login/<token>/setpw"`, and sent **no** `Set-Cookie` header. This confirms patch 54: a GET request on the reset link does not log the user in.
- [x] `GET /login/not-a-real-token/setpw`: HTTP 302 to `/login/?locale=&error=Invalid Set Password Link`, no cookie.
- [x] `POST /login/<valid-token>/setpw` with `password=ResetTestPass123!&locale=en`: HTTP 302 to `/?locale=en`, sent `Set-Cookie: AppInventor=...; Path=/; SameSite=Lax; HttpOnly` (patch 56), set the account password to a `sha256:120000:...` hash, and removed the `pwData` row.
- [x] Reusing the same token with POST returned HTTP 302 to `Invalid Set Password Link` and sent no cookie. Logging in with `POST /login/` using the new password returned HTTP 302 to `/` with the HttpOnly `AppInventor` cookie.
- [x] Cleaned up the temporary account and `pwData` row from the local database. No server code changed for this check.

### 106. Branding refresh, README rewrite, and remaining template labels
Patch: `patches/0060-variant-labels-moodring-dontgetfaked.patch` (`git apply --check` and apply pass on the state after patches 1-59).
- [x] Created an original logo at `assets/logo.png` (1024x1024, 262,084 bytes) and README banner at `assets/banner.png` (1600x500, 282,429 bytes). The mark is a rounded-square navy-to-indigo gradient icon with an interlocking cyan/violet block "N" and a four-point spark. The banner adds the title, tagline, feature chips, and a block-workspace motif. No MIT logo, MIT name, or MIT artwork is used. `docs/BRANDING.md` now describes both files.
- [x] Rewrote `README.md` with the banner, badges, release download table, quick start steps, feature overview, MCP setup, template summary, build steps, repository map, status, and license/trademark notice. Checked both PNG files directly; the GitHub page render itself was not opened in a browser.
- [x] Tagged `MoodRing` as `Starter` (its main screen has no blocks and the project name is `yr_mood_starter`) and `DontGetFaked` as `Complete` (two screens with 167 blocks and working quiz logic). All 13 built-in templates now have a `Starter` or `Complete` label.
- [x] Live browser test of `DontGetFaked`: copied from the template gallery into a project, Designer loaded, built an APK from the Build menu. Progress reached 100; `build/Android/DontGetFaked.apk` was saved; the download link returned HTTP 200, 8,173,364 bytes, 446 zip entries, `AndroidManifest.xml`, `classes.dex`, and `classes2.dex`.
- [x] Checks run: `python mcp/appinventor_mcp.py --check-templates` (13 templates, 0 failures); patch 60 apply check; copied templates to `appengine/build/war/templates` and ran `ant -Dskip.ios=true package` (BUILD SUCCESSFUL); fresh extraction of the new release zip (`AppInventor-NEXT.exe --check` exit 0, HTTP 200, clean stop); WAR contains MoodRing `Starter` and DontGetFaked `Complete`.
- [x] Published release `v0.1.3` at https://github.com/OmarTools/App-Inventor-NEXT/releases/tag/v0.1.3 with the new zip (426,021,173 bytes), launcher exe, MCP exe, and 60-patch bundle. GitHub reports all four assets uploaded. Added a note to the `v0.1.2` release that points to `v0.1.3`.
- [ ] Still open: Complete partner variants for the other starters, commercial template folders, running template checks in CI on the real source, and a build for every template.

### 107. SoundLibraryComplete template
Patch: `patches/0061-template-soundlibrary-complete.patch` (applies cleanly with `git apply --check` on an empty templates folder).
- [x] Added `SoundLibraryComplete` as the Complete partner of the `SoundLibrary` starter. Metadata: category `Music`, level `Beginner`, 30 minutes, tags `sound` and `recording`, backend `TinyDB`, components `Button`, `CheckBox`, `HorizontalArrangement`, `Label`, `ListView`, `Player`, `SoundRecorder`, `TextBox`, `TinyDB`, and `variant` `Complete`. The screenshot and thumbnail links point to `../SoundLibrary/`.
- [x] The zip contains `youngandroidproject/project.properties` (`main=appinventor.ai_bart.SoundLibrary_Complete.Screen1`, `name=SoundLibrary_Complete`), `Screen1.scm`, and `Screen1.bky`. The blocks cover recording with a title, saving to TinyDB, playing, looping, and erasing: 8 component events, 16 method calls, 19 property blocks, 5 `controls_if`, and list and text helpers.
- [x] The template folder was already present in the local WAR (`appinventor.war`, 2026-12-30) in the portable folder `C:/Users/aottw/Downloads/AppInventor-NEXT-Local`; this patch saves it in the repository so the source tree can get it.
- [x] Checks run: `python mcp/appinventor_mcp.py --root <extracted templates> --check-templates` reports `SoundLibrary` and `SoundLibraryComplete` with `"ok": true`; `git apply --check` on patch 61 (pass). The JSON has all required metadata fields and relative image links.
- [ ] Not run: `ant package` with the patch applied on the source tree (the source tree is no longer on this machine), a live gallery/APK build of `SoundLibraryComplete`, and a new release zip. The WAR in the portable folder already contains the folder.

### 108. MyToDoListComplete template
Patch: `patches/0062-template-mytodolist-complete.patch` (applies cleanly with `git apply --check` on an empty templates folder).
- [x] Added `MyToDoListComplete` as the Complete partner of the `MyToDoList` starter. The starter was an empty screen, so the Complete version has its own simple UI: title label, task text box with an Add button, task `ListView`, a Clear all button, `Notifier`, and a `TinyDB` with namespace `MyToDoList`.
- [x] Blocks (59 blocks, unique ids): `Screen1.Initialize` loads the saved list with `TinyDB1.GetValue("tasks", [])` and shows it; `AddButton.Click` rejects an empty task, rejects a duplicate with `lists is in`, adds the task, saves it, updates the list, and clears the text box; `TasksListView.AfterPicking` removes the tapped task, saves, updates the list, and shows a message; `ClearButton.Click` clears the list and saves it, or says it is already empty when the list has 0 items.
- [x] Metadata: category `Productivity`, level `Beginner`, 30 minutes, tags `tasks` and `lists`, backend `TinyDB`, components `Button`, `HorizontalArrangement`, `Label`, `ListView`, `Notifier`, `TextBox`, `TinyDB`, `variant` `Complete`, and relative screenshot/thumbnail links to `../MyToDoList/`.
- [x] Checks run: `python mcp/appinventor_mcp.py --root <extracted templates> --check-templates` checked 16 templates with 0 failures; `MyToDoList` and `MyToDoListComplete` both report `ok: true` and no issues; the `.bky` parses as XML with 59 blocks and 59 unique ids; the `.scm` `$JSON` parses; `git apply --check` on patch 62 (pass).
- [ ] Not run: `ant package` on the source tree, a live gallery/APK build of `MyToDoListComplete`, and a new release zip. The `HorizontalArrangement` widths (`-2`) are a layout guess and should be checked on a phone screen.

### 109. DIYBookClubComplete template
Patch: `patches/0063-template-diybookclub-complete.patch` (applies cleanly with `git apply --check` on an empty templates folder).
- [x] Added `DIYBookClubComplete` as the Complete partner of the `DIYBookClub` starter. The starter was an empty screen, so the Complete version has its own simple UI: title label, book title text box, multi-line review text box, Post review button, reviews `ListView`, Clear all button, `Notifier`, and a `TinyDB` with namespace `DIYBookClub`.
- [x] Blocks (65 blocks, unique ids): `Screen1.Initialize` loads saved reviews with `TinyDB1.GetValue("reviews", [])`; `AddButton.Click` asks for a title and for a review text, joins them as "title - review" with `text_join` (3 items), adds the review, saves it, updates the list, clears both text boxes, and shows a message; `ReviewsListView.AfterPicking` removes the tapped review, saves it, updates the list, and shows a message; `ClearButton.Click` clears all reviews when the list has more than 0 items, or says there is nothing to clear.
- [x] Metadata: category `Reading`, level `Beginner`, 30 minutes, tags `books` and `reviews`, backend `TinyDB`, components `Button`, `Label`, `ListView`, `Notifier`, `TextBox`, `TinyDB`, `variant` `Complete`, and relative screenshot/thumbnail links to `../DIYBookClub/`.
- [x] Checks run: `python mcp/appinventor_mcp.py --root <extracted templates> --check-templates` checked 15 templates with 0 failures; `DIYBookClub` and `DIYBookClubComplete` both report `ok: true` and no issues; the `.bky` parses as XML with 65 blocks and 65 unique ids; the `.scm` `$JSON` parses; `git apply --check` on patch 63 (pass).
- [ ] Not run: `ant package` on the source tree, a live gallery/APK build of `DIYBookClubComplete`, and a new release zip. The layout widths and the 120 px review box height are guesses and need a check on a phone screen.

### 110. Release v0.1.4 with 16 templates and 63 patches
- [x] Added `templates/MyToDoListComplete/` (2 files) and `templates/DIYBookClubComplete/` (2 files) from patches 62 and 63 to the local `appinventor.war` in the portable folder, next to `SoundLibraryComplete` which was already inside. The WAR now has 16 template folders. A backup of the old WAR was made before the change.
- [x] Extracted all templates from the updated WAR and ran `python mcp/appinventor_mcp.py --check-templates`: 16 templates, 0 not ok.
- [x] Built the new release zip with `tools/package_local_release.py` (406.4 MB, 2,202 files). Fresh extraction test of the final zip: `AppInventor-NEXT.exe --check` created the four keys and the database, returned `GET http://localhost:8888/ -> HTTP 200`, stopped PostgreSQL cleanly, exit 0.
- [x] Built `AppInventor-NEXT-v0.1.4-patches.zip` (25,187,896 bytes) with all 63 patches under `patches/`.
- [x] Pushed the repository commits to GitHub and published release `v0.1.4` with the 4 assets (local zip, launcher exe, MCP exe, patches zip). Added a note to the `v0.1.3` release that points to `v0.1.4`.
- [ ] Not run: a live browser test of the two new Complete templates in the editor, an APK build of them, or a test on a second PC. The source tree is still missing, so the WAR was updated directly instead of with `ant package`.

### 111. MoodRingComplete template and release v0.1.5
Patch: `patches/0064-template-moodring-complete.patch` (applies cleanly with `git apply --check` on an empty templates folder).
- [x] Added `MoodRingComplete` as the Complete partner of the `MoodRing` starter. It uses the starter look with the three mood buttons and the three picture assets (`angry.png`, `happys.png`, `sad.png`) copied into the zip `assets/` folder, and adds a Reset counts button, a `Notifier`, and a `TinyDB` with namespace `MoodRing`.
- [x] Blocks (79 blocks, unique ids): `Screen1.Initialize` loads the saved happy, angry, and sad counts with `TinyDB1.GetValue(tag, 0)` and shows them in the three labels; each mood button adds 1 with `math_add`, saves the new count, and updates its label; `ResetButton.Click` sets all three counts and labels to 0, saves them, and shows a message.
- [x] Metadata: category `Health`, level `Beginner`, 25 minutes, tags `mood`, `wellbeing`, `emojis`, backend `TinyDB`, components `Button`, `HorizontalArrangement`, `Label`, `Notifier`, `TinyDB`, `variant` `Complete`, and relative screenshot/thumbnail links to `../MoodRing/`.
- [x] Checks run: `python mcp/appinventor_mcp.py --root <extracted templates> --check-templates` checked 17 templates, 0 failures; `MoodRing` and `MoodRingComplete` both report `ok: true` and no issues; the `.bky` parses as XML with 79 blocks and 79 unique ids and events on `Screen1`, the three mood buttons, and the reset button; `git apply --check` on patch 64 (pass).
- [x] Added `MoodRingComplete` to the local WAR (17 template folders) and rebuilt the release zip (406.5 MB, 2,202 files). Fresh extraction test of the final zip: `AppInventor-NEXT.exe --check` exit 0, HTTP 200, PostgreSQL stopped cleanly; the WAR inside the extracted zip has `MoodRingComplete`. Built `AppInventor-NEXT-v0.1.5-patches.zip` (64 patches). Pushed commits and published release `v0.1.5` with the 4 assets; added a note to `v0.1.4` that points to `v0.1.5`.
- [ ] Not run: a live browser test of `MoodRingComplete` in the editor, an APK build, or a phone screen check.

### 112. SnapchatRemixComplete template and release v0.1.6
Patch: `patches/0065-template-snapchatremix-complete.patch` (applies cleanly with `git apply --check` on an empty templates folder).
- [x] Added `SnapchatRemixComplete` as the Complete partner of the `SnapchatRemix` starter. It keeps the starter screen (title, camera button with the copied `camera.png` asset, full-size `Canvas1`, `Camera1`, `AccelerometerSensor1`), adds four color and clear buttons in a new arrangement, and a `Notifier`.
- [x] Blocks (28 blocks, unique ids): `pictureButton.Click` calls `Camera1.TakePicture`; `Camera1.AfterPicture(image)` sets `Canvas1.BackgroundImage` to the photo and shows a message; `Canvas1.Dragged(x, y, prevX, prevY, draggedSprite)` draws a line from the previous point to the current point with `Canvas1.DrawLine`; the Red, Green, and Blue buttons set `Canvas1.PaintColor` to `&HFFFF0000`, `&HFF00AA00`, and `&HFF0000FF`; `ClearButton.Click` and `AccelerometerSensor1.Shaking` clear the canvas. Event parameters use `field name="VAR0"..` plus `lexical_variable_get`, the same way the SoundLibraryComplete zip does. Color code text is XML-escaped (`&amp;H...`) in the `.bky` so it parses as XML.
- [x] Metadata: category `Photo`, level `Intermediate`, 35 minutes, tags `camera`, `drawing`, `photo`, components `AccelerometerSensor`, `Button`, `Camera`, `Canvas`, `HorizontalArrangement`, `Label`, `Notifier`, `variant` `Complete`, and relative screenshot/thumbnail links to `../SnapchatRemix/`.
- [x] Checks run: `python mcp/appinventor_mcp.py --root <extracted templates> --check-templates` checked 18 templates, 0 failures; `SnapchatRemix` and `SnapchatRemixComplete` both report `ok: true` and no issues; the `.bky` parses as XML with 28 blocks and 28 unique ids and 8 events; the color text fields read back as `&HFFFF0000` etc.; `git apply --check` on patch 65 (pass).
- [x] Added `SnapchatRemixComplete` to the local WAR (18 template folders) and rebuilt the release zip (406.5 MB, 2,202 files). Fresh extraction test of the final zip: `AppInventor-NEXT.exe --check` exit 0, HTTP 200, PostgreSQL stopped cleanly; the WAR in the extracted zip has `SnapchatRemixComplete`. Built `AppInventor-NEXT-v0.1.6-patches.zip` (65 patches). Pushed commits and published release `v0.1.6` with the 4 assets; added a note to `v0.1.5` that points to `v0.1.6`.
- [ ] Not run: a live browser test of `SnapchatRemixComplete`, camera or drawing on a device or emulator, an APK build, or a phone screen check. The `Canvas.Dragged` parameter names and `Canvas.DrawLine`/`PaintColor` calls come from the App Inventor component API and were not compiled by the runtime here.

### 113. TranslateAppComplete template and release v0.1.7
Patch: `patches/0066-template-translateapp-complete.patch` (applies cleanly with `git apply --check` on an empty templates folder).
- [x] Added `TranslateAppComplete` as the Complete partner of the `TranslateApp` starter. It keeps the `back.jpg` background and the "Hello/Hola Translator" title from the starter, and adds a title label, an input text box, a Translate button, a result label, a Clear button, a `Notifier`, and a `TinyDB` with namespace `TranslatePhrases`.
- [x] Decision: the starter uses an online translator, and the local server has no translator key (the token secret is empty), so the Complete app is an offline English-Spanish phrase book with 10 phrases (hello, good morning, thank you, please, goodbye, how are you, where is the bathroom, help, water, food). It runs with no network and no keys. Spanish text keeps its accents in the `.scm` and `.bky` files.
- [x] Blocks (59 blocks, unique ids): `Screen1.Initialize` writes the 10 phrase pairs into TinyDB with `StoreValue` and sets the first message; `TranslateButton.Click` rejects an empty box, looks up the typed phrase with `TinyDB1.GetValue(phrase, "")`, shows the Spanish text in the result label, or shows a help message and alert when the phrase is not in the book; `ClearButton.Click` clears the box and resets the message.
- [x] Metadata: category `Language`, level `Beginner`, 20 minutes, tags `translation` and `language`, languages `en` and `es`, backend `TinyDB`, components `Button`, `Label`, `Notifier`, `TextBox`, `TinyDB`, `variant` `Complete`, and relative screenshot/thumbnail links to `../TranslateApp/`.
- [x] Checks run: `python mcp/appinventor_mcp.py --root <extracted templates> --check-templates` checked 19 templates, 0 failures; `TranslateApp` and `TranslateAppComplete` both report `ok: true` and no issues; the `.bky` parses as XML with 59 blocks and 59 unique ids, 3 events, and the Spanish accents read back correctly; `git apply --check` on patch 66 (pass).
- [x] Added `TranslateAppComplete` to the local WAR (19 template folders) and rebuilt the release zip (406.5 MB, 2,202 files). Fresh extraction test of the final zip: `AppInventor-NEXT.exe --check` exit 0, HTTP 200, PostgreSQL stopped cleanly; the WAR in the extracted zip has `TranslateAppComplete`. Built `AppInventor-NEXT-v0.1.7-patches.zip` (66 patches). Pushed commits and published release `v0.1.7` with the 4 assets; added a note to `v0.1.6` that points to `v0.1.7`.
- [ ] Not run: a live browser test of `TranslateAppComplete`, an APK build, or a phone screen check. The lookup needs the exact phrase text (no case folding or trimming). A real online translator can replace the phrase book later when the translator key is set.

### 114. BudgetTracker template (Phase 7 Pack B) and release v0.1.8
Patch: `patches/0067-template-budget-tracker.patch` (applies cleanly with `git apply --check` on an empty templates folder).
- [x] Added the first new template from the Phase 7 Pack B rollout list: `BudgetTracker` (Expense Tracker), a complete app that works today with no new components. Not a Starter/Complete pair.
- [x] Screen: title label, item text box ("What did you buy?"), amount text box ("Amount, for example 3.50"), Add expense button, expenses `ListView`, Total label, New budget button, `Notifier`, and a `TinyDB` with namespace `BudgetTracker`.
- [x] Blocks (84 blocks, unique ids): `Screen1.Initialize` loads the saved expenses list and total and shows them; `AddButton.Click` asks for item and amount, adds "item - amount" to the list, saves the list, adds the amount text to the total with `math_add` (number coercion), saves the total, updates the total label with `text_join`, clears both boxes, and shows a message; `ResetButton.Click` clears the list and total and saves them when there are expenses, or shows a message when the list is empty.
- [x] Authored with `tools/make_template.py` (`--variant Complete`), which wrote the folder and printed no validation failures. Created `screenshot.png` (720x1280, 48,746 bytes) and `thumbnail.png` (512x512, 11,948 bytes) with PIL and viewed both; they show the app screen and a simple money icon. No external or AI images were used.
- [x] Checks run: `python mcp/appinventor_mcp.py --root <extracted templates> --check-templates` checked 20 templates, 0 failures; `BudgetTracker` reports `ok: true` and no issues; the `.bky` parses as XML with 84 blocks and 84 unique ids and 3 events; `git apply --check` on patch 67 (pass).
- [x] Added `BudgetTracker` to the local WAR (20 template folders) and rebuilt the release zip (406.6 MB, 2,202 files). Fresh extraction test of the final zip: `AppInventor-NEXT.exe --check` exit 0, HTTP 200, PostgreSQL stopped cleanly; the WAR in the extracted zip has `BudgetTracker`. Built `AppInventor-NEXT-v0.1.8-patches.zip` (67 patches). Pushed commits and published release `v0.1.8` with the 4 assets; added a note to `v0.1.7` that points to `v0.1.8`.
- [ ] Not run: a live browser test of `BudgetTracker`, an APK build, or a phone screen check. Typing a non-number in the amount box is not checked (`math_add` will treat it as 0 or error); a number check should be added with the Text helpers from Phase 3.

### 115. Find the source tree again, sync template patches, full component tests
- [x] Found the upstream source tree at `C:\Users\aottw\Downloads\appinventor-sources-master\appinventor-sources-master` (the `appinventor` folder is one level deeper than the path used in earlier checks). It has patches 1-60 applied and the templates folder held 14 templates (it had `SoundLibraryComplete` but not the four later Complete partners).
- [x] Applied `patches/0062`, `0063`, `0064`, `0065`, `0066`, and `0067` to the source tree with `git apply --check` and `git apply` (all clean). The source templates folder now has 20 templates, and `python mcp/appinventor_mcp.py --root <source>/appinventor --check-templates` reports 20 templates with no failures.
- [x] `ant` was not installed on this machine. Downloaded Apache Ant 1.10.15 (zip) to `%TEMP%\ant` and ran it from there. The Android SDK is at `C:\Users\aottw\AppData\Local\Android\Sdk`; the build uses the bundled `appinventor/lib/android/android-36/android.jar`.
- [x] Ran the full component tests: `%TEMP%\ant\apache-ant-1.10.15\bin\ant -Dskip.ios=true tests` in `appinventor\components`. Result: 62 test classes, 1292 tests, 16 failures, 71 errors, 0 skipped, `BUILD SUCCESSFUL`, 10 min 49 s. This completes the open item from section 103 (the earlier run timed out after 25 classes).
- [x] All failures and errors are Windows/JDK environment issues in 9 classes, none in the changed templates or MCP code: `DataFileTest`, `FileTest`, `FileReplTest`, `FileUtilTest` (Windows `file:///C:/` paths and `URI has an authority component`), `ReplFormTest` (`file://C:\...` URI authority), `GeoJSONUtilTest` and `MapTest` (same URI issue), `MediaUtilTest` (expects `/sdcard/`, gets `C:\sdcard\`), `ClockTest` (JDK 21 uses a narrow no-break space before AM/PM). Other 53 classes passed fully (for example all annotation, Yail, GeoJSON model, chart, and property tests). No regression check against an unpatched tree was run.
- [ ] Not done: full `ant` WAR build from the source tree, component test fixes for Windows paths, and Phase 10 runtime components (empty state, button loading state, skeleton loader, etc.).

### 116. Button `Loading` property (Phase 10 P1) and release v0.1.9
Patch: `patches/0068-button-loading-state.patch` (modifies `appinventor/components/src/com/google/appinventor/components/runtime/ButtonBase.java`; applies cleanly on a clean copy, and reverse-applies on the patched source tree).
- [x] Added a boolean `Loading` property to `ButtonBase` (so the `Button` component gets it, in the Behavior category; default `False`, so old projects do not change). Setter code: `loading = value; view.setEnabled(!value); view.setAlpha(value ? 0.5f : 1.0f);`. When `true`, the button is disabled and dimmed, so a second tap cannot start the same action again. Set it to `true` before a slow action and back to `false` in `GotText` or an error handler. Constructor calls `Loading(false)` to set the default.
- [ ] Not included: a spinning progress icon. The first version only disables and dims the button (no layout change, no new drawable). A spinner needs a compound-drawable or overlay design and is left as a follow-up.
- [x] Checks run: `%TEMP%\ant\apache-ant-1.10.15\bin\ant -Dskip.ios=true noplay` in the source tree: BUILD SUCCESSFUL (7 min 59 s). The generated `build/components/simple_components.json` lists `Loading` on `Button` with `editorType: boolean`, `defaultValue: False` (and not on CheckBox or Switch). `ant -Dskip.ios=true package`: BUILD SUCCESSFUL (22 s); the rebuilt `package/appinventor.war` (111,294,168 bytes) has `Loading` in `WEB-INF/classes/com/google/appinventor/simple_components.json` and 20 templates. `git apply --reverse --check` and forward `git apply --check` on patch 68 pass.
- [x] Replaced the WAR in `Downloads\AppInventor-NEXT-Local` with the rebuilt WAR, rebuilt the local Windows release zip (406.6 MB, 2,202 files), and ran `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.9-patches.zip` (68 patches). Updated README counts (68 patches, new `Loading` bullet). Pushed commits and published release `v0.1.9` with 4 assets; added a note to `v0.1.8` that points to `v0.1.9`.
- [ ] Not run: opening the editor in a browser and using `Loading` in a real app, building an APK, or checking the dimmed button on a phone or emulator. The full components test suite was not run again after this change (the build compiled the runtime, but no test exercises `Loading`).

### 117. EmptyStateView component (Phase 10 P1) and release v0.1.10
Patch: `patches/0069-empty-state-view.patch` (new runtime class, new designer mock class, one `BaseComponentFactory` registration line and import; forward `git apply --check` on a clean copy and reverse `git apply --reverse --check` on the source tree both pass).
- [x] Added a new visible component `EmptyStateView` in the User Interface palette (version 1, Android runtime class `components/src/com/google/appinventor/components/runtime/EmptyStateView.java`). It is a vertical `LinearLayout` with a built-in info icon, a bold title, a hint text, and an optional action button.
- [x] Blocks: `Show(title, message, buttonText)` (sets the texts and shows the view; an empty button text hides the button), `Hide()` (hides the view), and event `ActionClicked` (fires when the user taps the action button). Designer properties: `Title` (default "Nothing here yet"), `Message` (default "Add your first item to see it here."), `ButtonText` (default "Add"). Title and message colors follow the light or dark theme of the app.
- [x] Added the designer mock `MockEmptyStateView.java` (`appengine/src/com/google/appinventor/client/editor/simple/components/`) and registered it in `BaseComponentFactory.java`. The mock previews the title, hint, and button text in the Designer and updates when the properties change. It uses the existing `images.label()` icon and `android.R.drawable.ic_dialog_info` for the runtime icon (a new icon file was not added).
- [x] Checks run: `ant -Dskip.ios=true noplay` in the source tree: BUILD SUCCESSFUL (5 min 53 s). The generated `simple_components.json` has one `EmptyStateView` entry: category `USERINTERFACE`, version 1, properties `Title`, `Message`, `ButtonText` (all string with defaults) plus `Visible`, `Left`, `Top`, methods `Show` and `Hide`, event `ActionClicked`. `ant -Dskip.ios=true package`: BUILD SUCCESSFUL (22 s); rebuilt WAR is 111,360,744 bytes.
- [x] Replaced the WAR in `Downloads\AppInventor-NEXT-Local` and rebuilt the local Windows release zip (406.7 MB, 2,202 files). Zip check: WAR inside has `EmptyStateView`, `Button.Loading`, and 20 templates. `AppInventor-NEXT.exe --check` on the portable folder: exit 0 and HTTP 200. (A fresh-extraction check was not run this time because drive C: had under 1 GB free.) Built `AppInventor-NEXT-v0.1.10-patches.zip` (69 patches), updated README counts, pushed commits, and published release `v0.1.10`; added a note to `v0.1.9` that points to `v0.1.10`.
- [ ] Not run: opening the editor in a browser to see `EmptyStateView` in the palette and Designer preview, using its blocks in a real app, an APK build, or a phone or emulator screen check. The runtime `EmptyStateView` code was compiled by the build but no unit test covers it. The designer mock and button rendering were not viewed.

### 118. NetworkMonitor component (Phase 10 P1) and release v0.1.11
Patch: `patches/0070-network-monitor.patch` (new runtime class `components/src/com/google/appinventor/components/runtime/NetworkMonitor.java`; forward and reverse `git apply --check` both pass).
- [x] Added a new non-visible component `NetworkMonitor` in the Connectivity palette (version 1, Android min SDK 14). It uses `ConnectivityManager` and `ACCESS_NETWORK_STATE` (declared with `@UsesPermissions`).
- [x] Blocks: `IsOnline()` returns true when the phone has an internet connection (on Android 6+ it checks `NET_CAPABILITY_INTERNET` on the active network; on older versions it uses `getActiveNetworkInfo`). Events `Online` and `Offline` fire when the connection changes, only on a real change (`lastOnline` is tracked). Property `Enabled` (boolean, default `True`) turns the `NetworkCallback` registration on or off.
- [x] Implementation notes: uses `registerDefaultNetworkCallback` on Android 5.0+ (older versions have no callback and only `IsOnline()` works). The callback is removed on `onDestroy` and when `Enabled` is set to false. Callback events are moved to the UI thread with `form.runOnUiThread`. No visible banner was built: an app can show its own banner (or an `EmptyStateView`) in the `Offline` event and hide it in the `Online` event. Non-visible components already get the generic `MockNonVisibleComponent` in the Designer, so no new mock class or factory line was needed.
- [x] Checks run: `ant -Dskip.ios=true noplay` in the source tree: BUILD SUCCESSFUL (5 min 5 s; the GWT unit cache was deleted first to free 1 GB on drive C:). The generated `simple_components.json` has one `NetworkMonitor` entry: category `CONNECTIVITY`, nonVisible true, version 1, property `Enabled` (boolean, default `True`), method `IsOnline` (boolean), events `Offline` and `Online`. `ant -Dskip.ios=true package`: BUILD SUCCESSFUL (17 s); WAR is 111,395,931 bytes and has `NetworkMonitor`, `EmptyStateView`, `Button.Loading`, and 20 templates.
- [x] Replaced the WAR in `Downloads\AppInventor-NEXT-Local`, rebuilt the local Windows release zip (406.7 MB, 2,202 files), and checked it with Python `testzip()` (no bad entries) and the WAR descriptor (all three new components present). `AppInventor-NEXT.exe --check` on the portable folder: exit 0 and HTTP 200. (A fresh extraction was not run because drive C: still had under 1 GB free.) Built `AppInventor-NEXT-v0.1.11-patches.zip` (70 patches), updated README counts, pushed commits, and published release `v0.1.11`; added a note to `v0.1.10` that points to `v0.1.11`.
- [ ] Not run: opening the editor in a browser to see `NetworkMonitor` in the Connectivity palette, switching Wi-Fi or mobile data on a phone or emulator to see the `Online`/`Offline` events, an APK build, or any runtime test. The code compiled but its behavior on a device is untested. A visible offline banner and Snackbar with an action are still open.

### 119. SkeletonLoader component (Phase 10 P1) and release v0.1.12
Patch: `patches/0071-skeleton-loader.patch` (new runtime class `components/src/com/google/appinventor/components/runtime/SkeletonLoader.java`, new designer mock `appengine/src/com/google/appinventor/client/editor/simple/components/MockSkeletonLoader.java`, two lines in `BaseComponentFactory.java`; forward `git apply --check` on the pre-patch state and reverse `--check` on the source tree both pass).
- [x] Added a new visible component `SkeletonLoader` in the User Interface palette (version 1). The view is a vertical `LinearLayout` of rows. Each row has one rounded placeholder and 1 to 6 rounded bars with different lengths. When `Animated` is true, the placeholders pulse with a `ValueAnimator` (alpha 1.0 to 0.4, 700 ms, reverse, infinite). This is a pulse, not a moving gradient shimmer. The animation stops in `Hide()` and in `onDestroy()`.
- [x] Blocks: `Show()`, `Hide()`, `SetRows(rows)`, `SetLines(lines)`. Properties: `Rows` (default 3, limit 1 to 20), `Lines` (default 2, limit 1 to 6), `Animated` (default `True`), `BaseColor` (default `&HFFE0E0E0`), `CornerRadius` (default 8 px). No events.
- [x] Added the designer mock `MockSkeletonLoader.java` and registered it in `BaseComponentFactory.java`. The mock draws HTML gray bars and updates when `Rows` or `Lines` change. No new icon file was added (it uses `images.label.png`). No helper block (`Web.GetTextWithSkeleton`) was added.
- [x] Checks run: the first `ant -Dskip.ios=true noplay` failed with `cannot find symbol` because the class used `form`, which `AndroidViewComponent` does not have. Changed it to `container.$form().registerForOnDestroy(this)`. The rebuild succeeded: `ant -Dskip.ios=true noplay` BUILD SUCCESSFUL (4 min 49 s). The generated `simple_components.json` has one `SkeletonLoader` entry: visible, version 1, properties `Rows`, `Lines`, `Animated`, `BaseColor`, `CornerRadius`, methods `Hide`, `SetLines`, `SetRows`, `Show`, no events. `ant -Dskip.ios=true package`: BUILD SUCCESSFUL. The WAR (111,481,278 bytes) has `MockSkeletonLoader.class`, and its descriptor lists `SkeletonLoader`, `EmptyStateView`, and `NetworkMonitor`.
- [x] Replaced the WAR in `Downloads\AppInventor-NEXT-Local` and rebuilt the local Windows release zip (406.8 MB, 2,202 files). Zip check: `testzip()` is clean, and the WAR inside the zip has `SkeletonLoader`, `EmptyStateView`, and `NetworkMonitor`. `AppInventor-NEXT.exe --check` on the portable folder: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.12-patches.zip` (71 patches), updated README counts, pushed commits, and published release `v0.1.12`; added a note to `v0.1.11` that points to `v0.1.12`.
- [ ] Not run: opening the editor in a browser to see `SkeletonLoader` in the palette and its Designer preview, using its blocks in a real app, an APK build, or a phone/emulator screen check. The pulse animation was compiled but was not seen on a device. A fresh-extraction check was not run.

### 120. Pull-to-refresh on ListView (Phase 10 P1) and release v0.1.13
Patch: `patches/0072-listview-pull-to-refresh.patch` (modifies `components/src/com/google/appinventor/components/runtime/ListView.java`; forward `git apply --check` on the pre-patch state and reverse `--check` on the source tree both pass).
- [x] Added a `PullToRefresh` boolean property to `ListView` (default `False`, Behavior category). When it is true, the list is wrapped in an AndroidX `SwipeRefreshLayout` (the bundled `swiperefreshlayout-1.0.0` jar and aar are added to `@UsesLibraries`). When the user pulls down at the top of the list, the spinner shows and the `RefreshRequested` event fires. The `StopRefresh()` block hides the spinner. `PullToRefresh` can also be set to false again to remove the wrapper and restore the old view tree.
- [x] Name choice: the event is `RefreshRequested`, not `Refresh`, because `ListView` already has a deprecated `Refresh()` block that reloads the adapter. No name clash.
- [x] Default behavior is unchanged. When `PullToRefresh` is false, the view tree is the same as before (search box and list layout directly in the root layout), so old projects and the existing `ListViewTest` filter test (which reads child 1 of the root layout) are not affected.
- [x] Checks run: `ant -Dskip.ios=true noplay`: BUILD SUCCESSFUL. The generated `simple_components.json` has `PullToRefresh` (boolean, default `False`) on `ListView`, method `StopRefresh` (plus the old `Refresh`), and event `RefreshRequested`. `simple_components_build_info.json` lists `swiperefreshlayout.jar` and `swiperefreshlayout.aar` for `ListView`, and both files exist in the build deps folder. `ant -Dskip.ios=true package`: BUILD SUCCESSFUL; WAR is 111,506,208 bytes and its descriptor has `PullToRefresh`, `RefreshRequested`, `StopRefresh`, plus `SkeletonLoader`, `EmptyStateView`, and `NetworkMonitor`.
- [x] Replaced the WAR in `Downloads\AppInventor-NEXT-Local` and rebuilt the local Windows release zip (406.8 MB, 2,202 files). `testzip()` is clean, and the WAR inside it has the new ListView blocks. `AppInventor-NEXT.exe --check` on the portable folder: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.13-patches.zip` (72 patches), updated README counts, pushed commits, and published release `v0.1.13`; added a note to `v0.1.12` that points to `v0.1.13`.
- [ ] Not run: pulling the list on a phone or emulator, seeing the spinner, an APK build with `swiperefreshlayout` in the APK, or the existing component test suite after this change. A fresh-extraction check was not run.

### 121. Snackbar with action on Notifier (Phase 10 P1) and release v0.1.14
Patch: `patches/0073-notifier-snackbar.patch` (modifies `components/src/com/google/appinventor/components/runtime/Notifier.java`; forward `git apply --check` on the pre-patch state and reverse `--check` on the source tree both pass).
- [x] Added `ShowSnackbar(text, actionText)` to `Notifier`. It shows a dark rounded bar at the bottom of the screen, above the app content. The bar has the message text and, when `actionText` is not empty, a light blue bold action button. The bar hides by itself after 4000 ms. A new snackbar hides the one before it.
- [x] Added the `SnackbarActionClicked` event. It fires when the user taps the action button, then the bar hides. A typical use is Undo: delete the item, show the snackbar, and restore the item in `SnackbarActionClicked`.
- [x] No Material library was added. The bar is a `LinearLayout` added to the activity content view (`android.R.id.content`) with a `GradientDrawable` background. It only appears when an app calls `ShowSnackbar`, so existing apps are not changed.
- [x] Checks run: `ant -Dskip.ios=true noplay`: BUILD SUCCESSFUL (5 min 9 s). The generated `simple_components.json` has `ShowSnackbar(text, actionText)` in the `Notifier` methods and `SnackbarActionClicked` in its events; `ShowAlert` is still there. `ant -Dskip.ios=true package`: BUILD SUCCESSFUL; WAR is 111,532,412 bytes and its descriptor has the new block and event, plus `ListView.PullToRefresh`, `SkeletonLoader`, `EmptyStateView`, and `NetworkMonitor`.
- [x] Replaced the WAR in `Downloads\AppInventor-NEXT-Local` and rebuilt the local Windows release zip (406.8 MB, 2,202 files). `testzip()` is clean and the WAR inside it has `ShowSnackbar` and `SnackbarActionClicked`. `AppInventor-NEXT.exe --check` on the portable folder: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.14-patches.zip` (73 patches), updated README counts, pushed commits, and published release `v0.1.14`; added a note to `v0.1.13` that points to `v0.1.14`.
- [ ] Not run: showing the bar in the Companion or in a built APK, tapping the action button, seeing the 4 second auto-hide, the component test suite, or a fresh-extraction check. The bar was compiled but its look and behavior on a device are untested. The bar position does not move up when the soft keyboard is open.

### 122. OfflineBanner visible component (Phase 10 P1) and release v0.1.15
Patch: `patches/0074-offline-banner.patch` (new runtime class `components/src/com/google/appinventor/components/runtime/OfflineBanner.java`, new designer mock `appengine/src/com/google/appinventor/client/editor/simple/components/MockOfflineBanner.java`, two lines in `BaseComponentFactory.java`; forward `git apply --check` on the pre-patch state and reverse `--check` on the source tree both pass).
- [x] Added a new visible component `OfflineBanner` in the Connectivity palette (version 1, Android min SDK 14). It is a `LinearLayout` with a bold centered `TextView`. It watches the connection with `ConnectivityManager` and `ACCESS_NETWORK_STATE` (like `NetworkMonitor`). When the phone has no internet connection it shows itself, and when the connection comes back it hides.
- [x] Properties: `Text` (default "No internet connection"), `BackgroundColor` (default `&HFFC62828`, red), `TextColor` (default `&HFFFFFFFF`, white), `Enabled` (default `True`; when false the banner hides and stops watching). Blocks: `IsOffline()` returns true when there is no connection, and `Check()` reads the state now and shows or hides the banner (useful on Android older than 5.0, which has no network callback). No events: use `NetworkMonitor` for `Online` and `Offline` events.
- [x] Added the designer mock `MockOfflineBanner.java` (HTML gray/red bar with the text and colors) and registered it in `BaseComponentFactory.java`. Icon is the existing `images/phoneip.png` (`images.phonestatusComponent()`).
- [x] Checks run: `ant -Dskip.ios=true noplay`: BUILD SUCCESSFUL (5 min 24 s). The generated `simple_components.json` has one `OfflineBanner` entry: category `CONNECTIVITY`, visible, version 1, properties `Text`, `BackgroundColor`, `TextColor`, `Enabled`, methods `Check` and `IsOffline`, no events. `ant -Dskip.ios=true package`: BUILD SUCCESSFUL; WAR is 111,579,699 bytes, `MockOfflineBanner.class` is inside, and the WAR descriptor has `OfflineBanner`, `Notifier.ShowSnackbar`, `ListView.PullToRefresh`, and `SkeletonLoader`.
- [x] Replaced the WAR in `Downloads\AppInventor-NEXT-Local` and rebuilt the local Windows release zip (406.9 MB, 2,202 files). `testzip()` is clean and the WAR inside it has `OfflineBanner` and `Notifier.ShowSnackbar`. `AppInventor-NEXT.exe --check` on the portable folder: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.15-patches.zip` (74 patches), updated README counts, pushed commits, and published release `v0.1.15`; added a note to `v0.1.14` that points to `v0.1.15`.
- [ ] Not run: opening the editor to see `OfflineBanner` in the palette and its Designer preview, switching airplane mode on a phone to see the banner show and hide, an APK build, the component test suite, or a fresh-extraction check. The show/hide logic was compiled but not seen on a device.

### 123. Splash component (Phase 10 P1) and release v0.1.16
Patch: `patches/0075-splash-screen.patch` (new runtime class `components/src/com/google/appinventor/components/runtime/Splash.java`; forward `git apply --check` on an empty tree and reverse `--check` on the source tree both pass).
- [x] Added a new non-visible component `Splash` in the User Interface palette (version 1). It is a full screen `FrameLayout` added to the activity content view (`android.R.id.content`). It shows a centered logo (an asset image, or the app icon when the logo name is empty), the app name below it, with black or white text chosen from the background brightness, and a background color. The overlay blocks taps.
- [x] Blocks: `Show(logoAsset, backgroundColor, minimumMillis, keepUntilReady)` and `Done()`. When `keepUntilReady` is false, the splash hides by itself after `minimumMillis`; when it is true, it stays until the app calls `Done`. `Done` hides the splash at any time, even before `minimumMillis`. Calling `Show` again replaces the old splash. The splash is removed on `onDestroy`. No events, no properties, no new library.
- [x] Not included: Android 12+ `SplashScreen` API theme support (the system launch splash still uses the existing app theme), a fade-out animation, a designer preview, and blocking the Back button while the splash shows. The splash does not change the manifest or themes.
- [x] Checks run: `ant -Dskip.ios=true noplay`: BUILD SUCCESSFUL (6 min 48 s). The generated `simple_components.json` has one `Splash` entry: category `USERINTERFACE`, nonVisible true, version 1, methods `Show(logoAsset: text, backgroundColor: number, minimumMillis: number, keepUntilReady: boolean)` and `Done()`, no events. `ant -Dskip.ios=true package`: BUILD SUCCESSFUL; WAR is 111,614,242 bytes and its descriptor has `Splash`, `OfflineBanner`, `Notifier.ShowSnackbar`, `ListView.PullToRefresh`, and `SkeletonLoader`.
- [x] Replaced the WAR in `Downloads\AppInventor-NEXT-Local` and rebuilt the local Windows release zip (406.9 MB, 2,202 files). `testzip()` is clean and the WAR inside it has `Splash` and `OfflineBanner`. `AppInventor-NEXT.exe --check` on the portable folder: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.16-patches.zip` (75 patches), updated README counts, pushed commits, and published release `v0.1.16`; added a note to `v0.1.15` that points to `v0.1.16`.
- [ ] Not run: showing the splash in the Companion or in a built APK, an asset logo, the auto-hide timer, `Done` from a slow `Web` callback, the component test suite, or a fresh-extraction check. The show and hide code was compiled but not seen on a device.

### 124. Android 12+ splash theme, monochrome icon, icon background color (Phase 10 B / Phase 4) and release v0.1.17
Patch: `patches/0076-splash-theme-monochrome-icon.patch` (modifies `buildserver/src/com/google/appinventor/buildserver/tasks/android/XmlConfig.java` and `.../PrepareAppIcon.java`; forward `git apply --check` on the pre-patch state and reverse `--check` on the source tree both pass).
- [x] Android 12+ system splash: `XmlConfig` now also generates a `values-v31` style folder (`standardStyleVersions` has `"-v31"`). In that version the `AppTheme` style gets two extra items: `android:windowSplashScreenBackground` = `@color/colorPrimary` and `android:windowSplashScreenAnimatedIcon` = `@mipmap/ic_launcher_foreground`. The launcher activity already uses `@style/AppTheme`, so on Android 12+ the system shows the launch splash with the app primary color and the launcher icon. No `postSplashScreenTheme` or compat library is needed because the same theme continues after the splash.
- [x] Android 13+ themed icon: `PrepareAppIcon` now writes `ic_launcher_monochrome.png` in each mipmap folder. It is made from the foreground icon as a silhouette (pixels with alpha > 32 become solid black, others transparent). `XmlConfig.writeLauncher` adds `<monochrome android:drawable="@mipmap/ic_launcher_monochrome" />` to `ic_launcher.xml` and `ic_launcher_round.xml`. The system tints this layer, so a full square opaque icon gives a solid square shape.
- [x] Adaptive icon background color: `writeLauncherBackground` now uses the project's `PrimaryColor` (via `cleanColor`) instead of hard-coded `#ffffff`. Note: this changes the icon ring color of all built apps to the app primary color.
- [x] Checks run: `ant -Dskip.ios=true noplay` and `ant -Dskip.ios=true package`: BUILD SUCCESSFUL. The compiled `XmlConfig.class` and `PrepareAppIcon.class` in `buildserver/build/classes` contain the new strings (`windowSplashScreenBackground`, `ic_launcher_monochrome`, `produceMonochromeImageIcon`). The new `build/run/lib/BuildServer.jar` has them too. Unlike earlier releases, this release also replaces `appinventor/buildserver/BuildServer.jar` in the portable folder (previous ones only replaced the WAR). `appinventor.war` is 111,614,242 bytes with `Splash`, `OfflineBanner`, and the other new components.
- [x] Replaced the WAR and `BuildServer.jar` in `Downloads\AppInventor-NEXT-Local`, rebuilt the local Windows release zip (407.0 MB, 2,202 files), and checked it: `testzip()` is clean, `BuildServer.jar` inside the zip has the new splash and monochrome classes, and the WAR inside has `Splash` and `OfflineBanner`. `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.17-patches.zip` (76 patches), updated README counts, pushed commits, and published release `v0.1.17`; added a note to `v0.1.16` that points to `v0.1.17`.
- [x] Real APK build (2026-12-31): built `appinventor/PlayerApp/appdata.aia` (HelloPurr) with the new `buildserver/build/run/lib` classpath and the portable JRE: `java -cp ".../build/run/lib/*" com.google.appinventor.buildserver.Main --inputZipFile appdata.aia --userName test --outputDir ... --dexCacheDir ... --ext apk`. Exit 0, signed `HelloPurr.apk` (3,991,752 bytes). `XmlConfig`, `PrepareAppIcon`, `MergeResources`, `RunAapt`, `RunD8`, `RunZipAlign`, and `RunApkSigner` all succeeded. `aapt2 dump resources` on the APK shows `style/AppTheme` with a `(v31)` block: `windowSplashScreenBackground` (0x0101062c) = `@color/colorPrimary` and `windowSplashScreenAnimatedIcon` (0x0101062d) = `@mipmap/ic_launcher_foreground`. `aapt2 dump xmltree` on `res/mipmap-anydpi-v26/ic_launcher.xml` shows `<monochrome>` = `@mipmap/ic_launcher_monochrome`, and the APK has `ic_launcher_monochrome.png` in all 5 densities (mdpi to xxxhdpi). `color/ic_launcher_background` is `#ff3f51b5`, the project PrimaryColor (not `#ffffff`).
- [ ] Not run: the APK was not installed on an Android 12 or 13 device, so the splash and themed icon were not seen on screen. Buildserver tests were not run and a fresh-extraction check was not run.

### 125. Status and navigation bar colors in the theme (Phase 10 B / Phase 4) and release v0.1.18
Patch: `patches/0077-theme-bar-colors.patch` (modifies `buildserver/src/com/google/appinventor/buildserver/tasks/android/XmlConfig.java`; forward `git apply --check` on the pre-patch state and reverse `--check` on the source tree both pass).
- [x] `values-v21/styles.xml`: the `AppTheme` style now sets `android:statusBarColor` = `@color/colorPrimaryDark` and `android:navigationBarColor` = `@color/colorPrimaryDark`. Built apps get bars that match the app colors on Android 5.0+ instead of the default black navigation bar. The change applies to all themes, including Classic.
- [x] `values-v23/styles.xml`: `AppTheme` now sets `android:windowLightStatusBar` to `true` when `PrimaryColorDark` is light (relative luminance > 0.6) and `false` otherwise. New helper `XmlConfig.isLightColor(String)` parses `#RRGGBB`. This gives dark status bar icons on light bars and white icons on dark bars.
- [x] Checks run: `ant -Dskip.ios=true noplay` (buildserver recompiled 2 source files and `BuildServer.jar` was rebuilt, 110,547,360 bytes) and `ant -Dskip.ios=true package`: BUILD SUCCESSFUL. Real APK builds with the new buildserver: HelloPurr (`appinventor/PlayerApp/appdata.aia`) exit 0, signed APK 3,991,752 bytes; `aapt2 dump resources` shows `AppTheme` `(v21)` with `statusBarColor` (0x01010451) and `navigationBarColor` (0x01010452) both `@color/colorPrimaryDark`, and `(v23)` `windowLightStatusBar` (0x010104e0) = `false` for `#303F9F`. A copy of the project with `color.primary.dark=&HFFFFEB3B` also built (exit 0) and its APK shows `windowLightStatusBar` = `true`. The v31 splash items and monochrome icon from patch 0076 are still present in both APKs.
- [x] Replaced the WAR (111,614,242 bytes) and `BuildServer.jar` in `Downloads\AppInventor-NEXT-Local`; rebuilt the release zip (407.0 MB, 2,202 files, `testzip()` clean, `BuildServer.jar` inside has the new strings); `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.18-patches.zip` (77 patches), updated README counts, pushed, and published release `v0.1.18`; added a note to `v0.1.17`.
- [ ] Not run: the APK was not installed on a device, so bar colors and status bar icon color were not seen on screen. Buildserver tests were not run and a fresh-extraction check was not run.

### 126. Onboarding component (Phase 10 B) and release v0.1.19
Patch: `patches/0078-onboarding-component.patch` (adds `components/src/com/google/appinventor/components/runtime/Onboarding.java`; forward `git apply --check` on a tree without the file and reverse `--check` on the source tree both pass).
- [x] New non-visible `Onboarding` component (User Interface palette). Blocks: `Show(pages)`, `ShowOnce(pages)`, `HasFinished()`, `Reset()`. Event: `Finished`. Property: `Remember` (boolean, default `True`). Each page is a list of title, text, and image asset name, or a dictionary with keys `Title`, `Text`, `Image`; the image is optional. `Show` adds a full screen white overlay with an image, a bold title, a text, a `1 / 3` indicator, a Skip button (hidden on the last page), and a Next button that says "Get started" on the last page. Images load through `MediaUtil.getDrawable`. When the user taps Skip or Get started, the overlay is removed; when `Remember` is true, `SharedPreferences` `AppInventorOnboarding` key `finished` is set; then `Finished` fires. `ShowOnce` shows the pages only when `HasFinished()` is false. The component is removed on `onDestroy`.
- [x] Component metadata is generated by the component processor during `ant noplay`: `build/components/simple_components.json` has `Onboarding` with methods `HasFinished`, `Reset`, `Show`, `ShowOnce`, event `Finished`, property/block property `Remember`. `ComponentInfoTranslations.java` has `Onboarding`, `AndroidRuntime.jar` has `Onboarding.class`, `BuildServer.jar` has `Onboarding.class` in `files/AndroidRuntime.jar` and the `Onboarding` entry in `files/simple_components.json`, and the WAR has the updated `simple_components.json`.
- [x] Checks run: `ant -Dskip.ios=true noplay` and `ant -Dskip.ios=true package`: BUILD SUCCESSFUL. (The first `noplay` run was cut off by the command time limit during the GWT compile step; the second run finished with exit 0.) Real APK build with the new build server: HelloPurr (`appinventor/PlayerApp/appdata.aia`) exit 0, signed APK 3,991,752 bytes, `RunD8` succeeded, so the new `AndroidRuntime.jar` with `Onboarding` dexes without errors.
- [x] Replaced the WAR (111,699,653 bytes) and `BuildServer.jar` (110,557,211 bytes) in `Downloads\AppInventor-NEXT-Local`; rebuilt the release zip (407.0 MB, 2,202 files, `testzip()` clean, `BuildServer.jar` inside has `Onboarding.class` and the descriptor entry); `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.19-patches.zip` (78 patches), updated README counts, pushed, and published release `v0.1.19`; added a note to `v0.1.18`.
- [ ] Not run: the onboarding overlay was not opened in an app or on a device, and the blocks were not tried in the editor's Blocks editor. Component tests were not run and a fresh-extraction check was not run.

### 127. Android platform check (January 2027) and 16 KB page alignment (Phase 5 section 16) and release v0.1.20
Sources: Android 17 release (API 37, 16 Jun 2026, https://developer.android.com/about/versions/17), Google Play target API rule (https://support.google.com/googleplay/android-developer/answer/11926878, https://developer.android.com/google/play/requirements/target-sdk), edge-to-edge on Android 15/16 (https://developer.android.com/about/versions/15/behavior-changes-15#edge-to-edge, https://developer.android.com/about/versions/16/behavior-changes-16#edge-to-edge), splash screen docs (https://developer.android.com/develop/ui/views/launch/splash-screen), adaptive icon docs (https://developer.android.com/develop/ui/views/launch/icon_design_adaptive), 16 KB page size guide (https://developer.android.com/guide/practices/page-sizes).
- [x] Target SDK: `YaVersion.TARGET_SDK_VERSION = 36` and `CreateManifest` writes `android:targetSdkVersion` from it. This meets the Google Play rule in force since 31 Aug 2026 (new apps and updates must target Android 16, API 36, for phones and tablets). Android 17 (API 37) is out (16 Jun 2026). Play has not published a 2027 target API requirement on its help page; the policy text says within one year of the latest major Android release, so an API 37 requirement can be expected around Aug 2027 (inference, not published). When it comes, check Android 17 behavior changes for target 37: large-screen orientation/resizability constraints always ignored, `ACCESS_LOCAL_NETWORK` runtime permission mandatory, `static final` fields unmodifiable, background audio restrictions.
- [x] Theme bar colors (patch 0077) on Android 15+: for apps targeting 35/36, `android:statusBarColor` is deprecated and has no effect on Android 15+. `android:navigationBarColor` has no effect on gesture navigation but still colors the 3-button navigation bar (at 80% opacity). `android:windowLightStatusBar` still selects dark or light status bar icons. So patch 0077 colors show on Android 5-14 and on 3-button navigation on 15+, and cause no errors on Android 15/16/17. No code change needed.
- [x] Splash theme (patch 0076): `windowSplashScreenBackground` needs one opaque color; ours is `@color/colorPrimary`. `windowSplashScreenAnimatedIcon` needs a drawable; using the adaptive icon foreground (`@mipmap/ic_launcher_foreground`) with a solid background color is the documented safe pattern. `postSplashScreenTheme` is needed only with the AndroidX `Theme.SplashScreen` theme; we set the platform attributes in the normal activity theme, so none is needed. No Android 13-17 splash attribute change found.
- [x] Monochrome icon (patch 0076): matches the Android 13 spec (`<monochrome>` in `<adaptive-icon>`, alpha-only silhouette tinted by the system). Android 16 QPR2 (Dec 2025) auto-themes icons that have no layer; we supply one. No change needed.
- [x] 16 KB page size: the bundled WebRTC libraries (`lib/webrtc/arm64-v8a`, `armeabi-v7a`, `x86_64` `libjingle_peerconnection_so.so`) have all ELF LOAD segments aligned to `0x10000` (64 KB), so the ELF side already meets the 16 KB rule. But `RunZipAlign` only ran `zipalign -f 4`, which aligns uncompressed `.so` entries to 4 bytes. The Google Play 16 KB guide says apps with native code that do not support 16 KB page sizes cannot release updates from 1 Feb 2027. Patch 0079 changes the command to `zipalign -f -P 16 4`. The bundled zipalign binaries for Windows, Linux, and macOS all support `-P` (the help text lists it; all three contain `pagesize_kb`).
- [x] Checks run: patch `patches/0079-zipalign-16k-pages.patch` (forward `git apply --check` on the pre-patch state and reverse `--check` on the source tree pass). With the bundled zipalign, a test zip with an uncompressed `lib/arm64-v8a/libtest.so` (offset 1049 before) moved to a 16384-byte boundary with `-f -P 16 4` and passed `zipalign -c -P 16 -v 4` ("16384 lib/arm64-v8a/libtest.so (OK)", "Verification succesful"). `ant noplay` and `ant package`: BUILD SUCCESSFUL. Real APK build of HelloPurr with the new build server: exit 0, signed APK 3,991,752 bytes; `RunZipAlign` succeeded and `zipalign -c -P 16 -v 4 HelloPurr.apk` returned "Verification succesful" (exit 0). `RunZipAlign.class` in `BuildServer.jar` has `-P`.
- [x] Replaced the WAR (111,699,653 bytes) and `BuildServer.jar` (110,557,240 bytes) in `Downloads\AppInventor-NEXT-Local`; rebuilt the release zip (407.0 MB, 2,202 files, `testzip()` clean, `RunZipAlign` in `BuildServer.jar` has `-P`); `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.20-patches.zip` (79 patches), updated README counts, pushed, and published release `v0.1.20`; added a note to `v0.1.19`.
- [ ] Not done: no APK with native libraries (WebRTC) was built, so the 16 KB zip alignment was checked on a test zip and on a no-native APK, not on a real WebRTC APK. App bundles (AAB) use bundletool and were not checked. Bar colors, splash, and icons were not viewed on a device. The target was not raised to API 37 (no requirement yet).

### 128. SecureStorage component (Phase 6 section 21 P1 / Phase 10 C) and release v0.1.21
Patch: `patches/0080-secure-storage-component.patch` (adds `components/src/com/google/appinventor/components/runtime/SecureStorage.java`; forward `git apply --check` on a tree without the file and reverse `--check` on the source tree both pass).
- [x] New non-visible `SecureStorage` component (Storage palette). Blocks: `Save(key, value)`, `Get(key, defaultValue)`, `HasKey(key)`, `Remove(key)`, `Clear()`, `Keys()`. No properties or events.
- [x] Encryption: on Android 6.0 (API 23) and newer, `Save` encrypts the value with AES-256-GCM (`AES/GCM/NoPadding`, 128-bit tag, random 12-byte IV per value) using an AES key with alias `AppInventorSecureStorageKey` kept in the Android Keystore (`KeyGenParameterSpec`, purposes encrypt/decrypt, no user-authentication requirement). The stored text is `enc1:<Base64 IV>:<Base64 ciphertext>` in the private `SharedPreferences` file `AppInventorSecureStorage`. When encryption or key creation fails, the value is not saved (no plain-text fallback on API 23+). `Get` returns `defaultValue` when the key is missing or decryption fails. On Android older than 6.0 the Android Keystore cannot make AES keys, so the value is saved as `plain:<value>` without encryption; `Get` reads both formats.
- [x] The component processor generated the descriptor during `ant noplay`: `SecureStorage` with methods `Clear`, `Get`, `HasKey`, `Keys`, `Remove`, `Save`, category `Storage`, `nonVisible=true`. `SecureStorage.class` is in `AndroidRuntime.jar` and in `BuildServer.jar` (`files/AndroidRuntime.jar`); the descriptor is in `BuildServer.jar` and the WAR; `ComponentInfoTranslations.java` has `SecureStorage`.
- [x] Checks run: `ant -Dskip.ios=true noplay` (5 min 18 s) and `ant -Dskip.ios=true package`: BUILD SUCCESSFUL. Real APK build with the new build server: HelloPurr exit 0, signed APK 3,995,848 bytes, `RunD8` succeeded, so the new runtime jar with `SecureStorage` dexes without errors.
- [x] Replaced the WAR (111,749,552 bytes) and `BuildServer.jar` (110,562,132 bytes) in `Downloads\AppInventor-NEXT-Local`; rebuilt the release zip (407.1 MB, 2,202 files, `testzip()` clean, `BuildServer.jar` inside has `SecureStorage.class` and the descriptor entry); `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.21-patches.zip` (80 patches), updated README counts, pushed, and published release `v0.1.21`; added a note to `v0.1.20`.
- [ ] Not run: no value was saved or read on a device or emulator, so the Keystore encrypt and decrypt path was not executed. Component tests were not run and a fresh-extraction check was not run. Still open for the plan item: iOS Keychain, EncryptedSharedPreferences, and the security docs (never ship admin keys, Row Level Security, Firebase rules).

### 129. SQLite local database component (Phase 6 section 21 P1) and release v0.1.22
Patch: `patches/0081-sqlite-component.patch` (adds `components/src/com/google/appinventor/components/runtime/SQLite.java`; forward `git apply --check` on a tree without the file and reverse `--check` on the source tree both pass).
- [x] New non-visible `SQLite` component (Storage palette). Blocks: `Execute(sql, bindArgs)`, `Query(sql, bindArgs)`, `Close()`. Event: `ErrorOccurred(message)`. Property: `DatabaseName` (default `appinventor.db`; letters, digits, `.`, `-`, `_` only; an invalid name is ignored and logged). The database file is opened lazily with `Context.openOrCreateDatabase` in app-private storage and closed in `onDestroy`.
- [x] `Execute`: compiles the SQL with `SQLiteStatement`, binds typed values (`Integer`/`Long`/`Short`/`Byte` and `Boolean` as long, `Float`/`Double` as double, other values as text), calls `executeUpdateDelete()`, and returns the number of rows changed (0 for CREATE TABLE). `Query`: runs `rawQuery` with `bindArgs` as text and returns a list of `YailDictionary` rows keyed by column name; INTEGER becomes long, FLOAT becomes double, BLOB becomes Base64 text, NULL becomes empty text. Errors are caught, logged, and sent to `ErrorOccurred` (`Execute` returns 0, `Query` returns an empty list).
- [x] Descriptor: `SQLite` with methods `Close`, `Execute`, `Query`, event `ErrorOccurred`, property `DatabaseName`, category `Storage`, `nonVisible=true`. `SQLite.class` is in `AndroidRuntime.jar` and `BuildServer.jar`; the descriptor is in `BuildServer.jar` and the WAR; `ComponentInfoTranslations.java` has `SQLite`.
- [x] Checks run: `ant -Dskip.ios=true noplay` (4 min 21 s) and `ant -Dskip.ios=true package`: BUILD SUCCESSFUL. Real APK build: HelloPurr exit 0, signed APK 3,995,848 bytes, `RunD8` succeeded, so the runtime with `SQLite` dexes without errors.
- [x] Replaced the WAR (111,824,077 bytes) and `BuildServer.jar` (110,567,254 bytes) in `Downloads\AppInventor-NEXT-Local`; rebuilt the release zip (407.2 MB, 2,202 files, `testzip()` clean, `BuildServer.jar` inside has `SQLite.class` and the descriptor entry); `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.22-patches.zip` (81 patches), updated README counts, pushed, and published release `v0.1.22`; added a note to `v0.1.21`.
- [ ] Not run: no SQL statement was run on a device or emulator, so `Execute`, `Query`, and the database file were not tested at run time. Component tests were not run and a fresh-extraction check was not run.

### 130. Backend and sign-in security checklist docs (Phase 10 C)
- [x] Added `docs/SECURITY-CHECKLIST.md` (repository docs only; no upstream source tree change and no patch). It covers: what a user can read from an APK or `.aia`; secrets that must never be in the app (Supabase `service_role`, Firebase Admin JSON, Google client secret, AI keys); keys that are safe to ship (`anon` key with RLS, Firebase API key with rules, Google web client ID); server-side token checks for Google ID tokens, Firebase ID tokens, and Supabase sessions; RLS policies and Firebase rules with two-account tests; using `SecureStorage` for tokens and removing them on sign out; restricting API keys by package name/SHA-1 or referrer; and 7 checks before publishing (signed-out read, user B access, expired token, clear app data, unzip APK and `.aia` for secrets, proxy network check, Google test account).
- [x] No build or test run was needed because this change adds one Markdown file. CHECKLIST content was checked against the `SecureStorage` blocks from patch 0080 and the existing `Web` `RequestHeaders` behavior.
- [ ] Not checked: the doc was not reviewed by a second person, and the Google Sign-In, Firebase Auth, and Supabase component steps wait for those components.

### 131. Session helper component (Phase 10 C) and release v0.1.23
Patch: `patches/0082-session-component.patch` (adds `components/src/com/google/appinventor/components/runtime/Session.java`; forward `git apply --check` on a tree without the file and reverse `--check` on the source tree both pass).
- [x] New non-visible `Session` component (Storage palette) built on `SecureStorage` (patch 0080). Blocks: `SaveSession(token, userId)`, `Restore()`, `IsSignedIn()`, `GetToken()`, `GetUserId()`, `SignOut()`, `RequireLogin()`. Event: `SignedOut`. Properties: `TokenKey` (default `auth_token`), `UserKey` (default `auth_user`), `LoginScreen` (default `Login`).
- [x] Behavior: `SaveSession` stores the token and user ID in `SecureStorage` under the two keys. `IsSignedIn` returns true when the token is not empty; `Restore` returns the same value; `GetToken` and `GetUserId` return the saved text or empty text. `SignOut` removes both keys and fires `SignedOut`. `RequireLogin` returns false when a token exists or `LoginScreen` is empty; otherwise it posts `Form.switchForm(LoginScreen)` on a Handler and returns true. A missing screen shows the normal App Inventor screen-not-found error. The component stores the session locally only; it does not verify the token with a server.
- [x] Descriptor: `Session` with methods `GetToken`, `GetUserId`, `IsSignedIn`, `RequireLogin`, `Restore`, `SaveSession`, `SignOut`; event `SignedOut`; properties `LoginScreen`, `TokenKey`, `UserKey`; category `Storage`; `nonVisible=true`. `Session.class` is in `AndroidRuntime.jar` and `BuildServer.jar`; the descriptor is in `BuildServer.jar` and the WAR; `ComponentInfoTranslations.java` has `Session`.
- [x] Checks run: `ant -Dskip.ios=true noplay` (4 min 13 s) and `ant -Dskip.ios=true package`: BUILD SUCCESSFUL. Real APK build: HelloPurr exit 0, signed APK 3,999,944 bytes, `RunD8` succeeded, so the runtime with `Session` dexes without errors.
- [x] Replaced the WAR (111,923,273 bytes) and `BuildServer.jar` (110,571,550 bytes) in `Downloads\AppInventor-NEXT-Local`; rebuilt the release zip (407.3 MB, 2,202 files, `testzip()` clean, `BuildServer.jar` inside has `Session.class` and the descriptor entry); `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built `AppInventor-NEXT-v0.1.23-patches.zip` (82 patches), updated README counts, pushed, and published release `v0.1.23`; added a note to `v0.1.22`.
- [ ] Not run: `Session` and `SecureStorage` were not run on a device or emulator, so saving, restoring, signing out, and opening the login screen were not tested at run time. Component tests and a fresh-extraction check were not run. Still open: token refresh and expiry checks, iOS Keychain, and a server-side token check helper.

### 132. Web per-request headers and response headers event (Phase 6) and release v0.1.24
Patch: `patches/0083-web-headers.patch` (`components/src/com/google/appinventor/components/runtime/Web.java`; forward `git apply --check` on upstream `Web.java` plus patch 0005 passes and reverse `--check` on the source tree passes).
- [x] `GetWithHeaders(url, headers)` and `PostTextWithHeaders(url, text, headers)`: send one GET or POST (UTF-8 body) to the given URL with the given headers list (same `[name, value]` sublist format as `RequestHeaders`). The URL and headers apply only to that request; `Url`, `RequestHeaders`, and the other properties stay the same. The request uses the current `SaveResponse`, `ResponseFileName`, `Timeout`, `AllowCookies`, and response encoding. Fires `GotText`, or `GotFile` when `SaveResponse` is true.
- [x] `GotResponseHeaders(url, headers)` event: fires before `GotText` or `GotFile` for each response. The list has one `[name, value]` sublist for each header value; the HTTP status line is skipped.
- [x] Errors: a bad URL or bad headers list in the new methods fires the normal `Web` error events. A failed `GetWithHeaders` uses the "unable to get" message. Existing methods did not change; header capture now takes an optional URL and header list override.
- [x] Descriptor: `Web` has methods `GetWithHeaders` and `PostTextWithHeaders` and event `GotResponseHeaders`; `GotText` and the other methods are still present (23 methods). `Web.class` in `AndroidRuntime.jar` and in `BuildServer.jar` has all three names; the WAR descriptor has them.
- [x] Checks ran: `ant -Dskip.ios=true noplay` (4 min 16 s) and `package`: BUILD SUCCESSFUL. Real APK build: HelloPurr exit 0, signed APK 3,999,944 bytes, `RunD8` succeeded. WAR 111,975,094 bytes; `BuildServer.jar` 110,575,493 bytes; release zip 407.3 MB, 2,202 files, `testzip()` clean, the `Web.class` inside has the new methods; `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built the 83-patch zip, updated README counts, pushed, and published release `v0.1.24`; added a note to `v0.1.23`.
- [ ] Not run on a device or emulator: the new methods and event were not called at run time, so the request, the header list output, error cases, and the event order were not seen in an app. No automated test. Patch source note: the pre-edit `Web.java` was rebuilt from upstream `Web.java` plus patch 0005 (the file was not copied before editing); its line count (1,797) and the 7 diff hunks matched the edits.
- [ ] Still open in the `Web` upgrade: retries/backoff, timeout defaults, multipart upload, binary/base64 body helper, `Content-Type` defaults, OkHttp/HTTP2/WebSocket, and a status-only event.

### 133. Session expiry (Phase 10 C) and release v0.1.25
Patch: `patches/0084-session-expiry.patch` (`components/src/com/google/appinventor/components/runtime/Session.java`; forward `git apply --check` on the section 131 file and reverse `--check` on the source tree both pass).
- [x] New blocks: `SaveSessionFor(token, userId, lifetimeSeconds)` saves the session with an expiry time (`System.currentTimeMillis() + seconds * 1000`, seconds clamped to avoid overflow; a value of 0 or less means no expiry). `ExpiresAt()` returns the saved expiry in milliseconds since 1970, or 0 when there is no expiry. `IsExpired()` returns true when an expiry is set and has passed.
- [x] Changed behavior: the expiry is saved in `SecureStorage` under `<TokenKey>_expires` (default `auth_token_expires`). `IsSignedIn` and `Restore` return false when the session is expired. `GetToken` returns empty text when there is no token or the session is expired. `GetUserId` still returns the saved user ID. `SaveSession` removes any old expiry, so it creates a session that does not expire. `SignOut` removes the expiry value too.
- [x] This detects expiry only. It does not call a server to refresh the token. The app checks `IsExpired`, gets a new token, and calls `SaveSession` or `SaveSessionFor`. The checklist in `docs/SECURITY-CHECKLIST.md` mentions this.
- [x] Descriptor: `Session` has methods `ExpiresAt`, `GetToken`, `GetUserId`, `IsExpired`, `IsSignedIn`, `RequireLogin`, `Restore`, `SaveSession`, `SaveSessionFor`, `SignOut`; event `SignedOut`; properties `LoginScreen`, `TokenKey`, `UserKey`. `Session.class` in `BuildServer.jar` contains all three new method names.
- [x] Checks ran: `ant -Dskip.ios=true noplay` (4 min 13 s) and `package`: BUILD SUCCESSFUL. Real APK build: HelloPurr exit 0, signed APK 3,999,944 bytes, `RunD8` succeeded. WAR 112,023,083 bytes; `BuildServer.jar` 110,577,144 bytes; release zip 407.4 MB, 2,202 files, `testzip()` clean, inner `Session.class` has the new methods; `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built the 84-patch zip, updated README counts, pushed, and published release `v0.1.25`; added a note to `v0.1.24`.
- [ ] Not run on a device or emulator: expiry logic was compiled but not run, so the time check, `GetToken` returning empty text after expiry, and the `RequireLogin` redirect after expiry were not seen in an app. No automated test and no fresh-extraction check were run.

### 134. System notifications component (Phase 4) and release v0.1.26
Patch: `patches/0085-system-notification-component.patch` (adds `components/src/com/google/appinventor/components/runtime/SystemNotification.java`; forward `git apply --check` on a tree without the file and reverse `--check` on the source tree both pass).
- [x] New non-visible `SystemNotification` component (User Interface palette, `images/notifier.png` icon) using the bundled `androidx.core` `NotificationCompat` and the same permission pattern as `Texting` (`@UsesPermissions` for `android.permission.POST_NOTIFICATIONS`).
- [x] Blocks: `Show(title, message)` returns the notification ID (auto IDs start at 1000), `ShowWithId(id, title, message)` replaces a notification with the same ID, `Cancel(id)`, `CancelAll()`, `CanNotify()` returns true on Android 12 and older or when the permission is granted. Event: `PermissionDenied`. Properties: `ChannelId` (default `appinventor_default`), `ChannelName` (default `General`).
- [x] Behavior: on Android 8.0+ it creates a notification channel with `IMPORTANCE_DEFAULT` (a changed `ChannelName` does not rename an existing channel). On Android 13+ it asks for `POST_NOTIFICATIONS` on the first `Show`/`ShowWithId`; the notification appears after the user allows it, and `PermissionDenied` fires if the user denies it or the system throws `SecurityException`. Notifications use `android.R.drawable.ic_dialog_info` as the small icon, `BigTextStyle`, auto-cancel, and a tap `PendingIntent` for the app's launch intent (immutable, updated with the notification ID).
- [x] Descriptor: `SystemNotification` with methods `CanNotify`, `Cancel`, `CancelAll`, `Show`, `ShowWithId`; event `PermissionDenied`; properties `ChannelId`, `ChannelName`; category `User Interface`; `nonVisible=true`. Class is in `AndroidRuntime.jar` and `BuildServer.jar`; descriptor is in `BuildServer.jar` and the WAR; `ComponentInfoTranslations.java` has `SystemNotification`.
- [x] Checks ran: `ant -Dskip.ios=true noplay` (4 min 22 s) and `package`: BUILD SUCCESSFUL. Real APK build: HelloPurr exit 0, signed APK 4,004,040 bytes, `RunD8` succeeded. WAR 112,105,999 bytes; `BuildServer.jar` 110,583,086 bytes; release zip 407.5 MB, 2,202 files, `testzip()` clean, inner `BuildServer.jar` has `SystemNotification.class`; `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built the 85-patch zip, updated README counts, pushed, and published release `v0.1.26`; added a note to `v0.1.25`.
- [ ] Not verified: the notification itself was not shown on a device or emulator, so channels, permission prompt, `PermissionDenied`, tap-to-open, and cancel were not seen at run time. The manifest permission entry was not seen in a built APK either, because the test project (HelloPurr) does not use the component and the descriptor stores no permission field (same as `Texting`); the annotation uses the same mechanism. No automated test and no fresh-extraction check were run. Open: notification actions/buttons, reply actions, small icon choice, grouping, iOS version.

### 135. Web retries with growing waits (Phase 6) and release v0.1.27
Patch: `patches/0086-web-retries.patch` (`components/src/com/google/appinventor/components/runtime/Web.java`; forward `git apply --check` on the section 132 file and reverse `--check` on the source tree both pass; 8 hunks).
- [x] New properties: `MaxRetries` (default 0, no retries; values above 10 are limited to 10; a negative value throws an error) and `RetryDelayMs` (default 1000; values above 60000 are limited to 60000; a negative value throws an error).
- [x] Behavior: a request retries after a connection `IOException` or a `SocketTimeoutException`, up to `MaxRetries` extra attempts. Before retry N (1-based) it waits `RetryDelayMs * 2^(N-1)` milliseconds, limited to 60 seconds. An interrupt stops the retry and restores the interrupt flag. `TimedOut` and the request-timeout error fire only after the last attempt. `GotResponseHeaders`, `GotText`, and `GotFile` fire only from the attempt that gets a response. HTTP error codes such as 500 are responses, not errors, and are not retried. Retries apply to all `Web` request calls, including the header variants from section 132 and file uploads (the same data is sent again).
- [x] Default behavior is unchanged: `MaxRetries` is 0, so no request retries unless the app sets it. `MaxRetries` and `RetryDelayMs` are captured per request like the other `Web` properties.
- [x] Descriptor: `Web` has properties `MaxRetries` and `RetryDelayMs`; `GetWithHeaders` and the events `GotFile`, `GotResponseHeaders`, `GotText`, `TimedOut` are still present. `Web.class` in `BuildServer.jar` contains `MaxRetries`, `RetryDelayMs`, and `waitBeforeRetry`.
- [x] Checks ran: `ant -Dskip.ios=true noplay` (4 min 19 s) and `package`: BUILD SUCCESSFUL. Real APK build: HelloPurr exit 0, signed APK 4,008,136 bytes, `RunD8` succeeded. WAR 112,137,487 bytes; `BuildServer.jar` 110,584,387 bytes; release zip 407.5 MB, 2,202 files, `testzip()` clean, inner `Web.class` has the new properties; `AppInventor-NEXT.exe --check`: exit 0 and HTTP 200. Built the 86-patch zip, updated README counts, pushed, and published release `v0.1.27`; added a note to `v0.1.26`.
- [ ] Not run: the retry loop was not run on a device, emulator, or test server, so a real connection failure/timeout retry, the wait times, and the single final `TimedOut` event were not seen. No automated test and no fresh-extraction check were run.
- [ ] Still open in the `Web` upgrade: timeout defaults, multipart upload, binary/base64 body helper, `Content-Type` defaults, OkHttp/HTTP2/WebSocket, and a status-only event.

## Phase 10 - Ideas for proper apps: loading, splash, sign-in (backlog, from user request 2026-12-30)

Goal: list the small pieces that turn a demo into a proper app: loading placeholders, launch screens, and easy sign-in. These build on Phase 4 (UI), Phase 5 section 14-16 (auth, services), and Phase 6 section 21 (backend). They are ideas, not implemented yet.

### A. Loading and empty states (do first; works with current components)
- [x] **Skeleton loader component (shimmer).** (Patch 0071, section 119: `SkeletonLoader` component with Rows, Lines, Animated, BaseColor, CornerRadius, Show, Hide, SetRows, SetLines. The Web/CloudDB/Spreadsheet helper block was not added.) A view that shows gray placeholder bars and cards while data loads from `Web`, `CloudDB`, `Spreadsheet`, or `FirebaseDB`. Blocks: `Show`, `Hide`, `SetRows`, `SetLines`. Properties: `Rows`, `Lines`, `Animated`, `BaseColor`, `HighlightColor`, `CornerRadius`, `Placement` (covers a target arrangement or the whole screen). Use an Android `ValueAnimator` gradient shader on rounded drawables; no new library needed. Pair with a `Loading` state on `Web`/`CloudDB` calls: show skeleton before the request, hide it in `GotText` or on error. A beginner helper block `Web.GetTextWithSkeleton` can do both.
- [x] **Empty state view.** (Patch 0069, section 117: `EmptyStateView` component.) When a list is empty, show an icon, a short title, a one-line hint, and an optional action button ("Add your first task"). Blocks: `Show(title, message, buttonText)`, `Hide`, event `ActionClicked`. Replaces `Notifier.ShowAlert` popups for empty lists.
- [x] **Pull to refresh.** (Patch 0072, section 120: `ListView.PullToRefresh`, `RefreshRequested`, `StopRefresh`.) On `ListView` (and maybe any vertical arrangement): swipe down triggers `Refresh` event. Use `SwipeRefreshLayout` from the bundled AndroidX libraries. Great with TinyDB, CloudDB, and REST lists.
- [x] **Toast/Snackbar with an action.** (Patch 0073, section 121: `Notifier.ShowSnackbar`, `SnackbarActionClicked`; uses its own overlay, no Material library.) `Notifier.ShowSnackbar(text, actionText)` with `ActionClicked` event and `Undo` examples (undo delete of a task). Uses the existing `com.google.android.material` plan from Phase 4.
- [x] **Button loading state.** (Patch 0068, section 116.) Property `Loading` on `ButtonBase` that disables taps and shows a small spinner. One-line fix for double submits on sign-in and save buttons.
- [x] **Network/offline banner.** (Patch 0070, section 118: `NetworkMonitor`; patch 0074, section 122: `OfflineBanner`.) A small non-visible component (or `Notifier` helper) that reports online/offline with `ConnectivityManager.NetworkCallback` and shows a top banner; queues or warns on failed requests.

### B. Splash and launch screens
- [~] **Splash screen component and theme.** (Patches 0075 and 0076, sections 123 and 124: `Splash` component and Android 12+ system splash theme. Still open: `setKeepOnScreenCondition` on the system splash, designer preview, iOS launch screen parity.) Upgrade Phase 4's Splash Screen API item into a real feature: `Splash.Show(logoAsset, backgroundColor, minimumMillis, keepUntilReady)` and `Splash.Done`. Use the Android 12+ `SplashScreen` API (icon, background, `setKeepOnScreenCondition`) with a fallback theme for older versions. Blocks hide it when data or login is ready, so slow starts do not look frozen. Designer preview for the splash. iOS launch screen parity.
- [x] **App onboarding / first-run slides.** (Patch 0078, section 126: non-visible `Onboarding` component with `Show`, `ShowOnce`, `HasFinished`, `Reset`, `Finished`, and `Remember`. It stores the finished flag in `SharedPreferences`, not TinyDB. Designer preview and iOS parity not added.) Optional simple component (`Onboarding` with `Pages` list, images, captions, `Finished` event, stored in TinyDB) for a 2-3 page intro. Lower priority than splash.
- [x] **Branding in the theme:** app icon, round icon, monochrome layer (patch 0076), splash colors that match `colorPrimary` (patch 0076), status/navigation bar colors (patch 0077). Not done: better generated adaptive icons.

### C. Easy sign-in
- [ ] **Google Sign-In component (one tap).** Android: Credential Manager `GetGoogleIdOption` with `GetSignInWithGoogleOption` fallback (button) and `SignOut`. Properties: `ServerClientId` (web client ID, not a secret), `FilterByAuthorizedAccounts`, `AutoSelectSingleAccount`. Events: `SignedIn(idToken, email, displayName, photoUrl)`, `Canceled`, `Failed(message)`. Blocks return `idToken` to send to a backend. Rules: never put the client secret in the app; verify the ID token on the server (Google tokeninfo or a backend library); emulator needs a test account. Needs the Google Play Services Auth AAR (same dependency pipeline as AdMob in Phase 5) and `INTERNET`.
- [ ] **Google Sign-In on iOS.** `GIDSignIn` or ASWebAuthenticationSession; keep the same block names so projects work on both platforms. iOS also needs the reversed client ID URL scheme in Info.plist.
- [ ] **Other sign-in providers in one place.** A `SignIn` component family: email/password (Firebase Auth or Supabase), anonymous guest with upgrade path, Sign in with Apple on iOS, passkeys from Phase 5 section 16, and biometric app lock (PIN/biometric unlock already in Phase 5 ideas). All return the same session model (`UserId`, `AuthToken`, `IsSignedIn`, events `SignedIn`/`SignedOut`/`Failed`).
- [x] **Secure token storage and session helper.** Pair with Phase 6 `SecureStorage` (Android Keystore / iOS Keychain): save the token, restore the session at `Screen.Initialize`, refresh when expired, sign out. Blocks: `Session.Restore`, `Session.RequireLogin`, `Session.SignOut`. Done: `SecureStorage` component (patch 0080, section 128), `Session` component (patch 0082, section 131: `SaveSession`, `Restore`, `IsSignedIn`, `GetToken`, `GetUserId`, `SignOut`, `RequireLogin`, `SignedOut`), and session expiry (patch 0084, section 133: `SaveSessionFor`, `ExpiresAt`, `IsExpired`; expired sessions act as signed out). Still open: automatic token refresh from the server when expired, iOS Keychain, and checking the token with a server.
- [x] **Backend checklist in docs.** Added `docs/SECURITY-CHECKLIST.md` (section 130): what others can read from an APK or `.aia`, secrets that must never be in the app, keys that are safe to ship, how to verify Google/Firebase/Supabase tokens on the server, Row Level Security and Firebase Security Rules, using `SecureStorage` for tokens, limiting API keys, and 7 test steps before publishing. The Google Sign-In and Supabase/Firebase component parts still depend on the sign-in components that are not built yet.
- [ ] **Templates.** Add starter templates for sign-in (Google one-tap + protected screen) and loading (skeleton + Web call with retry). Mark them as requiring the new components.

### D. Order for Phase 10
1. P1: Empty state view, Button loading state, Toast/Snackbar action, offline banner (small and work with current components).
2. P1: Skeleton loader component with Web/CloudDB/Spreadsheet helpers; pull to refresh on `ListView`.
3. P1: Splash screen component and Android 12+ theme support.
4. P2: Google Sign-In component on Android (Credential Manager) and iOS, plus session/secure storage helper.
5. P2: Email/password and guest upgrade flows on Firebase/Supabase; onboarding slides; sign-in and loading templates.

## Suggested fix order
1. Section 1 and 6 security items (CORS, open redirect, cookie flags, TokenAuth secrets, aiStarter injection, BuildOutputServlet timeout/escaping).
2. Section 2 correctness items (zip slip, ReceiveBuildServlet, BuildServer defaults, SAX hardening, RestServlet expiry, Security.java parsing).
3. Section 7 iOS gaps and crashes (fatalError in chart data source, copy stub).
4. Section 3 dead code and dependencies.
5. Section 4 CI, test, and doc items.

## Notes
- `appinventor-sources-master` has no `.git` directory. Git commands fail. The tree is at `C:\Users\aottw\Downloads\appinventor-sources-master\appinventor-sources-master` and has patches 1-67 applied (section 115).
- Phases 1-8 come from reading source; no full `ant` build was run. Phase 9 ran isolated `javac` checks for two changed classes, MCP Python tests, template validation, and patch apply checks. Section 103 ran buildserver/appengine `ant` tests, and section 115 ran the full components test set (1292 tests; failures are Windows/JDK environment issues). The full `ant` WAR build is still not run.
- Phase 4 focuses on the look of apps built with App Inventor. The App Inventor web editor itself already has a newer "neo" style and a dark mode (`darkNeo.css`, `DarkModeImagesNeo.java`).
