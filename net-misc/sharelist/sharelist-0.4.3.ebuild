# Copyright 2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

DESCRIPTION="Mount and share remote cloud storage services"
HOMEPAGE="https://github.com/reruin/sharelist"
SRC_URI="https://github.com/reruin/sharelist/releases/download/v${PV}/sharelist_linux_amd64.tar.gz -> ${P}-linux-amd64.tar.gz"
S="${WORKDIR}"

LICENSE="MIT"
SLOT="0"
KEYWORDS="~amd64"
QA_PREBUILT="usr/bin/sharelist"

src_install() {
	dobin sharelist
	newinitd "${FILESDIR}/sharelist.init" sharelist
}
