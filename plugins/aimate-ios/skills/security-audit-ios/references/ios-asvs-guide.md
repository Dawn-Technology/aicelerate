# ASVS on iOS

How `asvs-audit`'s 70 ASVS 5.0 Level 1 items apply to an iOS app repository. The coordinator and both workers read it next to `asvs-audit`'s `audit-rules.md`, `requirements-guide.md`, and `framework-defaults.md`, which still decide; this file adds the iOS evidence, searches, and platform defaults.

## Inventory Additions

In Phase 1, step 5, also record these, each with `path:line`:

- **Targets**: app, extensions (share, notification service, widgets, App Intents, keyboard), watch app, and local packages, each with its Info.plist, entitlements, and `PrivacyInfo.xcprivacy`.
- **Entry points**: custom URL schemes (`CFBundleURLTypes`) and their handlers (`onOpenURL`, `application(_:open:options:)`, `scene(_:openURLContexts:)`); universal links (associated domains, `NSUserActivity` handlers, `onContinueUserActivity`); push payload handlers; widget and App Intent parameters; share and action extension input; file import (`fileImporter`, `UIDocumentPickerViewController`); pasteboard reads; `WKScriptMessageHandler` bridges; QR, NFC, and other scanners.
- **Outbound**: base URLs per build configuration and `.xcconfig`, `URLSession` configurations and delegates, other networking stacks (Alamofire, Network.framework, sockets), WebSocket tasks.
- **Authentication**: login, token storage (Keychain wrappers), token refresh, logout, `ASWebAuthenticationSession` or AppAuth, biometrics (`LAContext`).
- **Local storage**: `UserDefaults` and `@AppStorage`, Keychain, Core Data, SwiftData, SQLite (GRDB, FMDB), Realm, files and their data protection, app group containers, caches (`URLCache`, image caches), `WKWebsiteDataStore`, `HTTPCookieStorage`.
- **Web content**: `WKWebView`, `SFSafariViewController`, `evaluateJavaScript`.
- **Build and CI**: build configurations and schemes, ATS settings per Info.plist, `.github/workflows`, fastlane, Xcode Cloud `ci_scripts`.

## Components

Each shipped target (the app and every extension) is a component, with its root path. Language: Swift and Objective-C. Framework: SwiftUI or UIKit with the deployment target. Database: the local store, or `None`. Key security libraries: with versions from the app's `Package.resolved` (see `tooling.md`), `Podfile.lock`, or `Cartfile.resolved`.

## Dependency Audit

SwiftPM, CocoaPods, and Carthage have no read-only audit command. For each lock file the app build uses, write the package names and their pinned versions or revisions to `deps-<n>.txt`.

