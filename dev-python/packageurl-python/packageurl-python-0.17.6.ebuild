# Copyright 2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

DISTUTILS_USE_PEP517=setuptools
PYTHON_COMPAT=( python3_{12..14} )

inherit distutils-r1 pypi

DESCRIPTION="Parser and builder for Package URLs (purl)"
HOMEPAGE="
	https://github.com/package-url/packageurl-python/
	https://pypi.org/project/packageurl-python/
"

LICENSE="MIT"
SLOT="0"
KEYWORDS="~amd64 ~arm64 ~riscv"

distutils_enable_tests pytest

python_test() {
	# The PyPI sdist omits the specification git submodule.
	local EPYTEST_IGNORE=( tests/test_purl_spec.py )
	epytest
}
