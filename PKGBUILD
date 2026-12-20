# Maintainer: Parch Linux Team
pkgname=parch-grub-fixer
pkgver=2.0.0
pkgrel=2
pkgdesc="Detect Parch Linux installations and repair GRUB or run a full system upgrade"
arch=('any')
url="https://github.com/ParchLinux/parch-grub-fixer"
license=('GPL-3.0-or-later')
depends=(
    'python'
    'python-rich'
    'python-gobject'
    'gtk4'
    'libadwaita'
    'sudo'
    'util-linux'
    'grub'
    'pacman'
)
makedepends=(
    'python-build'
    'python-installer'
    'python-wheel'
    'python-setuptools'
)
source=("$pkgname-$pkgver.tar.gz")
sha256sums=('SKIP')

build() {
    cd "$pkgname-$pkgver"
    python -m build --wheel --no-isolation
}

package() {
    cd "$pkgname-$pkgver"
    python -m installer --destdir="$pkgdir" dist/*.whl
}