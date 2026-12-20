# Ass Reconnect

A systemd user service for Linux desktops using BlueZ. It remembers which paired, trusted and unblocked devices are connected in the active graphical session. At the next login it calls the standard BlueZ Device1.Connect method for those still eligible and disconnected. It never pairs, trusts, unblocks or powers on hardware. No KDE or audio stack fork is required.

The first login records the current set. On later starts the first retry is due after three seconds. For an available adapter and immediate failures the nominal attempt times are 3, 9, 21, 41, 71 and 111 seconds. A background Connect may occupy multiple slots. The window ends after 150 seconds. Once a connection is observed, a manual disconnect stays disconnected. Missing or unavailable devices expire from the next-login set at the end of the window when the adapter is available. A disconnected device must be connected once to be remembered again. This is a login policy, not continuous link repair. Some peripherals require a physical wake or disconnect from another host.

BlueZ and systemd-logind provide state via the system bus. The service pauses updates during announced shutdown and sleep. It stores hashed adapter and device identifiers in the user state directory with mode 0600 and logs counts and error classes. Connection is measured by BlueZ Connected. Audio routing, codec selection and the active sound output are separate.

## Install on Arch Linux or CachyOS

Review [the AUR recipe](https://aur.archlinux.org/packages/ass-reconnect) and install it with your preferred helper, or build as a normal user with `base-devel` and Git installed.

```sh
git clone https://aur.archlinux.org/ass-reconnect.git
cd ass-reconnect
makepkg -si
```

Enable it for your desktop account. This requires a graphical session that starts `graphical-session.target`, an active Bluetooth service and a powered adapter.

```sh
systemctl --user daemon-reload
systemctl --user enable --now ass-reconnect.service
systemctl --user show -p FragmentPath -p ActiveState ass-reconnect.service
```

Connect a paired, trusted device once and leave it connected at shutdown. The next graphical login will try to restore it. Installation does not change system Bluetooth settings or enable the unit automatically.

### Moving from the original user-local build

After installing the package, check `systemctl --user show -p FragmentPath ass-reconnect.service`. A user-local unit takes priority over the packaged unit. If you used the original linked development unit, run `systemctl --user disable --now ass-reconnect.service` and then `systemctl --user daemon-reload`. Confirm the fragment now points to `/usr/lib/systemd/user/ass-reconnect.service` before enabling it again. Keep any custom unit file backed up if it needs to be moved aside. Both versions use the same saved device list.

## Tests

```sh
python3 -B -m unittest -v test_reconnect
dbus-run-session -- python3 -B test_bus.py
```

The integration fixture simulates a failed connection and successful retry on a private bus. It does not call the system Bluetooth service.

## Verify and roll back

Leave a connected trusted peripheral powered on across a normal restart. After graphical login, check `journalctl --user -b -u ass-reconnect.service -o cat` for the remembered count and the connection result. Verify playback or input with the actual peripheral and verify a deliberate disconnect sticks. A connection already present on startup produces no outbound attempt. To stop and disable the service use `systemctl --user disable --now ass-reconnect.service`. This leaves the pairing and state intact.

## GitHub metrics

[![TheAssFoundation GitHub metrics](https://raw.githubusercontent.com/TheAssFoundation/ass-reconnect/refs/heads/metrics/metrics.svg)](https://github.com/TheAssFoundation)
