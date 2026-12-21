# 07.2 · SSH Connection Helpers

`systemd/user/erke-vps-ssh.service` maintains a persistent SSH multiplexing
(`ControlMaster`) connection to the ERKE Nepal VPS.

- **Status:** Optional reference unit (not linked by `manifest.conf`).
- **Prerequisite:** `~/.ssh/config` must define the `sheesh-vps` host alias,
  `ControlPath`, and key path. Private SSH keys and `~/.ssh/config` host
  details are never stored in this repository.

## Install

Once `sheesh-vps` is configured in `~/.ssh/config` and `~/.ssh/cm` exists:

```sh
mkdir -p ~/.ssh/cm
install -Dm644 07-networking/ssh/systemd/user/erke-vps-ssh.service \
  ~/.config/systemd/user/erke-vps-ssh.service
systemctl --user daemon-reload
systemctl --user enable --now erke-vps-ssh.service
```

## GitHub over port 443

On a network that blocks port 22, every git fetch from GitHub times out when
`~/.gitconfig` rewrites `https://github.com/` to `git@github.com:`. HTTPS and
`ssh.github.com:443` stay reachable. Add this block to `~/.ssh/config`, which is
not tracked here:

```text
Host github.com
    Hostname ssh.github.com
    Port 443
    User git
```

Check it with `ssh -T -o BatchMode=yes git@github.com`. A working setup answers
that you authenticated and that GitHub does not provide shell access. Checked
on 2026-12-21: port 22 timed out, port 443 authenticated with the default key.
