#!/usr/bin/env bash
# Build magic from source (skipped when 'magic' is already installed; FORCE=1 rebuilds)
source "$(dirname "$0")/lib.sh"
if have magic && [ -z "${FORCE:-}" ]; then log "magic already installed, skipping (FORCE=1 to rebuild)"; exit 0; fi
git_get magic "$MAGIC_URL" "${MAGIC_REF:-}"
build_autotools magic
