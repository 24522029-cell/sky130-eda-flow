#!/usr/bin/env bash
# KLayout: keep an existing install if it is new enough; otherwise install the official .deb.
# Ubuntu's apt klayout is old and often cannot run the sky130 macros.
source "$(dirname "$0")/lib.sh"
CHECK_ONLY=0; [ "${1:-}" = "--check" ] && CHECK_ONLY=1
ver_ge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }  # $1 >= $2
cur="$(klayout -v 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1 || true)"
if [ -n "$cur" ] && ver_ge "$cur" "$KLAYOUT_MIN_VERSION"; then log "klayout $cur OK (>= $KLAYOUT_MIN_VERSION)"; exit 0; fi
[ $CHECK_ONLY -eq 1 ] && die "klayout is '${cur:-missing}', need >= $KLAYOUT_MIN_VERSION"
. /etc/os-release
case "$VERSION_ID" in
  22.04) d=Ubuntu-22;; 24.04|25.*|26.*) d=Ubuntu-24;;
  *) die "unsupported Ubuntu $VERSION_ID; install klayout manually from https://www.klayout.de/build.html";;
esac
deb="klayout_${KLAYOUT_VERSION}-1_amd64.deb"
url="https://www.klayout.org/downloads/$d/$deb"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
log "downloading $url"
curl -fL -o "$tmp/$deb" "$url" || die "download failed. Get the .deb for your Ubuntu from https://www.klayout.de/build.html then: sudo apt install ./<file>.deb"
$SUDO apt-get install -y "$tmp/$deb"
klayout -v
