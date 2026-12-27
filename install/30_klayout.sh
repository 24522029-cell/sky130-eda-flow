#!/usr/bin/env bash
# KLayout with the automatic via tool (>= KLAYOUT_MIN_VERSION): keep an existing install if it is new enough,
# otherwise install the official .deb of klayout.de (Ubuntu's own package is too old).
source "$(dirname "$0")/lib.sh"
CHECK_ONLY=0; [ "${1:-}" = "--check" ] && CHECK_ONLY=1
ver_ge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }  # $1 >= $2
kver() { klayout -v 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1 || true; }
cur="$(kver)"
if [ -n "$cur" ] && ver_ge "$cur" "$KLAYOUT_MIN_VERSION"; then log "klayout $cur OK (>= $KLAYOUT_MIN_VERSION)"; exit 0; fi
[ $CHECK_ONLY -eq 1 ] && die "klayout is '${cur:-missing}', need >= $KLAYOUT_MIN_VERSION"
log "klayout is '${cur:-missing}', need >= $KLAYOUT_MIN_VERSION -> installing $KLAYOUT_VERSION"

give_up() {   # keep the flow usable: the PCells also work with Ubuntu's older KLayout, only the via tool is missing
  warn "$*"
  have klayout || $SUDO apt-get install -y klayout || true
  die "KLayout $KLAYOUT_VERSION was not installed, so the automatic via tool is missing. Download the .deb for your Ubuntu from https://www.klayout.de/build.html, then: sudo apt install ./<file>.deb"
}
. /etc/os-release
case "$VERSION_ID" in
  22.04) d=Ubuntu-22; md5="$KLAYOUT_MD5_22";;
  24.04) d=Ubuntu-24; md5="$KLAYOUT_MD5_24";;
  26.04) d=Ubuntu-26; md5="$KLAYOUT_MD5_26";;
  *) give_up "no official KLayout package for Ubuntu $VERSION_ID";;
esac
deb="klayout_${KLAYOUT_VERSION}-1_amd64.deb"
url="${KLAYOUT_BASE_URL:-https://www.klayout.org/downloads}/$d/$deb"
tmp="$(mktemp -d)"; chmod 755 "$tmp"; trap 'rm -rf "$tmp"' EXIT
log "downloading $url"
curl -fL --retry 3 -o "$tmp/$deb" "$url" || give_up "download failed: $url"
echo "$md5  $tmp/$deb" | md5sum -c --status || give_up "checksum of $deb does not match the one published by klayout.de"
$SUDO apt-get install -y "$tmp/$deb" || give_up "apt could not install $deb"
hash -r; cur="$(kver)"
{ [ -n "$cur" ] && ver_ge "$cur" "$KLAYOUT_MIN_VERSION"; } || die "klayout is still '${cur:-missing}' after the installation; check: which -a klayout"
log "klayout $cur installed"
