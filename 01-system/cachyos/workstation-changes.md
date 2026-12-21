---
title: Workstation changes, November 2026
part: "01"
chapter: workstation-changes
topic: workstation-changes
last_verified: 2026-12-09
status: current
---

# Workstation changes, November 2026

What changed on the primary workstation between the 2026-10-28 snapshot and 2026-12-09, and why. The package records in [`host-snapshot/`](host-snapshot/README.md) hold the result; this chapter holds the reasons and the way back. Explicitly installed packages went from 324 to 280 at the November trim and are 292 now.

## Defaults

| Setting | Now | Was | Where it lives |
|---|---|---|---|
| Web browser | Google Chrome (2026-11-14) | Brave | `mimeapps.list`, `BROWSER=google-chrome-stable` in `uwsm/env` and `.zshrc` |
| Opens text and source files | Sublime Text (2026-11-16) | Zed | `mimeapps.list` |
| `$EDITOR` and `$VISUAL` | Neovim | Neovim (unchanged by choice) | `.zshrc` |
| Opens images | Swash | Swash | `mimeapps.list` |
| Screenshots | grim, slurp and Satty, Swash as fallback | same | `hypr/scripts/screenshot.sh` |

`mimeapps.list` is now a seed in [`manifest.conf`](../../manifest.conf), so `./install.sh pull` captures a default changed on the machine. Brave stays installed; PDF, XML and RSS now open in Chrome too. Only `ipfs://` and `ipns://` still resolve to Brave.

## Removed

Every package below was removed with `pacman -Rns`. The owner chose the first rows; the "idle" rows were removed because nothing used them: no config or data in the home directory, no running clients.

| Group | Packages | Reason |
|---|---|---|
| Browsers | firefox, chromium | Chrome, Brave and Zen cover the need; Firefox sync holds the data |
| Editors and IDEs | visual-studio-code-bin, pycharm-community-edition, micro, cachyos-micro-settings | Sublime, Zed and Neovim remain |
| Notes, tasks | anytype-bin, todoist-appimage, logseq-desktop-bin | Obsidian is the vault in use |
| Office, PDF | onlyoffice-bin, okular | LibreOffice stays; Chrome opens PDFs |
| Mail, calendar, chat | thunderbird, korganizer, telegram-desktop | Mailspring stays |
| Media | strawberry, obs-studio | mpv and VLC stay |
| Passwords, VPN | keepassxc, bitwarden, proton-vpn-gtk-app, mullvad-vpn-bin, mullvad-vpn-daemon-bin | owner choice; Mullvad's daemon was never enabled, and gnome-keyring is the Secret Service |
| Graphics | gimp, inkscape, blender, cachyos-benchmarker | cachyos-benchmarker requires blender |
| Tools | meld, yazi | owner choice |
| Infrastructure as code | terraform, pulumi | OpenTofu stays |
| Bar and AUR helpers | waybar, claudebar, pamac-aur, libpamac-aur, shelly, hyfetch | Noctalia is the bar; yay and paru stay |
| Idle databases | mongodb-bin, mongosh-bin, mongodb-compass-bin, mariadb, valkey | no clients and about 450 MB of RAM held; MongoDB and Valkey were empty, MariaDB held one database named `dev` (see open items) |
| Idle cloud tools | ansible, azure-cli, aws-cli-v2, act | no credentials directory, no shell history |
| Idle desktop tools | dbeaver, copyq, mission-center, kdiskmark | never launched |
| Caches and build output (2026-11-26, user files only) | paru and yay build clones, npm, pnpm, uv (unused entries), go and sccache caches, Brave's cache directory, `.next` and `.mypy_cache` folders in projects, `/tmp` pytest directories, Docker build cache | about 15 GB (80 to 66 GB used); every item regenerates on the next build or install. Not touched: Chrome's live cache, `node_modules`, virtualenvs, Playwright browsers, the pnpm store, Hugging Face models, the Trash |
| Idle servers | sddm, netctl, fail2ban, nginx, prometheus, dnscrypt-proxy, nfs-utils, gitlab-runner | none enabled; greetd is the login manager |
| 32-bit libraries | lib32-mesa, lib32-opencl-mesa, lib32-vulkan-radeon, lib32-libxcrypt-compat | no Steam or Wine |
| Fonts | ttf-meslo-nerd, ttf-jetbrains-maple-mono-nf-xx-xx, ttf-jetbrains-maple-mono-xx-xx-ht, ttf-fragment-mono, otf-fragment-mono, ttf-bitstream-vera | no config references them |
| Local AI | ollama, ollama-rocm, ollama-vulkan, hip-runtime-amd, hipblas, rocblas, rocsolver, rocminfo, rocm-smi-lib, openai-codex | no models installed, no clients |
| Upwork desktop app (2026-12-09) | upwork, upwork-wayland, asar, and with them flameshot, libappindicator, libxcrypt-compat and glib 1.2.10 | owner choice. App data, the patched copy, the `yay` build cache, the launchers, the local PKGBUILD and the package list entry were deleted too |

