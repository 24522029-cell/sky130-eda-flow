#!/usr/bin/env bash
# Environment: hook env/sky130.env into ~/.bashrc, give xschem/ngspice their PDK startup files if absent.
source "$(dirname "$0")/lib.sh"
hook_bashrc
set +e; source "$FLOW_ROOT/env/sky130.env"; set -e
[ -n "${PDK_ROOT:-}" ] || die "PDK_ROOT not found; install the pdk module first"
mkdir -p "$HOME/.xschem"
x="$PDK_ROOT/sky130A/libs.tech/xschem/xschemrc"; [ -f "$x" ] && [ ! -f "$HOME/.xschem/xschemrc" ] && { cp "$x" "$HOME/.xschem/xschemrc"; log "xschemrc copied"; }
s="$PDK_ROOT/sky130A/libs.tech/ngspice/spinit";  [ -f "$s" ] && [ ! -f "$HOME/.spiceinit" ]        && { cp "$s" "$HOME/.spiceinit"; log ".spiceinit copied"; }
log "open a new shell or: source $FLOW_ROOT/env/sky130.env"
