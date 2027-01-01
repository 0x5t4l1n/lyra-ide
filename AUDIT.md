# Audit: tracking and removable parts

> **Corrections, 2027-01-02, after building and testing**
> - **Copilot background process:** the default of `chat.disableAIFeatures` alone did not stop it. Copilot's plugin lookup (`WB/contrib/chat/common/plugins/agentPluginServiceImpl.ts:928`) starts it without checking that setting. Patch 01 also removes the line that registers the lookup.
> - **Signature check:** changing the setting's default fixed command-line installs only. The process that installs from the Extensions view does not know that default, so patch 05 also changes its fallback (`PF/extensionManagement/node/extensionManagementService.ts:343`).
> - **Dropped extensions:** three of them also had to be removed from a second build list, or some of their files stayed in the app.

Source: VS Code 1.151.1, commit 5333c1dd, unmodified. Checked 2027-01-01 by reading the code. Nothing was built or run, so **no memory figures here are measured**.

Paths are relative to `vscode/`. `WB` = `src/vs/workbench`, `PF` = `src/vs/platform`. Sizes are source folders on disk, including tests. They are not memory use.

"Open build" = a packaged build from this source with the `product.json` it ships with. "Microsoft build" = the same code plus Microsoft's private `product.json`, which adds keys and URLs (`build/azure-pipelines/distro/mixin-quality.ts:69`).

## Short answers

- **Default telemetry setting:** `telemetry.telemetryLevel` is `all` (`PF/telemetry/common/telemetryService.ts:354`).
- **Is anything sent with no telemetry key?** In a packaged open build, the editor's own telemetry is not sent. It needs `enableTelemetry` (`PF/telemetry/common/telemetryUtils.ts:101`), and the senders also need `aiConfig.ariaKey`. `product.json` has neither.
- **Exception 1, the issue reporter:** it sends what you type to a Microsoft-run server, with no telemetry check. This is active in the open build.
- **Exception 2, running from source** (`VSCODE_DEV`, for example `scripts/code.sh`): the product check is skipped (`telemetryUtils.ts:98`). Debugger telemetry and some extension experiment requests can then reach Microsoft. Test with packaged builds, or pass `--disable-telemetry`.
- **Copilot's background process** ("agent host") starts with every normal local window unless AI features are turned off. This is the clearest memory saving found.
- **Claude Code would fail to install from Open VSX** in a packaged build until one default is changed. See K1.

## Remove

### R1. Tracking

| What | Where in the code | Sends what, to where | Open build | Smallest change |
|---|---|---|---|---|
| Editor telemetry (1DS) | `PF/telemetry/common/1dsAppender.ts:22`; gates at `src/vs/code/electron-utility/sharedProcess/sharedProcessMain.ts:347`, `src/vs/code/node/cliProcessMain.ts:253`, `src/vs/server/node/serverServices.ts:191` | Usage and error events with machine, device and session IDs, version and OS, to `mobile.events.data.microsoft.com` | Off: no `enableTelemetry`, no key | `product.json`: keep both keys absent. Patch the default level to `off` as a second lock |
| Debugger telemetry | `WB/contrib/debug/browser/debugSession.ts:1213`, `PF/telemetry/node/customEndpointTelemetryService.ts:36`, `WB/contrib/debug/node/telemetryApp.ts:10` | Events from debug extensions that carry their own key, to the same host. The bundled `ms-vscode.js-debug` 1.151.0 carries a Microsoft key | Packaged: off, because the level reads as "none". **From source: on** | Same patch: default level `off` |
| Telemetry in built-in extensions | `@vscode/extension-telemetry`, with an `aiKey` in 12 `extensions/*/package.json` files (such as `extensions/git/package.json:11`) plus Copilot's `ariaKey` | Extension events, to the same host | Off: the loggers check the editor's level (`WB/api/common/extHostTelemetry.ts:283`) | None needed |
| Crash reports | `src/mainImpl.ts:514`, `src/mainImpl.ts:567`, `src/vs/code/electron-main/app.ts:1864` | Crash dumps, to the `appCenter` URL | Upload off: no `appCenter`. The local crash reporter still starts from the second launch | Same patch: level `off` also stops the local reporter |
| Editor experiments (A/B tests) | `WB/services/telemetry/common/workbenchTelemetryUtils.ts:22`, `WB/services/assignment/common/assignmentService.ts:58` | Experiment requests, to `exp.*.githubcopilot.com` and the `tasConfig` URL | Off: no `tasConfig` | `product.json`: keep `tasConfig` absent |
| Experiments in extensions | `extensions/typescript-language-features/src/experimentationService.ts:60`, `extensions/github-authentication/src/common/experimentationService.ts:38`, `extensions/microsoft-authentication/src/common/experimentation.ts:16` | Extension name, version and filters, to `default.exp-tas.com` | Packaged: off. `vscode-tas-client` 0.1.84 stops when telemetry is disabled. **From source: on** | Same patch: default level `off` |
| Surveys | `WB/contrib/surveys/browser/nps.contribution.ts:38`, `WB/contrib/surveys/browser/languageSurveys.contribution.ts:143` | Opens a survey page with the machine ID in the link | Off: no `npsSurveyUrl` or `surveys` | `product.json`: keep absent |
| **Issue reporter search** | `WB/contrib/issue/browser/baseIssueReporterService.ts:968` | The issue title and description **as you type**, to `vscode-probot.westus.cloudapp.azure.com:7890` | **On** while the reporter is open and set to report on the editor | `product.json`: remove `reportIssueUrl`, which removes the reporter (`WB/contrib/issue/common/issue.contribution.ts:81`). Pointing it at your own repo is not enough, because the search address is hardcoded |
| Rust CLI | `cli/src/constants.rs:38` | Nothing. The key constants exist, but nothing in `cli/src` uses them | Off | None needed |