When `masvs-mastg.md` allows the advisory lookup (the project's instructions or the user allow it), look up each SwiftPM package in the GitHub Advisory Database, one command per package:

```bash
gh api --paginate -X GET /advisories -f per_page=100 -f ecosystem=swift -f affects=github.com/<owner>/<repo>@<version>
```

Append the output to the same `deps-<n>.txt` and record the command, the advisory counts per severity, and per advisory the package, installed version, GHSA ID, severity, `published_at`, and fixed version. CocoaPods and Carthage are not ecosystems in that database: record them as not covered. When the lookup is not allowed or `gh` is unavailable, the audit did not run for that lock file and #69 follows `requirements-guide.md`, with "advisory lookup not allowed" or the error in its question.

## How the Items Apply to an App

| Items | On iOS |
| --- | --- |
| #1, #14 | HTML applies when the app builds HTML for a web view (`loadHTMLString(` with interpolated data) or renders server text as HTML (`NSAttributedString` with `.documentType: .html`). `Text`, `UILabel.text`, and `AttributedString(markdown:)` show text as text, so they do not make #1 or #14 apply. #1 also covers the other outputs `requirements-guide.md` names: XML or SOAP bodies built by string interpolation instead of `XMLDocument` or an encoder, CSV exports, HTML mail bodies (`setMessageBody(_:isHTML: true)`), and header values set from untrusted data. #14 is N/A without HTML building or rendering; #1 is N/A only without all of these. |
| #2 | URLs built from untrusted data with `URL(string:)` and interpolation instead of `URLComponents` and `URLQueryItem`. `addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed)` does not encode `&`, `=`, or `+` in a value. Untrusted URLs opened with `UIApplication.open`, `openURL`, `Link`, `SFSafariViewController`, or `WKWebView.load` need a scheme and host check. #2 covers URLs from deep links, universal links, push payloads, the pasteboard, other apps, or user input. URLs from the app's own backend, CMS, or remote config are server-supplied content: report them in the MASVS supplement under Server-supplied links and content (MASVS-CODE-4), not under #2. |
| #3 | JavaScript built as text for `evaluateJavaScript(` with interpolated data; JSON built by string concatenation instead of `JSONEncoder`. `callAsyncJavaScript(_:arguments:...)` passes arguments safely. |
| #4 | Local databases: `NSPredicate(format:` whose format string is built with interpolation, `+`, or `String(format:)`; `sqlite3_exec` or `sqlite3_prepare_v2` with interpolated SQL; FMDB `executeQuery`/`executeUpdate` with interpolated strings; GRDB `execute(sql:)` or `fetchAll(_:sql:)` with interpolated `String` (GRDB's `SQL` literal interpolation binds values); Realm `filter("...\(x)")`. |
| #5 | iOS apps cannot start processes: N/A after searching `Process(`, `NSTask`, `posix_spawn`, `system(`. A macOS target can apply. |
| #7 | `evaluateJavaScript(`, `JSContext` and `evaluateScript(`, `NSExpression(format:` with untrusted input, `NSClassFromString`/`NSSelectorFromString`/`perform(` with untrusted names, `dlopen`. |
| #10 | Parameters from deep links, universal links, push, widgets, and App Intents that choose a screen, a page, an identifier, or a backend path are validated on the device: an allowlist or pattern, no `..` segments, a length limit. Forwarding them unchecked is a FAIL at the handler, never `external-system`. |
| #12 | Multi-step flows such as onboarding, consent, sign-up, payments, and the app lock. In an app without server-side flows, judge the order on the device: deep links and other entry points cannot skip onboarding, consent, or the app lock. N/A only when the app has no multi-step flow. |
| #11, #28–#32, #35–#38, #40–#45, #47–#49 | The server decides these. Apply `requirements-guide.md`'s "Applies when" first: an app without accounts, passwords, or sessions makes #28–#36 and #40–#45 N/A, and an app without roles or user-owned server data makes #46–#48 N/A and #49 PASS by absence (no role or permission decided on the device). For an item that applies, a check the app enforces only on the device (a PIN, a role or `isAdmin` flag in local state, a paywall unlocked by a local flag, a hard-coded user token for #41) is a FAIL at the app's location. Use NEEDS_REVIEW `external-system`, with the question for the backend team, only when the item applies and its deciding logic is in a backend outside the repository. When the backend is in the repository, `requirements-guide.md` applies to it unchanged. |
| #70 | N/A in an app-only repository: the app returns no data objects through an API. With a backend in the repository, audit it there. |
| #13, #15–#21, #25, #54–#57 | Server and browser HTTP behavior. N/A in an app-only repository, with the searches; a backend or web front end in the repository is audited as usual. |
| #22 | `URLSessionWebSocketTask`, Starscream, and other WebSocket clients; `ws://` URLs. |
| #23, #24 | Files the app accepts from users or other apps: document picker, `fileImporter`, share and action extensions, file URLs in `onOpenURL`, and archives among them (unzip with ZIPFoundation or similar). Files the app downloads from its own backend are not uploads: check them in the MASVS supplement under Server-supplied links and content (MASVS-CODE-4). |
| #26 | File paths built from names that come from a server or another app (`appendingPathComponent(` with an untrusted name allows `../`). |
| #33 | Password fields use `SecureField` or `isSecureTextEntry`; a reveal toggle is allowed. |
| #34 | Password fields set `textContentType` to `.password`, `.newPassword`, or `.username`, and nothing blocks paste (`canPerformAction(_:withSender:)` returning false for `paste(_:)`). |
| #44 | The app calls the server's logout or revoke endpoint and discards its tokens. Whether the server invalidates them is `external-system`. |
| #50–#53 | Apply when the app uses decoded JWT claims for a decision. JWTDecode.swift's `decode(jwt:)` never verifies; decoding claims only to display them is fine. |
| #59–#61 | CommonCrypto `kCCOptionECBMode`, `kCCAlgorithmDES`, `kCCAlgorithm3DES`, `CCCrypt` without an IV, `CC_MD5`, `CC_SHA1`, and CryptoKit `Insecure.MD5`/`Insecure.SHA1` for security purposes. CryptoKit `AES.GCM` and `ChaChaPoly` pass. |
| #62–#64 | App Transport Security, below. An ATS bypass is owned by #63. #62 fails, with "See finding #63", only when the bypass also allows TLS below 1.2 (`NSAllowsArbitraryLoads`, `NSExceptionMinimumTLSVersion` below `TLSv1.2`); otherwise #62 follows the server evidence (`deployment`). #64 is about the server's certificate: it fails only when the app trusts a bundled private CA for a public endpoint (`SecTrustSetAnchorCertificates`); otherwise it stays NEEDS_REVIEW `deployment`. |
| #65 | An IPA contains build output, not the repository. PASS when no folder reference in Copy Bundle Resources and no build phase script copies the repository or `.git` into the bundle. |
| #66 | Tokens, API keys, or personal data in query strings the app builds (`URLQueryItem(name: "token"`, `?api_key=`). |
| #67 | Logout and session expiry clear Keychain items, `UserDefaults`, local databases, `URLCache` and image caches, `WKWebsiteDataStore`, and `HTTPCookieStorage`. |

## Platform Defaults

`framework-defaults.md`'s four conditions apply unchanged ("When a default counts as PASS evidence"); read "listed for that framework below" as this table. The evidence pair is `framework:<name>@iOS <deployment target>:<feature>` with the Info.plist or project setting that leaves the default on.

| Default | Protection | Items | Bypass patterns to search |
| --- | --- | --- | --- |
| App Transport Security | HTTPS with TLS 1.2 or later and forward secrecy for `URLSession`, `WKWebView`, and AVFoundation loads | #62, #63 | `NSAllowsArbitraryLoads`, `NSAllowsArbitraryLoadsInWebContent`, `NSAllowsArbitraryLoadsForMedia`, `NSExceptionAllowsInsecureHTTPLoads`, `NSExceptionMinimumTLSVersion` below `TLSv1.2`, `NSExceptionRequiresForwardSecrecy` false, `tlsMinimumSupportedProtocolVersion`, `sec_protocol_options_set_min_tls_protocol_version`, `TLSv10`, `TLSv11`. ATS does not cover sockets, `CFStream`, `NWConnection`, or a bundled TLS stack: check those in code. `NSAllowsLocalNetworking` alone is not a bypass. |
| System trust evaluation | Server certificates checked against the system trust store | #63 | `didReceive challenge` handlers that return `.useCredential` with `URLCredential(trust:)` without `SecTrustEvaluateWithError`, the same in `WKNavigationDelegate`, Alamofire `DisabledTrustEvaluator` or `DisabledEvaluator`. `.performDefaultHandling` keeps the default. |
| Foundation `XMLParser` | External entities are not resolved. #8 applies whenever the app parses XML, including SVG rendering (SVGView, SVGKit, Macaw), RSS, and XML-based libraries; check which parser a library uses in its package checkout | #8 | `shouldResolveExternalEntities = true`, libxml2 `XML_PARSE_NOENT` or `XML_PARSE_DTDLOAD`, third-party XML libraries built on libxml2 (check their options) |
| `NSPredicate` format arguments | Values passed as `%@` arguments are bound, not parsed | #4 | a format string built with interpolation, `+`, or `String(format:)` |
