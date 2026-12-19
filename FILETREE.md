```text
ass-reconnect/
├── .gitignore              # Local build and test output exclusions
├── README.md               # Policy, limitations, installation and rollback
├── SESSION.md              # Validation and deployment history
├── FILETREE.md             # Project inventory
├── LICENSE                 # MIT license
├── PKGBUILD                # Arch package recipe with source checksums
├── ass-reconnect.service   # Per-user graphical login service
├── reconnect.py            # BlueZ and logind monitor and reconnect policy
├── test_reconnect.py       # Deterministic policy tests
├── test_bus.py             # Private D-Bus connection and retry fixture
└── dist-local/             # Local builds, logs and prior source checkpoint
    ├── aur-release/        # Public recipe build evidence
    │   ├── ass-reconnect/  # AUR checkout with PKGBUILD and .SRCINFO
    │   ├── check.log       # Package validation log
    │   └── ass-reconnect-0.1.1-1-any.pkg.tar.zst  # Archive-based build
    ├── 2026-12-19-v0.1.0/  # Original reconnect.py and PKGBUILD
    ├── build-01.log        # First build receipt
    ├── build-02.log        # Candidate build receipt
    ├── ass-reconnect-0.1.0-1-any.pkg.tar.zst  # Original build
    └── ass-reconnect-0.1.1-1-any.pkg.tar.zst  # First local build of 0.1.1
```
