---
title: Hyprland and Noctalia
part: "02"
chapter: "01"
topic: hyprland
versions: [hyprland, hypridle, hyprlock, hyprsunset, noctalia, noctalia-greeter, uwsm, hyprspace-pin]
last_verified: 2026-10-29
status: current
sources:
  - https://hypr.land/news/26_lua/
  - https://wiki.hypr.land/
  - https://docs.noctalia.dev/
  - https://github.com/hyprwm/Hyprland
---

# Hyprland + Noctalia

CachyOS/Arch Wayland desktop: Hyprland compositor with Noctalia as the shell
(bar, launcher, clipboard history, control center), which replaces Waybar, wofi and mako.

The manifest installs `hyprland-shortcuts.md` at `~/Documents/hyprland-shortcuts.md`.

## Version and config-format hold (read first)

| | Version | Config the tracked tree targets |
|---|---|---|
| This machine and the CachyOS v3 repo | Hyprland <!-- v:hyprland -->0.57.2<!-- /v --> | Lua `hyprland.lua` plus `config/*.lua` (the `.conf` tree is kept for 0.56.x) |
| Arch `extra` and upstream | Hyprland <!-- v:hyprland:upstream -->0.57.0<!-- /v --> (2026-10-28) | **Lua only** (`hyprland.lua`); the hyprlang parser was removed |

Hyprland 0.57.0 no longer reads `.conf` files: with only `hyprland.conf` it ignores the whole `hypr/config/` tree and writes a default Lua config. CachyOS now ships 0.57.0 as well (`cachyos-extra-v3`, 2026-10-29). The tracked Lua port, [`hypr/hyprland.lua`](hypr/hyprland.lua) with its `config/*.lua` modules, passed `--verify-config` on 0.56.2 and 0.57.0 and a nested 0.57.0 run; the machine runs <!-- v:hyprland -->0.57.2<!-- /v --> on it since 2026-10-29 (constraint `hyprland-lua` in [`versions.yaml`](../../versions.yaml)); the `IgnorePkg` hold was lifted. Hyprspace does not build on 0.57.0, so `Super+H` does nothing there until it does. The migration steps and the hyprlang-to-Lua mapping are in [`lua-migration.md`](lua-migration.md). `hypridle.conf` and `hyprlock.conf` stay hyprlang on 0.57; only the compositor config moved.

`hyprctl dispatch 'hl.dsp...'` (the Lua dispatcher API, available from 0.55) only works when Hyprland loaded a Lua config. With the tracked `.conf` it answers "Invalid dispatcher". The scripts that dispatch (`minimize.sh`, `restore.sh`, `launcher-open.sh`, `dpms.sh` for hypridle) therefore go through `scripts/hypr-dispatch.sh`, which tries the Lua form and then the legacy form (`movetoworkspacesilent`, `movecursor`, `dpms`; names checked in the v0.56.2 source), so they work before and after the migration.

