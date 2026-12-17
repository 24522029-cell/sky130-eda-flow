#!/usr/bin/env bash
# Build xschem from source (skipped when 'xschem' is already installed; FORCE=1 rebuilds)
source "$(dirname "$0")/lib.sh"
if have xschem && [ -z "${FORCE:-}" ]; then log "xschem already installed, skipping (FORCE=1 to rebuild)"; exit 0; fi
git_get xschem "$XSCHEM_URL" "${XSCHEM_REF:-}"
build_autotools xschem
