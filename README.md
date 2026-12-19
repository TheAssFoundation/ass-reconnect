# Ass Reconnect

A systemd user service for Linux desktops using BlueZ. It remembers which paired, trusted and unblocked devices are connected in the active graphical session. At the next login it calls the standard BlueZ Device1.Connect method for those still eligible and disconnected. It never pairs, trusts, unblocks or powers on hardware. No KDE or audio stack fork is required.

The first login records the current set. On later starts the first retry is due after three seconds. For an available adapter and immediate failures the nominal attempt times are 3, 9, 21, 41, 71 and 111 seconds. A background Connect may occupy multiple slots. The window ends after 150 seconds. Once a connection is observed, a manual disconnect stays disconnected. Missing or unavailable devices expire from the next-login set at the end of the window when the adapter is available. A disconnected device must be connected once to be remembered again. This is a login policy, not continuous link repair. Some peripherals require a physical wake or disconnect from another host.

BlueZ and systemd-logind provide state via the system bus. The service pauses updates during announced shutdown and sleep. It stores hashed adapter and device identifiers in the user state directory with mode 0600 and logs counts and error classes. Connection is measured by BlueZ Connected. Audio routing, codec selection and the active sound output are separate.

## Build and deployment

On Arch or CachyOS run `makepkg --cleanbuild --check` in a clean checkout. The package supplies `/usr/lib/ass-reconnect/reconnect.py` and `/usr/lib/systemd/user/ass-reconnect.service`. Enable it per user with `systemctl --user enable --now ass-reconnect.service` after installation. No package holds are needed.

The development machine uses a user-local copy under `~/.local/bin/ass-reconnect/` with a matching ExecStart path. To switch to the distribution package, disable the user-local unit first with `systemctl --user disable --now ass-reconnect.service`. After installing the package run `systemctl --user daemon-reload`, confirm `systemctl --user show -p FragmentPath ass-reconnect.service` points at `/usr/lib/systemd/user/`, then enable it again. Keep only one instance.

## Verify and roll back

Leave a connected trusted peripheral powered on across a normal restart. After graphical login, check `journalctl --user -b -u ass-reconnect.service -o cat` for the remembered count and the connection result. Verify playback or input with the actual peripheral and verify a deliberate disconnect sticks. A connection already present on startup produces no outbound attempt. To stop and disable the service use `systemctl --user disable --now ass-reconnect.service`. This leaves the pairing and state intact.