```text
hyprland/
├── hyprland-shortcuts.md          → ~/Documents/hyprland-shortcuts.md
│                                  # Full keybind cheat sheet, maintained by hand
│                                  #   in step with keybinds.conf (no generator exists);
│                                  #   compare the two whenever a bind changes.
├── KDE-REMOVAL.md                 # How the full KDE/Plasma desktop environment
│                                  #   was removed from this originally dual-DE
│                                  #   CachyOS install, landmines hit (a hard
│                                  #   Dolphin dependency, an active login manager),
│                                  #   the SDDM switchover, and why a blind orphan
│                                  #   sweep at the end would have broken things
│                                  #   this setup actually depends on. Read before
│                                  #   ever running `pacman -Rns $(pacman -Qtdq)`
│                                  #   on this machine.
├── sddm/
│   ├── hyprland.conf              → /etc/sddm.conf.d/hyprland.conf (optional preset)
│   │                              # Only needed if using SDDM instead of the
│   │                              #   active greetd + noctalia-greeter login
│   │                              #   manager, see KDE-REMOVAL.md. Presets
│   │                              #   one UWSM-managed Hyprland session and an
│   │                              #   X11 greeter; does NOT enable autologin.
│   ├── sddm.conf                  # Reference SDDM base configuration
│   └── sessions/
│       └── hyprland-uwsm.desktop  → /usr/local/share/wayland-sessions/
│                                  # Limits SDDM to the UWSM-managed Hyprland session.
├── uwsm/
│   └── env                        → ~/.config/uwsm/env (linked via manifest.conf)
│                                  # Session environment: BROWSER=google-chrome-stable, cursor
│                                  #   theme (Bibata-Modern-Ice), Qt/Electron
│                                  #   Wayland hints, PATH, and NVM initialization.
├── satty/
│   └── config.toml                → ~/.config/satty/config.toml (linked via manifest.conf)
│                                  # Satty GTK4/OpenGL screenshot annotator config
│                                  #   paired with grim + slurp in scripts/screenshot.sh.
├── mimeapps.list                  → ~/.config/mimeapps.list (seeded via manifest.conf)
│                                  # Default applications: Google Chrome for web, PDF and
│                                  #   XML, Sublime Text for text and source files, Swash
│                                  #   for images, Mailspring for mail. `./install.sh pull`
│                                  #   captures a default changed on the machine.
├── swash/
│   └── settings.ini               → ~/.config/swash/settings.ini (seeded via manifest.conf)
│                                  # Swash screenshot editor preferences.
├── qt6ct/
│   └── qt6ct.conf                 → ~/.config/qt6ct/qt6ct.conf (seeded via manifest.conf)
│                                  # Qt theming selected by QT_QPA_PLATFORMTHEME=qt6ct in
│                                  #   uwsm/env. colors/noctalia.conf beside it is Noctalia
│                                  #   template output and is not tracked.
├── hypr/                          → ~/.config/hypr/
│   ├── hyprland.conf              # entry point, sources everything below
│   ├── hyprlock.conf, hypridle.conf
│   ├── config/
│   │   ├── autostart.conf         # exec-once list, session infrastructure ONLY:
│   │   │                          #   hyprpm reload, Noctalia via the watchdog
│   │   │                          #   script below, cliphist, dbus/systemd env
│   │   │                          #   import, hypridle, theme-border-watch. No
│   │   │                          #   applications: the session comes up on an
│   │   │                          #   empty workspace by design. Retired lines
│   │   │                          #   (hyprpaper, fcitx5, mako, nm-applet, wob)
│   │   │                          #   are kept commented with the reason.
│   │   ├── keybinds.conf          # all bindd/bindr/bindm binds
│   │   ├── colors.conf            # palette variables, kept as Catppuccin-shaped
│   │   │                          #   names ($mauve, $text, $surface0, ...) but
│   │   │                          #   the *values* are live-synced from Noctalia's
│   │   │                          #   active theme by sync-theme-border.sh, so
│   │   │                          #   whatever hex is here reflects the palette
│   │   │                          #   selected in Noctalia at snapshot time, not
│   │   │                          #   necessarily Catppuccin or Jade specifically.
│   │   ├── variables.conf         # gaps + borders. border_size=2. Both
│   │   │                          #   col.active_border (alpha ee) and
│   │   │                          #   col.inactive_border (alpha aa, visible,
│   │   │                          #   one step down, NOT invisible) are synced
│   │   │                          #   to Noctalia's accent as a 45deg gradient.
│   │   │                          #   gaps_out is 4,0,0,0 (top only): windows
│   │   │                          #   sit flush to the screen on three sides,
│   │   │                          #   gaps_in=4 separates them from each other,
│   │   │                          #   and the top gap clears the bar.
│   │   ├── windowrules.conf       # window/layer rules incl. blur/xray for Noctalia + wofi
│   │   ├── plugins.conf           # `plugin:...` config for hyprpm-managed plugins
│   │   │                          #   (Hyprspace and dynamic-cursors), see
│   │   │                          #   "Plugins" below. The
│   │   │                          #   plugins themselves are NOT installed by
│   │   │                          #   copying this repo; hyprpm manages those
│   │   │                          #   separately (see Install).
│   │   ├── defaults.conf          # terminal/filemanager/applauncher variable defaults
│   │   ├── animations.conf, decorations.conf, input.conf,
│   │   │   monitor.conf, environment.conf
│   └── scripts/
│       ├── hypr-dispatch.sh           # Runs one dispatch in the Lua form, then the legacy form.
│       │                              #   Used by the scripts below; see "Version and config-format hold".
│       ├── dpms.sh                    # dpms.sh enable|disable, called by hypridle.conf
│       ├── lock.sh                    # Runs hyprlock and relaunches it if it dies without
│       │                              #   unlocking; hypridle and Super+L call it. See "Fullscreen
│       │                              #   blank and the lock-screen crash" in Notes.
│       ├── minimize.sh, restore.sh, screenshot.sh
│       ├── workspace-layout.sh        # Opens Chrome, terminal, Zed and Spotify on workspaces 1 to 4.
│       │                              #   Kept but NOT started at login; see "Startup" in Notes.
│       ├── volume.sh                  # PipeWire/wpctl volume control with 150% boost ceiling
│       ├── nightlight-temperature.sh  # Scroll wheel handler (2500–6500 K in 250 K steps)
│       ├── noctalia-watchdog.sh       # Runs `noctalia` in a restart-on-crash loop.
│       │                              #   Deliberately NOT a systemd --user service:
│       │                              #   apps launched from Noctalia's own launcher
│       │                              #   inherit its cgroup, and Chromium's sandbox
│       │                              #   cannot tolerate living inside a systemd
│       │                              #   service scope, every Chrome/Brave launch
│       │                              #   from the launcher crashed instantly with
│       │                              #   SIGSEGV when Noctalia ran as
│       │                              #   noctalia.service (confirmed via
│       │                              #   coredumpctl). This plain restart loop
│       │                              #   gives the same crash-resilience without
│       │                              #   that problem.
│       ├── launcher-open.sh           # Super+Space target. Opening the launcher
│       │                              #   while the cursor rests over a bar widget
│       │                              #   (e.g. media) triggers that widget's
│       │                              #   hover-preview panel, which force-closes
│       │                              #   the launcher within ~1s since Noctalia's
│       │                              #   panels are mutually exclusive, confirmed
│       │                              #   reproducible. This moves the cursor to
│       │                              #   screen center first so nothing can steal
│       │                              #   the panel slot.
│       ├── toggle-bar.sh              # Super+B: hides the bar *and* drops its
│       │                              #   blur decoration (bar-hide alone still
│       │                              #   left a frosted-glass strip behind).
│       ├── nightlight-toggle.sh       # Bar nightlight icon action. Noctalia's own
│       │                              #   gamma engine has a confirmed upstream bug
│       │                              #   (force can't be toggled back off), so this
│       │                              #   drives `hyprsunset` directly instead  - 
│       │                              #   process running/not-running is the only
│       │                              #   state, nothing to get stuck. Also rewrites
│       │                              #   the bar icon's glyph (moon-off/moon-stars)
│       │                              #   and hot-reloads Noctalia to reflect it.
│       ├── sync-theme-border.sh       # Reads Noctalia's active theme (custom
│       │                              #   palette JSON, community palette, or
│       │                              #   builtin) and writes its primary/secondary
│       │                              #   accent into colors.conf + variables.conf,
│       │                              #   so window borders always match the bar's
│       │                              #   item border color.
│       ├── nightlight-theme-sync.sh    # Flips 03-terminal/editor colour schemes to
│       │                              #   match the night light state.
│       ├── noctalia-restore.sh         # Puts settings.toml back from the repo,
│       │                              #   or from any commit/tag. Stops Noctalia
│       │                              #   first (a restore under a running
│       │                              #   instance is overwritten from memory),
│       │                              #   validates the TOML and refuses a config
│       │                              #   whose panel_anchor_bar names no bar,
│       │                              #   writes atomically, and restarts via
│       │                              #   hyprctl so the cgroup stays right.
│       │                              #   `--list` shows the restore points.
│       └── theme-border-watch.sh      # inotify-watches settings.toml's [theme]
│                                      #   block and re-runs sync-theme-border.sh
│                                      #   whenever it changes, autostarted, keeps
│                                      #   window borders and bar colors in lockstep
│                                      #   with no manual step.
│
└── noctalia/
    ├── palettes/
    │   ├── CatppuccinMocha.json   → ~/.config/noctalia/palettes/
    │   └── ShadesOfJade.json      → ~/.config/noctalia/palettes/
    │           Two custom palettes. Which one is active is whatever
    │           [theme].custom_palette says in state/settings.toml below  - 
    │           check that file rather than assuming from this list.
    ├── state/settings.toml             → ~/.local/state/noctalia/settings.toml
    │       Bar layout and widgets, theme source, plugin enable list, keybinds.
    │       SEEDED, not symlinked: Noctalia rewrites this file itself, both on
    │       upgrade (schema migrations, `config_version` 16 on Noctalia 5.4.0)
    │       and on every change made through its settings GUI. Since June 2026
    │       (all 5.x) its writes go through symlinks, so a link would no longer
    │       be destroyed; the file stays a seed because it also holds machine
    │       state (wallpaper paths, favorites, `/home/kneeraazon` paths) that
    │       should not flow back into git on every change.
    │       `./install.sh status` compares repo against live and
    │       `./install.sh pull` brings live changes in as a reviewable diff  - 
    │       run pull after tuning the bar, or the change only ever exists on
│       this machine. The Obsidian status widget is configured for the
│       `~/Documents/kneeraazon` vault (URI name `kneeraazon`), alongside the
│       AI usage bar widget.
│       See "Bar styling can be reset by an upgrade" below.
    └── dbus-override/fr.emersion.mako.service   → ~/.local/share/dbus-1/services/ (linked)
            User-level override so D-Bus service *activation* launches
            Noctalia instead of mako when something requests
            org.freedesktop.Notifications. Needed because mako ships its own
            dbus-1/services file that respawns it regardless of whether its
            systemd unit or Hyprland exec-once are disabled.
```

