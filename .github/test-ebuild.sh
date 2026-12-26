#!/bin/bash
set -euo pipefail

cd /var/db/repos/fyn-overlay
recipe=$1
[[ $recipe =~ ^[a-z0-9+-]+/[a-zA-Z0-9+_-]+/[a-zA-Z0-9._+-]+\.ebuild$ && -f $recipe ]]
category=${recipe%%/*}
package=${recipe##*/}
atom="=${category}/${package%.ebuild}::fyn-overlay"

mkdir -p /etc/portage/repos.conf
cat >/etc/portage/repos.conf/fyn-overlay.conf <<'REPO'
[fyn-overlay]
location = /var/db/repos/fyn-overlay
masters = gentoo
REPO
# Exercise desktop packages with the X11 and PulseAudio options they require.
case $category/$package in
    app-editors/*|net-im/*|www-client/*|x11-terms/*|app-text/pot-translation-*.ebuild)
        export USE="${USE:-} X pulseaudio harfbuzz gtk"
        ;;
esac
# WebKitGTK's default GStreamer support requires the OpenGL plugin backend.
if [[ $category == app-text && $package == pot-translation-* ]]; then
    mkdir -p /etc/portage/package.use
    echo 'media-libs/gst-plugins-base opengl' > /etc/portage/package.use/ci-pot
fi
export ACCEPT_KEYWORDS='~amd64'
export ACCEPT_LICENSE='*'
# Docker provides the job boundary. Nested Portage sandbox namespaces need extra capabilities.
export FEATURES='-sandbox -usersandbox -network-sandbox -ipc-sandbox -pid-sandbox -mount-sandbox'
export MAKEOPTS='-j2'

if [[ $category == net-wireless && $package == rtw88-* ]]; then
    mkdir -p /etc/portage/package.use
    echo 'sys-kernel/gentoo-kernel-bin -initramfs' > /etc/portage/package.use/ci-kernel
    export USE="${USE:-} dist-kernel"
    emerge --getbinpkg --oneshot sys-kernel/gentoo-kernel-bin
    eselect kernel set "$(find /usr/src -mindepth 1 -maxdepth 1 -type d -name 'linux-*' -printf '%f\n' | sort -V | tail -1)"
fi

# Keep runtime dependency resolution separate from staging the package image.
emerge --getbinpkg --pretend --with-bdeps=y "$atom"
emerge --getbinpkg --oneshot --onlydeps --onlydeps-with-rdeps=n "$atom"
ebuild "$PWD/$recipe" fetch install
image="$(portageq envvar PORTAGE_TMPDIR)/portage/${category}/${package%.ebuild}/image"
[[ -n $(find "$image" \( -type f -o -type l \) -print -quit) ]]
