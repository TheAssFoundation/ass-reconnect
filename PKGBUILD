pkgname=ass-reconnect
pkgver=0.1.1
pkgrel=1
pkgdesc='Restore previously connected trusted Bluetooth devices on graphical login'
arch=('any')
license=('MIT')
depends=('bluez' 'python-gobject' 'systemd')
checkdepends=('dbus')
source=(reconnect.py ass-reconnect.service test_reconnect.py test_bus.py LICENSE)
sha256sums=(
    '2dbee62ad4b32c5b1b88d8e27e8da134eb3260f99dceafca8a509737d300e8a5'
    '5c65660785a83fc4151e652d15d996fb2acb2cff09932ae3d98ddf1d3f21698b'
    '2f1b720ae3e033a3dd33fb39f0b64ca70e8cf909587a38527ae90ae0ca73a16d'
    '6c78266083d18a604b886e2311eace34f8a9fbf1e6f3725363ec47c3d09e424c'
    'a9ef3d2c6b2ab2897bb0c006ff77e21f66847cfbba22c16af7112860c82f6f52'
)

check() {
    python -B -m unittest -v test_reconnect
    dbus-run-session -- python -B test_bus.py
}

package() {
    install -Dm644 reconnect.py "$pkgdir/usr/lib/$pkgname/reconnect.py"
    install -Dm644 ass-reconnect.service "$pkgdir/usr/lib/systemd/user/ass-reconnect.service"
    install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