## Installed

| Package | Source | Note |
|---|---|---|
| zen-browser-bin | CachyOS repo | Firefox-based browser, installed 2026-11-11 |
| stremio | AUR | The Qt client (4.4.183); it replaced stremio-linux-shell, which stopped starting (see the libplacebo row below) |
| llmfit, and llama.cpp builds under `~/.local/share/llama.cpp` | repo, download | local models again, without Ollama: [`05-ai/local-models/`](../../05-ai/local-models/README.md) |
| visual-studio-code-bin, telegram-desktop, aws-cli, openai-codex, openai-codex-voice | AUR, repo | installed again after the trim above removed several of them |
| zcode, codesight, flatpak, fuseiso, yt-dlp, electron44 | AUR, repo | newly explicit; electron44 is the runtime Mailspring uses. Removed meanwhile: graft |

## Kept on purpose

| Package | Why |
|---|---|
| vlc, cpu-x, kubectl, k9s, helm, minikube | owner choice |
| gnome-text-editor, qview | hard dependencies of `cachyos-hypr-noctalia`, the desktop meta-package |
| opentofu | the one infrastructure-as-code tool |

A few small tools were marked as explicitly installed before the removals so the dependency sweep would not take them: whois, systemd-resolvconf, xorg-xauth, perf, lsof, 7zip, bc, time, zenity, dos2unix, xorg-xrandr, wireguard-tools, qt6-imageformats, gst-plugins-base and gst-plugins-good.

## Services and runtimes

| Item | State |
|---|---|
| Root Docker daemon (`docker.service`, `docker.socket`, `containerd.service`) | disabled; the rootless daemon is the one in use |
| mongodb, mariadb, ollama services | disabled with their packages |
| Node.js | 26 is the default through nvm, with 24 installed beside it, so `.nvmrc` files naming 26 work |
| PostgreSQL | 18 with pgvector; demo database in [`06-tools/pgvector-demo/`](../../06-tools/pgvector-demo/README.md) |

## Configuration changes

