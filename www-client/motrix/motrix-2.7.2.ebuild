# Copyright 2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

RPM_COMPRESS_TYPE=xz
inherit rpm xdg

DESCRIPTION="Download manager for HTTP, FTP, BitTorrent and magnet links"
HOMEPAGE="https://github.com/agalwood/Motrix"
SRC_URI="https://github.com/agalwood/Motrix/releases/download/v${PV}/Motrix-${PV}.x86_64.rpm"
S="${WORKDIR}"

LICENSE="MIT"
SLOT="0"
KEYWORDS="~amd64"
RESTRICT="strip"

RDEPEND="
	app-accessibility/at-spi2-core:2
	dev-libs/expat
	dev-libs/glib:2
	dev-libs/nspr
	dev-libs/nss
	media-libs/alsa-lib
	media-libs/mesa
	net-print/cups
	sys-apps/dbus
	sys-apps/util-linux
	virtual/libudev
	x11-libs/cairo
	x11-libs/gtk+:3
	x11-libs/libX11
	x11-libs/libXcomposite
	x11-libs/libXdamage
	x11-libs/libXext
	x11-libs/libXfixes
	x11-libs/libXrandr
	x11-libs/libXScrnSaver
	x11-libs/libXtst
	x11-libs/libnotify
	x11-libs/libxcb
	x11-libs/libxkbcommon
	x11-libs/pango
	x11-misc/xdg-utils
"
QA_PREBUILT="opt/Motrix/*"

src_prepare() {
	default
	# The upstream launcher repeats each MIME type four times.
	sed -i -e 's|^MimeType=.*|MimeType=application/x-bittorrent;x-scheme-handler/magnet;x-scheme-handler/motrix;|' \
		usr/share/applications/motrix.desktop || die
}

src_install() {
	dodir /opt
	cp -a opt/Motrix "${ED}/opt/Motrix" || die
	dosym -r /opt/Motrix/motrix /usr/bin/motrix
	dodir /usr/share
	cp -a usr/share/{applications,icons,mime} "${ED}/usr/share/" || die
}