## Install

```bash
# 1. Packages (compositor, shell, helpers, fonts): see 01-system/cachyos/packages/
mapfile -t repo_packages < <(awk 'NF && $1 !~ /^#/ && $2 != "(AUR)" {print $1}' \
  ../../01-system/cachyos/packages/desktop.txt ../../01-system/cachyos/packages/fonts.txt)
mapfile -t aur_packages < <(awk 'NF && $1 !~ /^#/ && $2 == "(AUR)" {print $1}' \
  ../../01-system/cachyos/packages/desktop.txt ../../01-system/cachyos/packages/fonts.txt)
sudo pacman -S --needed "${repo_packages[@]}"
aur_helper="$(command -v paru || command -v yay || true)"
if ((${#aur_packages[@]})) && [[ -z "$aur_helper" ]]; then
  echo "Install paru or yay before installing AUR packages" >&2
  exit 1
fi
if ((${#aur_packages[@]})); then
  "$aur_helper" -S --needed "${aur_packages[@]}"
fi

# 2. Config: the repo root installer links hypr/, scripts/, uwsm/env, the
#    Noctalia palettes, the D-Bus mako override, and fontconfig, and seeds
#    Noctalia's settings.toml.
cd ../.. && ./install.sh && ./install.sh status

# 3. Ensure competing user notification/shell units stay disabled:
systemctl --user disable --now mako.service noctalia.service 2>/dev/null || true

# 4. Display manager: greetd + noctalia-greeter is the active login manager on
#    this workstation. If using SDDM instead, install its optional session preset:
# sudo install -Dm644 02-desktop/hyprland/sddm/hyprland.conf /etc/sddm.conf.d/hyprland.conf
# sudo install -Dm644 02-desktop/hyprland/sddm/sessions/hyprland-uwsm.desktop \
#   /usr/local/share/wayland-sessions/hyprland-uwsm.desktop

# 5. Plugins: see "Plugins" below for what each one is and why the fork/commit
#    Valid on Hyprland 0.56.x only (see "Version and config-format hold"). hyprpm builds
#    each plugin against the running Hyprland headers, so run this inside the session.
hyprpm update
hyprpm add https://github.com/KZDKM/Hyprspace 0799be7464fac7ea959b7c6c7809dadd6c21c5aa
hyprpm add https://github.com/VirtCode/hypr-dynamic-cursors
hyprpm enable Hyprspace dynamic-cursors
```

