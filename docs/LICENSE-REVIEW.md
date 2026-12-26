# License and trademark review

This note checks the App Inventor-NEXT plan against the upstream license.
It is a practical review, not legal advice.

## Upstream license

- The root `LICENSE` file of the source snapshot is the **Apache License, Version 2.0**
  (11,358 bytes).
- Source files carry headers such as "Copyright 2011-2025 MIT" and
  "Released under the Apache License, Version 2.0". A few older files carry an MIT
  license header (for example `LoginServlet.java`). MIT is permissive and compatible
  with Apache 2.0; keep those notices.
- Apache 2.0 allows use, copying, modification, merging, publishing, distribution,
  sublicensing, and commercial use. It also includes a patent grant.

## Rules we must follow

1. Keep the Apache 2.0 license text and all copyright, patent, and attribution notices.
2. Include a `NOTICE` file if one exists. Upstream has no root `NOTICE`; this fork adds one
   with attribution and a change notice.
3. Mark modified files with a clear change notice (Apache 2.0 section 4(b)). Modified Java
   files in the first patch now carry: `Modified by App Inventor-NEXT contributors, 2026.`
4. Keep third-party license files and do not relicense third-party code.

## Third-party libraries in the source tree

The `appinventor/lib/` folder (about 551 MB) holds many jars. They keep their own licenses.

| Library | License found | Note |
|---|---|---|
| `lib/kawa/LICENSE` | MIT-style permissive | Keep the notice. |
| `lib/proguard/LICENSE.md` | GNU GPL v2 | Build tool, separate program. Keep the license and source link. Do not copy its code into Apache-licensed files. |
| `appengine/.../server/util/PasswordHash.java` | BSD 3-Clause (Taylor Hornby) | Keep the BSD notice. Compatible with Apache 2.0. Our changes are marked as modified by App Inventor-NEXT. |
| Other jars (GWT, Guava, BouncyCastle, Jetty, etc.) | Mixed | Need a full license/notice report before shipping binaries. |

Pushing the whole upstream snapshot is allowed under Apache 2.0 for the project code, but
third-party jar licenses still apply to those jars. A license report is a plan item
(section 28).

## Trademark issue with the name

- Apache 2.0 section 6 grants **no trademark rights**. "MIT", "MIT App Inventor", and the
  App Inventor logo are trademarks of MIT.
- The requested name **"App Inventor-NEXT" still contains "App Inventor"**. That is not a
  copyright license violation, but it can imply affiliation with MIT. For a public
  product, this is a trademark risk.
- What we did now: added a clear "Not affiliated with MIT" disclaimer in `README.md` and
  `NOTICE`, and do not use the MIT or App Inventor logo.
- Recommendation: before a public launch, pick a clearly distinct name (without "MIT" or
  "App Inventor") or get written permission from MIT. Keep "App Inventor" only in
  statements such as "fork of MIT App Inventor".

## Check of the plan items

- Security fixes, MCP server, tooling, editor UI work, templates, ads, games, and database
  work are permitted by Apache 2.0. Our new code stays under Apache 2.0.
- MCP server: original code in this fork, no upstream code copied. It reads upstream files
  at run time.
- Templates and apps: new templates must use original or properly licensed images, sounds,
  and fonts.
- Ads and billing: ad SDKs and Play policies add their own terms, separate from Apache 2.0.
- Renaming code symbols: keeping the `com.google.appinventor.*` package names is safe and
  keeps compatibility. Renaming them is also allowed if notices stay, but it is not needed.

## Result

The plan does not violate Apache 2.0 if the rules above are followed. The only open risk is
the **name/trademark**, not the license.
