# 01.1 · CachyOS System Profile

OS-level documentation, package manifests, database loopback drop-ins, and
reproducible local PKGBUILDs for this CachyOS (Arch) workstation.

```text
01-system/cachyos/
├── README.md                 ← you are here
├── setup/                    # 25 numbered chapters (the setup walkthrough)
├── setup.md                  # redirect stub for old links into setup/
├── host-snapshot/            # point-in-time package inventories (pacman -Qe, -Qm)
├── dev-stack.md              # reproducible developer & database stack runbook
├── workstation-changes.md    # what was removed or changed in November 2026, why, and the way back
├── dual-secure-boot.md       # Windows 11 + CachyOS dual boot, Secure Boot, Limine as the single bootloader
├── mariadb-local.cnf         # reference only (MariaDB removed): /etc/my.cnf.d/90-local-dev.cnf, loopback bind
├── bluetooth.sh              # AirPods pairing and Bluetooth diagnostics
├── polkit/                   # rules for /etc/polkit-1/rules.d/: Noctalia greeter sync, CachyOS Package Installer
└── packages/
    ├── desktop.txt           # Hyprland, Noctalia, greetd, portals, audio, GUI apps
    ├── system.txt            # Snapper, UFW, power profiles, security daemons
    ├── fonts.txt             # all font families referenced by desktop/terminal/editor configs
    ├── cli.txt               # Zsh, Starship, Kitty, Alacritty, Rust CLI utilities, uv, paru
    ├── developer.txt         # languages, databases, containers, Kubernetes, cloud & IaC
    ├── ai.txt                # optional Ollama + AMD ROCm/Vulkan recipe (RX 6700 XT / gfx1031); not installed
    └── claude-code-tools.txt # optional CLI tools for token-efficient Claude Code workflows
```

## How it is wired in

The Bluetooth helper is linked into `$HOME` by `manifest.conf`; package
installation and `/etc/` files require root privileges and are not linked:

- **Bluetooth:** run `bluetooth` to scan, pair if necessary, trust and connect
  the workstation's AirPods Pro, whose address is read from
  `~/.config/bluetooth-default-device` (one line, not in this repository). Use `bluetooth pair AA:BB:CC:DD:EE:FF` for
  another device, `bluetooth status` for controller and device state, and
  `bluetooth logs` for recent diagnostics. Put the AirPods into pairing mode
  first. If testing USB power saving, `bluetooth usb-awake` temporarily disables
  autosuspend for the current CSR dongle and prompts for `sudo`; it resets on
  unplug or reboot. Run `./install.sh` according to the root README to install
  the command, or invoke `01-system/cachyos/bluetooth.sh` directly.

- **Baseline packages** (`desktop.txt`, `system.txt`, `fonts.txt`, `cli.txt`)
  are installed during initial setup using the command in the root
  [`README.md`](../../README.md#install).
- **Developer stack** (`developer.txt` and the reference
  `mariadb-local.cnf`) follows [`dev-stack.md`](dev-stack.md).
- **Dual boot and Secure Boot** (Windows 11 installer, firmware keys, Limine signing) follow
  [`dual-secure-boot.md`](dual-secure-boot.md); like the rest of this directory it needs root
  and firmware access, so `manifest.conf` does not link it.
- **Local AI packages** (`ai.txt`) pair with [`05-ai/ollama/README.md`](../../05-ai/ollama/README.md).
  They are not installed on the primary machine (removed 2026-11-12); install them only on request.
- **Password prompts:** `sudo` asks as usual. Only the CachyOS Package Installer is exempt, through
  [`polkit/49-cachyos-package-installer.rules`](polkit/49-cachyos-package-installer.rules), which
  starts with its install command and what it gives up.
- **Point-in-time host snapshot** is recorded in [`system-summary.md`](../../system-summary.md).
