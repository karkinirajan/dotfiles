#!/usr/bin/env bash
# Pair and reconnect the workstation's AirPods, or another Bluetooth device.
set -euo pipefail

# The address stays on the machine, not in this public repository.
DEVICE_FILE=${XDG_CONFIG_HOME:-$HOME/.config}/bluetooth-default-device
DEFAULT_DEVICE=''
if [[ -r $DEVICE_FILE ]]; then
  read -r DEFAULT_DEVICE < "$DEVICE_FILE" || true
fi

usage() {
  cat <<'HELP'
Usage: bluetooth.sh [pair [DEVICE_ADDRESS] | status [DEVICE_ADDRESS] | logs | usb-awake]

  pair       Scan, pair if needed, trust and connect (default action).
  status     Show the controller and the device's pairing/connection state.
  logs       Show recent Bluetooth service and kernel messages.
  usb-awake  Temporarily disable USB autosuspend for the current CSR dongle.

The default device is the address in ~/.config/bluetooth-default-device (the
workstation's AirPods Pro). Supply a Bluetooth address
such as AA:BB:CC:DD:EE:FF to use a different device. To pair AirPods, put both
in their open case and enable pairing mode before running this command. Turn off
Bluetooth on nearby devices if they keep taking the connection.

usb-awake requires sudo, affects only the current 0a12:0001 USB adapter, and
lasts until it is unplugged or the machine restarts. No pairing is removed.
HELP
}

if ! command -v bluetoothctl >/dev/null 2>&1; then
  printf 'bluetoothctl is unavailable; install bluez-utils first.\n' >&2
  exit 1
fi

action=${1:-pair}
case "$action" in
  -h|--help|help) usage; exit 0 ;;
  pair|status)
    if (( $# > 2 )); then usage >&2; exit 2; fi
    device=${2:-$DEFAULT_DEVICE}
    if [[ -z $device ]]; then
      printf 'No device given, and %s does not hold one.\n' "$DEVICE_FILE" >&2
      exit 2
    fi
    if [[ ! $device =~ ^([[:xdigit:]]{2}:){5}[[:xdigit:]]{2}$ ]]; then
      printf 'Invalid Bluetooth address: %s\n' "$device" >&2
      exit 2
    fi
    ;;
  logs|usb-awake)
    if (( $# > 1 )); then usage >&2; exit 2; fi
    ;;
  *) usage >&2; exit 2 ;;
esac

case "$action" in
  status)
    bluetoothctl show
    bluetoothctl info "$device"
    ;;
  logs)
    journalctl -b -u bluetooth --since '10 minutes ago' --no-pager
    journalctl -k -b --since '10 minutes ago' --no-pager | grep -iE 'bluetooth|hci[0-9]' || true
    ;;
  usb-awake)
    # Walk from hci0 to its USB device, not a hard-coded USB port number.
    hci_path=$(readlink -f /sys/class/bluetooth/hci0) || {
      printf 'Bluetooth controller hci0 was not found.\n' >&2; exit 1;
    }
    usb_path=$(dirname "$(dirname "$(dirname "$hci_path")")")
    if [[ ! -r $usb_path/idVendor || ! -r $usb_path/idProduct ]] ||
       [[ $(<"$usb_path/idVendor") != 0a12 || $(<"$usb_path/idProduct") != 0001 ]]; then
      printf 'hci0 is not the expected 0a12:0001 USB dongle; no changes made.\n' >&2
      exit 1
    fi
    printf 'on\n' | sudo tee "$usb_path/power/control" >/dev/null
    printf 'USB autosuspend disabled for this adapter until unplug or reboot.\n'
    ;;
  pair)
    printf 'Turn off Bluetooth on nearby devices that may reconnect to these AirPods.\n'
    printf 'Put the target device in pairing mode. Scanning for 12 seconds...\n'
    bluetoothctl show
    bluetoothctl power on
    # bluetoothctl may exit nonzero when its scan timeout expires; pairing below
    # still gives the actual error if the requested device was not discovered.
    bluetoothctl --timeout 12 scan on || printf 'Scan ended; attempting the specified address.\n' >&2
    info=$(bluetoothctl info "$device" 2>/dev/null || true)
    if ! grep -qE '^[[:space:]]*Paired: yes[[:space:]]*$' <<<"$info"; then
      printf 'Pairing %s; accept any pairing prompt.\n' "$device"
      # Keep a registered agent for the entire pairing operation.
      bluetoothctl --agent KeyboardDisplay --timeout 60 pair "$device"
    else
      printf '%s is already paired; keeping its existing bond.\n' "$device"
    fi
    bluetoothctl trust "$device"
    bluetoothctl --timeout 30 connect "$device"
    bluetoothctl info "$device"
    ;;
esac
