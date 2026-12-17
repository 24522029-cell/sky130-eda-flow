#!/usr/bin/env bash
# Build netgen from source (skipped when 'netgen' is already installed; FORCE=1 rebuilds)
source "$(dirname "$0")/lib.sh"
if have netgen && [ -z "${FORCE:-}" ]; then log "netgen already installed, skipping (FORCE=1 to rebuild)"; exit 0; fi
git_get netgen "$NETGEN_URL" "${NETGEN_REF:-}"
build_autotools netgen