### R2. Online services

| What | Where in the code | Open build | Breaks without it | Smallest change |
|---|---|---|---|---|
| Voice | `product.json` `voiceWsUrl`; `WB/contrib/chat/browser/voiceClient/voiceEndpoint.ts:15` | Server address is set, but the feature is off by default (`WB/contrib/agentsVoice/browser/agentsVoice.contribution.ts:624`) | Voice Mode only | `product.json`: remove `voiceWsUrl` |
| Copilot account checks | `WB/services/accounts/browser/defaultAccount.ts:1162`, hourly at `:76` | **On if you sign in to GitHub**, even with AI features off. The sign-in that the `github` extension uses has matching permissions (`extensions/github/src/auth.ts:14`). Calls `api.github.com/copilot_internal/...` with your GitHub token | Copilot plan details | `product.json`: in `defaultChatAgent`, set `entitlementUrl`, `tokenEntitlementUrl`, `mcpRegistryDataUrl` and `managedSettingsUrl` to `""`. The code skips empty values (`:1102`, `:1156`, `:1200`, `:1262`) |
| Copilot's silent access to sign-ins | `product.json` `trustedExtensionAuthAccess`; `WB/services/authentication/browser/authenticationAccessService.ts:57` | Set | Nothing once Copilot is gone | `product.json`: remove it |
| Microsoft sign-in | `extensions/microsoft-authentication` (340 KB) | Starts only when something asks for a Microsoft account | Microsoft sign-in, including for Azure extensions | Patch: add to `excludedExtensions` (`build/lib/extensions.ts:361`) |
| Remote tunnels | `WB/contrib/remoteTunnel/electron-browser/remoteTunnel.contribution.ts:171`, `extensions/tunnel-forwarding` (52 KB) | Off: no `tunnelApplicationConfig` | Opening this PC from a browser, and public port forwarding | `product.json`: keep absent. Patch: exclude `tunnel-forwarding` |
| Settings sync and cloud changes | `PF/userDataSync/common/userDataSyncStoreService.ts:86`, `WB/contrib/editSessions/browser/editSessions.contribution.ts:171` | Off: no store URL | Sync between computers | `product.json`: keep absent |
| Emergency alerts, MCP gallery | `WB/contrib/emergencyAlert/electron-browser/emergencyAlert.contribution.ts:53`; `mcpGallery` key | Off: keys absent | Nothing you use | `product.json`: keep absent |

### R3. Parts, for lower memory