Label: `machine-only`. Proof: `hyprpm list` shows both plugins enabled and `hyprctl plugin list` shows them loaded.

## Plugins

Managed by `hyprpm`, not by copying this repo, `hypr/config/plugins.conf` only
holds their `plugin:...` config keywords, which Hyprland silently ignores until
the matching plugin is actually built and enabled.

| Plugin | What it does | Keybind |
|---|---|---|
| [Hyprspace](https://github.com/KZDKM/Hyprspace) | Workspace overview (GNOME/macOS Mission Control-style) | `Super+H` |
| [dynamic-cursors](https://github.com/VirtCode/hypr-dynamic-cursors) | Cursor tilts with movement, shake-to-find | n/a (mouse-driven) |
| [hy3](https://github.com/outfoxxed/hy3) | Optional i3/sway-style manual tiling layout, alternative to `dwindle` | none, not installed |
| [split-monitor-workspaces](https://github.com/Duckonaut/split-monitor-workspaces) | Optional per-monitor workspace numbering | none, not installed |

Hyprspace was blocked on Hyprland 0.56.x by a moved header until its migration
PR was merged upstream on 2026-10-02. The pinned commit
<!-- v:hyprspace-pin -->0799be7464fac7ea959b7c6c7809dadd6c21c5aa<!-- /v --> (the
former `ImanolBarba/Hyprspace` fork head) is now an ancestor of `KZDKM/Hyprspace`
main, so the fork is no longer needed and `hyprpm add` uses upstream with the
same pin. **Hyprspace does not compile on Hyprland 0.57.0**: that release
removed `m_renderPass` and `m_renderData` from `CHyprRenderer`, and upstream has
no fix yet. Checked on this machine on 2026-10-29 after the move to 0.57.0:
`hyprpm update` fails on Hyprspace and stops before the other plugins, so the
Hyprspace repo was removed (`hyprpm remove Hyprspace`); `dynamic-cursors` then
built, loads, and reads its Lua config (`hyprctl getoption
plugin:dynamic-cursors:mode` prints `tilt`).
The `hy3` plugin is optional and not installed by the baseline.

`hyprexpo` and `hyprgrass` were evaluated and dropped: the hyprexpo forks
checked hit the same broken-header problem (Hyprspace already covers overview
functionality), and hyprgrass (touch gestures) has nothing to do on a machine
with no touchscreen. <!-- UNVERIFIED: the claim that every hyprexpo fork is broken -->

**hy3 and split-monitor-workspaces are optional and not part of the baseline
plugin set**, since activating either changes fundamental interaction
behavior:

- hy3 would be a full alternative layout engine: `general:layout` is still
  `dwindle` in `variables.conf`. Set it to `hy3` to try it.
- split-monitor-workspaces would need every workspace keybind in `keybinds.conf`
  (`Super`+`1-6`, `Shift`+those, `Ctrl`+those, 18 binds) rewritten from
  `workspace`/`movetoworkspace(silent)` to this plugin's own
  `split-workspace`/`split-movetoworkspace(silent)` dispatchers to do
  anything at all. Not done here since that's a decision, not a default.

**The hyprland-plugins repository was removed**, hyprbars title bars clashed
with the minimal aesthetic; borders-plus-plus and hyprfocus are not part of
the baseline plugin set.

**A stale-binary gotcha worth knowing**: if Hyprland's package gets
reinstalled/updated without restarting the compositor, the running process's
`/proc/self/exe` points at a deleted file, and `hyprctl plugin load` fails
for *every* plugin with `cannot make canonical path: No such file or
directory [/proc/self/exe]`, nothing to do with the plugins themselves.
Restart Hyprland (or reboot) to fix it.

## Notes

- **Startup (2026-12-02): an empty session.** Nothing opens at login and no workspace
  is pre-filled: Hyprland starts on an empty workspace 1, and workspaces appear only when
  you use them (the Noctalia bar hides empty ones, `hide_when_empty = true`, and no
  workspace rule is `persistent`). The one app that starts is **Mailspring, tray-only**:
  `~/.config/autostart/Mailspring.desktop` runs `mailspring --background`, so it sits in
  the tray with no window. Nothing in `config/autostart.lua` or `autostart.conf` launches
  an app; their `exec-once` lines are session infrastructure only.

  `scripts/workspace-layout.sh` is kept, but not started. It opens Google Chrome on
  workspace 1, a terminal (Alacritty) on 2, Zed on 3 and native Spotify on 4, one app at
  a time, waiting for each window, through `uwsm app`; apps that are already open are
  left where they are, so it is safe to run by hand: `~/.config/hypr/scripts/workspace-layout.sh`.
  Log: `$XDG_RUNTIME_DIR/hypr-workspace-layout.log`. To start it at every login again, add
  `hl.exec_cmd(d.scripts .. "workspace-layout.sh")` to the `hyprland.start` hook in
  `config/autostart.lua` and `exec-once = ~/.config/hypr/scripts/workspace-layout.sh &` to
  `config/autostart.conf`.

- **Fullscreen blank and the lock-screen crash (2026-11).** Two separate faults
  on the MSI MAG 275QF over DisplayPort, both fixed in `hypr/config/look.lua`
  and `variables.conf`:
  - *Screen goes blank entering fullscreen.* `render:cm_auto_hdr` defaults to
    1, so a fullscreen client that signals HDR or wide gamut (Brave or Chrome
    playing video) makes Hyprland switch the output to HDR. That is a full
    DRM modeset (`drm: Modesetting DP-2` in the Hyprland log), and the link
    retrains for a moment. `cm_auto_hdr = 0` removes the modeset: the same
    fullscreen toggle logged 0 modesets and 0 auto-HDR switches afterwards. The
    monitor reports no HDR support, so nothing is lost.
  - *Waking from a long DPMS-off crashed `hyprlock` and showed the permanent
    lock-crashed screen.* After a long DPMS-off the monitor drops and
    re-announces itself, so `DP-2` is removed and added twice about two seconds
    apart (Qt apps log "There are no outputs"). Hyprland disconnects clients
    that attach to a surface destroyed in that window; `hyprlock` aborts, and
    noctalia is killed too (its watchdog restarts it). A 4 second DPMS-off does
    not trigger it; a 40 second one does, with or without a lock screen.
    `misc:allow_session_lock_restore = true` lets a new lock client take over
    the session, and `scripts/lock.sh` relaunches `hyprlock` after an abort
    (once a second, up to five relaunches after a long run, thirty fast
    failures) and logs each exit to `$XDG_RUNTIME_DIR/hypr-lock.log`. It cannot
    stop the monitor re-announcing itself; the only way to avoid that is to drop
    the DPMS-off step in `hypridle.conf`.
- `dwindle:special_scale_factor` and `master:special_scale_factor` were removed
  because Hyprland 0.57 deprecates them; a special-workspace window measured the
  same size (about 96% of the monitor) with and without them, so nothing changed.
- Noctalia (`noctalia` package, <!-- v:noctalia -->5.5.0<!-- /v -->; a native C++ Wayland shell configured in TOML, not the older Quickshell v4) replaces Waybar, wofi, and
  mako entirely, see `hypr/config/autostart.conf`
  (`scripts/noctalia-watchdog.sh`, not a systemd service, see that script's
  own comments for why) and `hypr/config/keybinds.conf` (`noctalia msg ...`
  IPC calls for launcher, clipboard, bar toggle).
- `hyprland.conf` sources absolute `~/.config/hypr/...` paths, so it works
  regardless of clone location as long as the files land under
  `~/.config/hypr/`.
- Old Waybar/wofi/Quickshell-custom-bar configs are intentionally not
  included here, retired in favor of Noctalia.
- **Night light does not use Noctalia's own gamma engine.** On Noctalia
  5.0.0-beta.10 (2026-08-27) the gamma module could not be turned back off once
  forced on (`nightlight-force-toggle`, `nightlight-disable`, and a config edit
  plus reload all failed, checked in the running Control Center). The code at
  5.4.0 handles force toggling and no upstream issue confirms the bug either way,
  so retest on 5.4.0 before removing the workaround. <!-- UNVERIFIED: bug status on 5.4.0 --> The bar's nightlight widget is a
  `custom_button` wired to `scripts/nightlight-toggle.sh`, which drives
  `hyprsunset` (Hyprland's own dedicated blue-light tool, `pacman -S
  hyprsunset`) as a plain process instead, on = launch it, off = kill it.
  `[nightlight] enabled = false` is set in settings.toml so Noctalia's own
  gamma engine cannot fight it. Click the bar button to toggle; scroll up to
  warm the display and down to cool it in 250 K steps (2500–6500 K). The
  selected temperature persists across toggles, and the widget posts the
  current setting as a short notification.
- **Recovering a reset config is one command:**
  `~/.config/hypr/scripts/noctalia-restore.sh` (add a commit or tag to go
  further back, `--list` to see the options). Do not just `cp` the file into
  place, Noctalia holds the config in memory and writes it back out, so a
  restore under a running instance is undone within seconds.
- **Bar styling can be reset by a Noctalia upgrade, silently.** The 5.0.1
  upgrade (`config_version` 14) rewrote `settings.toml` and put the whole
  `[bar.kneeraazon]` block back to stock: the border hex values, `border_width`,
  `font_family`, `font_weight`, `icon_color`, `widget_spacing`, `scale` and the
  margins all reverted, while the widget list survived, so the bar still looked
  broadly right and the regression went unnoticed. `./install.sh status` now
  reports this as DRIFT on the seeded settings.toml; the fix is to compare
  against the last known-good copy in git (`git log -p --
  02-desktop/hyprland/noctalia/state/settings.toml`) rather than re-tuning by eye.
- **Bar fonts come from packages, not this repo.** `[bar.kneeraazon].font_family`
  and `[widget.clock].font_family` use `JetBrains Mono`, `[shell].font_family`
  and `[widget."tmelik/system-monitor:summary"].font_family` use `DejaVu Sans`,
  and kitty and Alacritty use `FiraCode Nerd Font Mono` (Zed and VS Code use
  `JetBrains Mono`). No config references `JetBrains Maple Mono`.
  If any of those is missing, Noctalia silently falls back to a default sans and
  the bar's metrics shift, `01-system/cachyos/packages/fonts.txt` lists which
  package supplies each.
- **Noctalia 5.4.0 built-ins that overlap this setup.** `[audio] enable_overdrive = true`
  (already set) lifts `volume-up`/`volume-down`/`volume-set` and the OSD to 150 %, so
  the old claim that no setting allows it is out of date. Clipboard history
  (data-control) and `screenshot-region|fullscreen|window|annotate` are built in:
  the `wl-paste --watch cliphist store` autostart and the swash screenshot chain are
  redundant but still work. It has its own lock screen and idle behaviors, so
  `hyprlock`/`hypridle` and Noctalia's lock widgets are two coexisting stacks: do not
  enable both idle chains. Layer namespaces are `noctalia-bar-<bar>`, `noctalia-panel`,
  `noctalia-attached-panel`, `noctalia-notification`, `noctalia-osd`, `noctalia-dock`,
  `noctalia-window-switcher` and `noctalia-wallpaper`; `windowrules.conf` covers only
  three of them, while upstream's Hyprland guide gives one rule that covers all.
  `noctalia config validate` reports legacy keys. Upstream recommends compositor
  autostart (no systemd unit ships) and documents `[shell] launch_apps_as_systemd_services`
  for the cgroup-inheritance problem the watchdog avoids; the watchdog is consistent
  with that. <!-- UNVERIFIED: the Chromium SIGSEGV under a systemd service scope (needs coredumpctl on the machine) -->
- **Window border color tracks Noctalia's theme automatically.**
  `scripts/theme-border-watch.sh` is autostarted and watches
  `settings.toml`'s `[theme]` block; any change re-runs
  `scripts/sync-theme-border.sh`, which pulls the active palette's
  primary/secondary accent and rewrites `colors.conf` + `variables.conf`.
  Change the palette in Noctalia (or switch `custom_palette` between
  `CatppuccinMocha`/`ShadesOfJade`) and window borders follow within a
  second, no manual re-sync needed.
