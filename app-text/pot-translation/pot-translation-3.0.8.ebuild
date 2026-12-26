# Copyright 2021-2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

RPM_COMPRESS_TYPE="none"
inherit desktop rpm xdg

DESCRIPTION="A cross-platform software for text translation and recognition"
HOMEPAGE="https://github.com/mlfc666/pot-desktop-webkit41"
SRC_URI="${HOMEPAGE}/releases/download/v${PV}/pot-${PV}-1.x86_64.rpm -> ${P}-1.rpm"

LICENSE="GPL-3+"
SLOT="0"
KEYWORDS="~amd64"
RESTRICT="strip"

# The prebuilt binary uses WebKitGTK 4.1/libsoup 3, despite the old RPM metadata.
# Its GLIBC symbol versions and OpenSSL SONAMEs require the matching ABI.
RDEPEND="
	>=sys-libs/glibc-2.39
	app-text/tesseract
	app-text/tessdata_fast
	dev-libs/glib:2
	dev-libs/libayatana-appindicator
	dev-libs/openssl:0/3
	media-libs/fontconfig
	net-libs/libsoup:3.0
	net-libs/webkit-gtk:4.1
	x11-libs/cairo
	x11-libs/gdk-pixbuf:2
	x11-libs/gtk+:3
	x11-libs/libxcb
	x11-libs/libXrandr
	x11-misc/xdotool
"
QA_PREBUILT="usr/bin/pot"
S="${WORKDIR}"

src_unpack() {
	rpm_src_unpack ${A}
}

src_install() {
	dobin usr/bin/pot
	# Preserve the path offered by previous versions without duplicating the binary.
	dosym -r /usr/bin/pot /opt/pot-desktop/pot

	local res
	for res in 32 128; do
		doicon -s ${res} "usr/share/icons/hicolor/${res}x${res}/apps/pot.png"
	done
	doicon -s 256 usr/share/icons/hicolor/256x256@2/apps/pot.png
	domenu usr/share/applications/pot.desktop
}
