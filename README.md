> [!WARNING]
> **This project is archived and not maintained. Use it at your own risk.** There will be no updates, security fixes or support.

<p align="center"><img src="branding/logo.svg" width="112" alt="Lyra logo"></p>

<h1 align="center">Lyra</h1>

<p align="center">A plain black and white code editor for Linux, built from Code - OSS without Copilot.</p>

![Lyra with code, a terminal and Claude Code's sign-in page, in the dark theme](screenshots/1-main-window-dark.png)

<details><summary>More screenshots</summary>

**Lyra Light**
![The same window in the light theme](screenshots/1-main-window-light.png)

**Empty editor page**
![Lyra with no file open](screenshots/2-empty-editor-dark.png)

**About**
![The About window](screenshots/4-about-dark.png)

</details>

## What it is

Lyra is Microsoft's open-source [Code - OSS](https://github.com/microsoft/vscode) 1.151.1 with a small set of patches. It keeps its settings and extensions apart from any other editor you have.

**Removed or turned off**
- Copilot, its background process and its files. The built-in chat is hidden.
- Telemetry, experiments and the welcome page
- Microsoft account sign-in and port forwarding
- Grunt, Gulp and Jake task detection, and the helper for writing extensions
- Online lookups of npm package details

**Still works:** search, Git, terminal, debugger, tasks, notebooks, Markdown with Mermaid diagrams, JavaScript, TypeScript, PHP, HTML, CSS and JSON support, and extensions from [Open VSX](https://open-vsx.org), including Claude Code. Claude Code is not part of Lyra: you install it yourself, and it has its own licence.

**Added:** the Lyra Dark and Lyra Light themes, and a default layout with Claude Code in the right side bar.

## Memory and start time

Median of 5 runs each, measured 2027-01-02 on an HP Pavilion 15 (Intel Core i7-1360P, 16 GB RAM, Arch Linux), with the same small TypeScript project and a new profile:

| | Memory | Start time |
|---|---|---|
| Code - OSS 1.151.1, unchanged, built on the same laptop | 1,221 MB | 786 ms |
| The same with Lyra's patches 01 to 05 | 925 MB | 636 ms |

**The second row is an early Lyra build, not the release.** The release also has notebooks, Mermaid, PHP support, the Lyra themes and a different layout, and has not been measured. No other editor was measured. Memory is the total for all of the app's processes (PSS), without Claude Code installed. Raw numbers are in [`bench/results`](bench/results).

## Install

Needs 64-bit Linux (Intel or AMD) with glibc 2.28 or newer. Nothing here uses sudo.

1. Download `lyra-ide-0.1.0-linux-x64.tar.gz` and `SHA256SUMS` from the [releases page](https://github.com/0x5t4l1n/lyra-ide/releases).
2. Check, unpack and install:

```bash
sha256sum -c SHA256SUMS
tar xzf lyra-ide-0.1.0-linux-x64.tar.gz
cd lyra-ide-0.1.0-linux-x64
./install.sh
```

Start it from the apps menu, or with `lyra-ide`. To get Claude Code, search for it in the Extensions view.

| To | Run |
|---|---|
| Update | Download the new release and run its `./install.sh`. The version it replaces is kept |
| Go back one version | `./install.sh --rollback` |
| Remove | `./uninstall.sh`. It asks before deleting your settings and extensions |

The app goes in `~/.local/opt/lyra-ide`. Settings are in `~/.config/Lyra` and `~/.lyra-ide`.

## Known limits

- **Linux x64 only.**
- **No automatic updates.** Security fixes in Code - OSS, Electron and Chromium reach you only when a new Lyra release comes out and you install it.
- **Extension signatures are not checked.** The module that checks them is not open source, and without it some extensions, such as Claude Code, cannot be installed. Downloads use HTTPS, but Lyra cannot prove that an extension is exactly what its publisher uploaded. Install only extensions you trust.
- **Extensions come from Open VSX,** so some from Microsoft's marketplace are missing.
- **Ubuntu 24.04 and newer may block the sandbox.** Ubuntu limits the system feature it needs (unprivileged user namespaces), so Lyra may not start there until an administrator allows it for Lyra. Do not work around this with `--no-sandbox`. Not tested on Ubuntu.
- **Default apps:** Lyra does not replace the default apps you have set. If you have none for a file type, your system may pick Lyra.

## Change the layout

These are ordinary settings:

| To | Setting |
|---|---|
| Hide the right side bar in new windows | `"workbench.secondarySideBar.defaultVisibility": "hidden"` |
| Show names instead of icons there | `"workbench.secondarySideBar.showLabels": true` |
| Open Claude Code in a tab | `"claudeCode.preferredLocation": "panel"` |
| Show the minimap | `"editor.minimap.enabled": true` |
| Show the search box in the title bar | `"window.commandCenter": true` |
| Show back and forward buttons | `"workbench.navigationControl.enabled": true` |
| Show the welcome page | `"workbench.startupEditor": "welcomePage"` |
| Look up npm package details | `"npm.fetchOnlinePackageInfo": true` |

**Telemetry.** Lyra tells every extension that telemetry is off, and Claude Code follows that: it sends no usage data and does not fetch feature flags, so a new Claude feature may be missing. To allow telemetry, add `"enableTelemetry": true,` after the first `{` in `~/.local/opt/lyra-ide/resources/app/product.json`, set `telemetry.telemetryLevel` to `all`, and restart. Microsoft's built-in extensions can then send usage data too. Not tested.

## Build from source

Needs Linux x64, Python 3, the usual C and C++ build tools and about 10 GB of free RAM.

1. Unpack [Node](https://nodejs.org) 24.22.3 into `node/`, and install pnpm 12.26.0 into it: `node/bin/npm install -g --prefix node pnpm@12.26.0`
2. Build:

```bash
git clone --depth 1 --branch "$(cat version.txt)" https://github.com/microsoft/vscode vscode
source env.sh
source toolchain.sh          # Microsoft's compiler for older Linux systems
patches/apply.sh --normal
cd vscode
pnpm install --frozen-lockfile
pnpm run gulp vscode-linux-x64-min
```

The app is written to `VSCode-linux-x64/`. Install it with `./install.sh`.

**Move to a newer VS Code version:** `./update.sh 1.152.0` downloads it, applies the patches, builds and tests. It stops at the first failure and never installs. If a patch no longer fits, it needs a small edit by hand.

**Test.** Tests use a hidden GNOME desktop and a throwaway home folder, so they never touch your settings:

```bash
d=$(mktemp -d)
test/run.py <app folder> "$d" files run claude normal
test/run.py <app folder> "$d" edit code tools
test/install.py <app folder or unpacked release>
```

| Folder | Contents |
|---|---|
| `patches/` | The changes to the source, applied in order by `apply.sh` |
| `overlay/` | Added and replaced files: icons and the Lyra themes |
| `branding/` | The logo, and the scripts that make the icons and themes |
| `bench/` | Measuring scripts and their results |
| `test/` | Automated tests |
| `AUDIT.md` | What was removed or turned off, and why |

## Licence

Lyra's own files are under the [MIT License](LICENSE). Code - OSS is under [its own MIT License](LICENSE-vscode.txt). The download also contains Electron, Chromium and other open-source parts. Their notices are in `app/LICENSES.chromium.html` and `app/resources/app/ThirdPartyNotices.txt`.

Built on Code - OSS by Microsoft, MIT License. Not affiliated with or endorsed by Microsoft or Anthropic.