| What | Folder and size | Runs at startup | Breaks without it | Smallest change |
|---|---|---|---|---|
| **Copilot agent host process** | `PF/agentHost`, 59.9 MB | **Yes**, with each local window (`WB/services/agentHost/electron-browser/agentHostService.ts:139`, registered at `:156`) | Copilot agents | Patch the default of `chat.disableAIFeatures` to `true` (`WB/contrib/chat/browser/chat.shared.contribution.ts:2524`). The process is then never requested |
| **Chat and agents UI** | `WB/contrib/chat` 46.8 MB, `WB/contrib/sessions` 16.9 MB, `src/vs/sessions` 42.5 MB | Yes, its code loads with the window | Built-in chat, inline AI, Agents window. Claude Code does not use them | Same setting: it hides the UI. The code still loads. Deleting it is A7 |
| **Copilot extension** | `extensions/copilot`, 47.1 MB | Set to, but a new profile disables it until chat is set up (`WB/services/extensionManagement/browser/extensionEnablementService.ts:192`) | Copilot | Patch: remove the line `compileCopilotExtensionBuildTask,` (`build/gulpfile.vscode.ts:619`). Mostly saves disk space |
| Welcome page and first-run tour | `WB/contrib/welcomeGettingStarted` 2.1 MB, `welcomeOnboarding` 156 KB | Yes, when no editor is restored | Only the automatic page. Keep the code: Claude Code's walkthrough uses it | Patch the default of `workbench.startupEditor` to `none` (`WB/contrib/welcomeGettingStarted/browser/gettingStarted.contribution.ts:327`). Turning AI off also skips the tour (`startupPage.ts:256`) |
| `extension-editing` | 96 KB | When a JSON or Markdown file opens | Checks for people writing extensions | Patch: add to `excludedExtensions` |
| Test extensions | `vscode-api-tests`, `vscode-colorize-tests`, `vscode-colorize-perf-tests`, `vscode-test-resolver`: 22.4 MB | No | Nothing | None: already left out of builds (`build/lib/extensions.ts:363`) |

**Do not delete `defaultChatAgent` from `product.json`.** Extension search, uninstall and the account service read it without checking that it exists (`PF/extensionManagement/common/extensionGalleryService.ts:1263`, `PF/extensionManagement/common/abstractExtensionManagementService.ts:1001`, `WB/services/accounts/browser/defaultAccount.ts:1889`). Without it, they would throw errors. Empty only the four URLs listed above.

`builtInExtensionsEnabledWithAutoUpdates` can become `[]`, but must stay a list (`PF/extensionManagement/common/extensionsScannerService.ts:113`).

## Keep

| # | What | Why, and what it needs |
|---|---|---|
| K1 | **Extension store (Open VSX)** | Needs `extensionsGallery` in `product.json`; without a `serviceUrl` the store is off (`PF/extensionManagement/common/extensionGalleryManifestService.ts:43`). **It also needs a patch** setting `extensions.verifySignature` to `false` (`WB/contrib/extensions/browser/extensions.contribution.ts:314`). Open VSX lists a signature for Claude Code 2.1.358, but the checking module `@vscode/vsce-sign` is not in this source, so a packaged build refuses the install (`PF/extensionManagement/node/extensionManagementService.ts:363`). The cost: downloads are then not signature-checked |
| K2 | Extension updates | Checks the store in the background. No machine ID is sent while telemetry is off (`PF/externalServices/common/marketplace.ts:29`) |
| K3 | Everything Claude Code uses | Webviews, secondary side bar, terminal and shell integration, diff editor, tabs, diagnostics, notebook API, walkthroughs, `onStartupFinished`. Checked in the installed 2.1.358: no proposed APIs, no required extensions, no use of built-in chat |
| K4 | `git`, `git-base`, `merge-conflict` | Git support. All start at launch. `git` and `github` both require `git-base` |
| K5 | `ms-vscode.js-debug`, `debug-auto-launch`, `debug-server-ready` | JavaScript debugger |
| K6 | `terminal-suggest`, `search-result`, `references-view`, `configuration-editing` | Terminal suggestions, search editor, references list, settings file help |
| K7 | `json`, `json-language-features`, `markdown-basics`, `markdown-language-features` | Required by `CLAUDE.md`. JSON downloads schemas from `schemastore.org` and similar sites (see A4) |
| K8 | `theme-defaults`, `theme-seti` | The default color and file icon themes (`WB/services/themes/common/workbenchThemeService.ts:42`) |
| K9 | App updates: leave off | No `updateUrl`, so there are no checks (`PF/update/electron-main/abstractUpdateService.ts:235`). You update by rebuilding |

