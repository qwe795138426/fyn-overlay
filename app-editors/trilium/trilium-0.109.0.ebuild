# Copyright 2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

inherit desktop unpacker xdg

DESCRIPTION="Hierarchical note-taking application"
HOMEPAGE="https://github.com/TriliumNext/Trilium"
SRC_URI="https://github.com/TriliumNext/Trilium/releases/download/v${PV}/TriliumNotes-v${PV}-linux-x64.deb"
S="${WORKDIR}"

LICENSE="AGPL-3+"
SLOT="0"
KEYWORDS="~amd64"
RESTRICT="strip"

RDEPEND="
	app-accessibility/at-spi2-core:2
	app-crypt/libsecret
	dev-libs/expat
	dev-libs/glib:2
	dev-libs/nspr
	dev-libs/nss
	media-libs/alsa-lib
	media-libs/mesa
	net-print/cups
	sys-apps/dbus
	virtual/libudev
	x11-libs/cairo
	x11-libs/gtk+:3
	x11-libs/libX11
	x11-libs/libXcomposite
	x11-libs/libXdamage
	x11-libs/libXext
	x11-libs/libXfixes
	x11-libs/libXrandr
	x11-libs/libdrm
	x11-libs/libnotify
	x11-libs/libxcb
	x11-libs/libxkbcommon
	x11-libs/pango
	x11-misc/xdg-utils
"
QA_PREBUILT="opt/Trilium/*"

src_install() {
	dodir /opt
	cp -a usr/lib/trilium "${ED}/opt/Trilium" || die
	dosym -r /opt/Trilium/trilium /usr/bin/trilium
	domenu usr/share/applications/trilium.desktop
	doicon usr/share/pixmaps/trilium.png
}

pkg_postinst() {
	xdg_pkg_postinst
	elog "Before first launch with existing notes, back up your Trilium data."
	elog "Older versions cannot open the upgraded database. Restore the backup to roll back."
	elog "If you use sync, upgrade clients and server together: this version uses protocol 42."
}
