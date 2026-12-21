# Topgrade

`topgrade` updates every supported step it detects: system packages, language
toolchains and package managers, editors, plugins, containers, and other
installed tools. The Arch system step is explicitly set to `paru`, which uses
`pacman` for repository packages and handles AUR packages. The Zsh `upgrade`
command likewise prefers `paru` and falls back to `yay`.

There is no `only` list; Topgrade's detection decides which steps apply. The
Antigravity extension check is disabled because in the installed Topgrade
version, probing `antigravity --version` opens the IDE and returns no version.
The Antigravity CLI step is disabled too: it runs `agy update`, which tries to
overwrite `/usr/bin/agy` and fails because that path is not writable. Both
binaries come from the `antigravity` and `antigravity-cli` packages, which
`paru` already updates in the system step. <!-- UNVERIFIED: the Antigravity probe and `agy update` behaviour are recorded from this host only, not reproducible without the packages --> Helm's native step is replaced by a
conditional custom command: it runs `helm repo update` only when at least one
Helm repository is configured, so a fresh Helm install does not fail every
upgrade with “no repositories found.”
OpenClaw is an npm package in `~/.local`, which Topgrade's own npm step does not
touch, so a custom step runs `ai update openclaw` (see
[`05-ai/agents/README.md`](../../05-ai/agents/README.md)). It installs a newer
version with the system Node, validates the config against it, and restarts the
gateway only when the config is accepted.
Topgrade's built-in self-updater is disabled because Topgrade itself is
installed as an AUR package and is updated by `paru` in the system step.
Confirmation prompts are off (`assume_yes = true`, an owner choice made
2026-11-04): the Arch step runs `paru -Syu --noconfirm`, so every prompt takes
its default answer. Failed steps do not retry automatically. The Zsh
`update`/`upgrade` function matches this: it passes `--noconfirm` to both the
upgrade and the cache cleanup.

## Install

```sh
paru -S --needed topgrade-bin
```

Linked via `manifest.conf` to `~/.config/topgrade.toml`, edit either side.

## Steps that fail together

Oh My Zsh (the `shell` step), Git repositories (`git_repos`), Claude Code
Plugins (`claude_code_plugins`) and hyprpm all fetch from GitHub through git.
When these four fail in one run while every other step passes, check the route
to GitHub before looking at the steps. On 2026-12-21 the cause was port 22 to
`github.com` timing out while HTTPS worked, with `~/.gitconfig` rewriting
`https://github.com/` to `git@github.com:`. The fix is the port 443 host block
in [`07-networking/ssh/README.md`](../../07-networking/ssh/README.md).

Re-run only those steps, keeping the output for reading afterwards:

```sh
topgrade --only shell git_repos claude_code_plugins hyprpm 2>&1 | tee ~/.cache/topgrade-recheck.log
```

The `.pacnew` notice at the end of a run is separate. It lists files that
pacman left beside a config because the original was removed or edited. The
three under `/etc/apparmor.d/` date from 2026-12-11 and do nothing while
AppArmor is disabled.