| Change | File | Reason |
|---|---|---|
| `render.cm_auto_hdr = 0` | `hypr/config/look.lua`, `variables.conf` | entering fullscreen on Brave or Chrome forced an HDR modeset on the DisplayPort monitor and blanked the screen |
| `misc.allow_session_lock_restore = true` and `hypr/scripts/lock.sh` | `look.lua`, `variables.conf`, `hypridle.conf`, `keybinds.*` | waking the monitor after a long DPMS-off removes and re-adds the output, which aborts `hyprlock` and left the permanent lock-crashed screen |
| `special_scale_factor` removed from `dwindle` and `master` | `look.lua`, `variables.conf` | deprecated in Hyprland 0.57 and already inert |
| libplacebo 7.387.0 and mpv 0.42.0 upgraded together | pacman | Stremio failed to start with `libplacebo.so.387` not found: Arch's ffmpeg wanted `.387` while the CachyOS libplacebo and mpv provided `.360`. `ldd` now reports nothing missing for mpv, ffmpeg, libmpv and stremio |
| `polkit/49-noctalia-greeter-sync.rules`, installed by hand to `/etc/polkit-1/rules.d/` | `01-system/cachyos/polkit/` | `shell.greeter_sync.auto_sync = true` in Noctalia's settings runs `pkexec noctalia-greeter-apply-appearance --sync` on every appearance change, and the shipped policy for `org.noctalia.greeter.sync-appearance` is `auth_admin` with no caching, so each change asked for the password (the only polkit action in the journal). The rule answers yes for that one action for a `wheel` member in an active local session; every other action still asks. It is root-owned, so `install.sh` does not link it; the command is in `fresh-setup.md` |
| `polkit/49-cachyos-package-installer.rules`, installed by hand to `/etc/` (2026-12-11) | `01-system/cachyos/polkit/` | owner choice: the CachyOS Package Installer asked for a password on every install, removal and update. Answers its five polkit actions; every other polkit action and `sudo` still ask. A sudoers drop-in for passwordless pacman, added the same day, was dropped on 2026-12-19 because the agents on this machine could use it to get root |
| OpenClaw 2026.12.15 added as a user service (loopback only, sandbox image built with rootless Docker); `openrouter-activate` added (2026-12-19) | `05-ai/agents/` | owner asked for OpenRouter, Hermes Agent and OpenClaw; details in [`05-ai/agents/README.md`](../../05-ai/agents/README.md) |
| `ai` router (task kind to agent and model, with fallback), `ai doctor`, `ai update openclaw`; free GLM preset with a free-router fallback and a free vision model for Hermes and OpenClaw; OpenClaw updated to 2026.12.16; topgrade step for OpenClaw; Claude Code GitHub plugin switched off (2026-12-21) | `05-ai/agents/`, `01-system/topgrade/`, `05-ai/claude-code/` | owner asked for a multimodal, multi-agent setup with automatic model switching; details in [`05-ai/agents/README.md`](../../05-ai/agents/README.md) |
| Hub `agentic-ai-local-dev-setup/` added at the repository root: 17 chapters in six parts, plus `inventory/` generated by `scripts/snapshot.py` from the live machine with secrets, the home directory, host names and trusted project paths removed (2026-12-21) | `agentic-ai-local-dev-setup/`, `tools/tests/test_agentic_snapshot.py` | owner asked for one folder with the explanations, steps, configs, variables, skills, providers and commands of every agent and local model; see [`agentic-ai-local-dev-setup/README.md`](../../agentic-ai-local-dev-setup/README.md) |
| GitHub SSH over port 443 in `~/.ssh/config` (2026-12-21, on the machine only, not tracked) | `07-networking/ssh/README.md`, `01-system/topgrade/README.md` | Topgrade's Oh My Zsh, Git repositories, Claude Code Plugins and hyprpm steps failed together: port 22 to github.com timed out while `~/.gitconfig` rewrites https to ssh. Port 443 authenticated with the existing key |
| Empty session at login (2026-12-02): `scripts/workspace-layout.sh` is no longer started from `autostart.lua` or `autostart.conf` | `02-desktop/hyprland/hypr/` | by choice, nothing opens at login and no workspace is pre-filled; the only app that starts is Mailspring, tray-only (`mailspring --background`, from `~/.config/autostart/Mailspring.desktop`). The script (Chrome, terminal, Zed, Spotify on workspaces 1 to 4) stays in the repo for running by hand; the Hyprland README says how to hook it back in |
| `"restore_on_startup": "last_session"` | `04-editors/zed/settings.json` | makes Zed's reopen-the-last-session behaviour explicit, so Zed lands where you left off whenever it is started |
| topgrade: `no_self_update` removed; `self_update` and `claude_code` added to `disable` | `01-system/topgrade/topgrade.toml` | topgrade 18 rejects the whole file on the old key, so every setting was being ignored. Both tools are pacman packages that paru updates |
| topgrade: built-in `antigravity_ide` step replaced by a custom command that retries once on exit 134 | `01-system/topgrade/topgrade.toml` | `antigravity-ide --update-extensions` (1.107.0) sometimes aborts while exiting (`v8::ToLocalChecked Empty MaybeLocal`), 3 times in 72 terminal runs, which marked the step FAILED although the update had finished |
| The llama.cpp wrappers adopted; Mailspring's autostart entry seeded | `manifest.conf` | they existed only on the machine, so a fresh install would have lost them |

## Open items

| Item | Detail |
|---|---|
| `/var/lib/mysql` | MariaDB's data directory still holds a database named `dev`; delete it only after confirming it is unwanted |
| Rootless Docker unit | `~/.config/systemd/user/docker.service` carries a `PATH` frozen at setup time with stale entries; regenerate it with `dockerd-rootless-setuptool.sh install` |
| Upwork packages (needs root) | their user files are deleted, but the packages stay installed until `sudo pacman -Rns upwork-wayland upwork asar` runs; refresh the host snapshot afterwards |
| Pacman package cache (needs root) | `/var/cache/pacman/pkg` held 3.5 GB; `sudo paccache -rk1` keeps one version of each package and `sudo paccache -ruk0` drops packages that are no longer installed |
| `~/Downloads/squashfs-root` | 779 MB extracted AppImage (AutoClaw2) with its own launcher; left in place because it looks like something that is still run, delete it if it is not |

## Undo

Reinstall any group with `sudo pacman -S --needed` and the names from the table above. The hardware-specific local AI set is still described in [`packages/ai.txt`](packages/ai.txt) and [`05-ai/ollama/`](../../05-ai/ollama/README.md).