## Ask me

| # | Question | What to know | Suggestion |
|---|---|---|---|
| A1 | Is it fine for Claude Code to run with its telemetry off? | When editor telemetry is off, the extension starts Claude with `DISABLE_TELEMETRY=1`. Its own log message says it then sends no usage metrics or error reports and **fetches no feature flags**, so some new features may not appear | Yes, accept it |
| A2 | Do you use GitHub sign-in inside the editor (publish, clone list, HTTPS push)? | `github` (188 KB) starts at launch. `github-authentication` (648 KB) starts when needed. Plain Git over SSH does not need them | Keep `github-authentication`; drop `github` if you use SSH |
| A3 | Which languages do you use? | `typescript-language-features`, `html-`, `css-` and `php-language-features` run code when such a file opens. About 45 others are syntax colors only, with no code, so removing them saves little memory | Keep TypeScript, HTML and CSS; drop PHP if unused |
| A4 | Turn off these automatic lookups? | `json.schemaDownload.enable` (schemas), `npm.fetchOnlinePackageInfo` (sends package names to `registry.npmjs.org`), `js/ts.tsserver.automaticTypeAcquisition.enabled` (type downloads). All are on by default | Keep schemas; turn off the other two |
| A5 | Do you use Emmet, notebooks, PDF preview, Mermaid diagrams or math in Markdown? | `emmet` (452 KB) starts with any language. `ipynb`, `notebook-renderers`, `pdf-preview`, `mermaid-markdown-features` and `markdown-math` start only when used | Keep Emmet if you write HTML; drop what you never open |
| A6 | Drop `grunt`, `gulp`, `jake`, `simple-browser` and the extra themes? | Task runners start only when used, and themes have no code, so this is tidiness more than memory. Two onboarding themes in `product.json` are Solarized | Drop the task runners; choose themes at the design step |
| A7 | Later: delete the chat code itself? | About 170 MB of source including tests, with about 256 startup registrations. At least 23 files in the extension API (`WB/api`) import it. It would be a large patch that conflicts on every update | Not now. Measure first |
| A8 | `npm` extension (188 KB)? | Starts when a folder has `package.json`. Gives the scripts list and version hints | Keep |

## Proposed changes, if approved

1. **`product.json`**: add `extensionsGallery` (Open VSX). Remove `voiceWsUrl`, `reportIssueUrl` and `trustedExtensionAuthAccess`. Empty the four Copilot account URLs. Set `builtInExtensionsEnabledWithAutoUpdates` to `[]`.
2. **Patch 1, four default settings**, one line each: `telemetry.telemetryLevel` → `off`, `chat.disableAIFeatures` → `true`, `workbench.startupEditor` → `none`, `extensions.verifySignature` → `false`. `product.json` has no key for default settings, so this has to be a patch.
3. **Patch 2, build lists**: remove the Copilot build step, and add `microsoft-authentication`, `tunnel-forwarding` and `extension-editing` to `excludedExtensions`, plus whatever you choose above.

Build the unchanged version and measure it first (steps 2 and 3 in `CLAUDE.md`), then apply these one at a time.

## Not confirmed

- All memory savings, and whether the build passes after patch 2. Neither was tested.
- Leaving out the Copilot extension does not remove `@microsoft/copilot-sdk` from the app. The build stops with an error if that package's version is missing or different (`build/gulpfile.vscode.ts:48`), so it stays on disk.
- `ms-vscode.js-debug` also contains a reference to the experiments server next to a telemetry check. I did not trace that minified code. The other two bundled debug extensions (`js-debug-companion`, `vscode-js-profile-table`) were not opened.
- Open VSX: a query for Claude Code worked and listed the signature file. Installing it was not tested.
- Automatic type downloads happen inside the TypeScript package, which is not in this source.
- Traffic made by Electron itself. The editor window has spell checking off (`PF/windows/electron-main/windows.ts:205`), but this needs a network capture of the finished build.
- The Copilot extension's own network calls were only sampled, because the plan leaves it out.

Packages read outside this source, from a temporary folder and not installed: `vscode-tas-client` 0.1.84, `@vscode/extension-telemetry` 0.9.8 and 1.0.0, and `ms-vscode.js-debug` 1.151.0 (checksum matches `product.json`).
