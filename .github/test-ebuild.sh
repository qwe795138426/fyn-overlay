#!/bin/bash
set -euo pipefail

# The installed Portage runs in stage3; the other image only supplies the repo tree.
portage_cpv='^sys-apps/portage-[0-9]+(\.[0-9]+)*[a-z]?(_(alpha|beta|pre|rc|p)[0-9]*)*(-r[0-9]+)?$'
if ! portage_installed="$(portageq best_version / sys-apps/portage)" ||
        [[ ! $portage_installed =~ $portage_cpv ]]; then
    printf '%s\n' '::error::Could not verify installed Portage in Gentoo stage3; refusing to fetch.' >&2
    exit 1
fi
printf 'Gentoo stage3 installed Portage: %s\n' "$portage_installed"

require_portage_version() {
    local minimum=$1 policy=$2 eligible
    if ! eligible="$(portageq best_version / ">=sys-apps/portage-${minimum}")" ||
            [[ $eligible != "$portage_installed" ]]; then
        printf '::error::%s: installed %s did not verify against >=sys-apps/portage-%s; refusing to fetch.\n' \
            "$policy" "$portage_installed" "$minimum" >&2
        exit 1
    fi
}

# GLSA 202612-02 rev2 minimum; do not infer that every later revision has the backport.
require_portage_version 3.0.83-r3 'GLSA 202612-02 rev2 minimum'
case $portage_installed in
    sys-apps/portage-3.0.84|sys-apps/portage-3.0.84-r*)
        # Gentoo ebuild 8cd9a91 first attaches the two patches on this release at -r2.
        require_portage_version 3.0.84-r2 '3.0.84 branch backport policy'
        ;;
    sys-apps/portage-3.0.84[_a-z]*)
        printf '::error::No verified 3.0.84 backport mapping for %s; refusing to fetch.\n' "$portage_installed" >&2
        exit 1
        ;;
esac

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
