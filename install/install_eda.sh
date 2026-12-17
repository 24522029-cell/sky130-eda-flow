#!/usr/bin/env bash
# Usage: install_eda.sh [--all | --only a,b,c | --check | --list]
#   modules (in order): apt magic netgen xschem pdk env klayout klayout_pdk verify      opt-in: klayout_conda
# Every module is idempotent. Typical: fresh WSL -> --all ; only the KLayout side -> --only klayout,klayout_pdk,verify
source "$(dirname "$0")/lib.sh"
declare -A MOD=( [apt]=00_apt.sh [magic]=20_magic.sh [netgen]=21_netgen.sh [xschem]=22_xschem.sh [pdk]=40_pdk.sh
                 [env]=45_env.sh [klayout]=30_klayout.sh [klayout_conda]=35_klayout_conda.sh
                 [klayout_pdk]=50_klayout_pdk.sh [verify]=90_verify.sh )
ORDER=(apt magic netgen xschem pdk env klayout klayout_pdk verify)
sel=("${ORDER[@]}"); mode=run
case "${1:-}" in
  --only)  IFS=, read -ra sel <<<"${2:?modules, comma separated}";;
  --check) sel=(klayout verify); mode=check;;
  --list)  printf '%s\n' "${ORDER[@]}" klayout_conda; exit 0;;
  --all|"") ;;
  *) die "usage: $0 [--all|--only a,b|--check|--list]";;
esac
if [ "$mode" = run ] && [ "${sel[0]}" = apt ] && [ -n "$SUDO" ]; then log "sudo needed for apt / make install"; sudo -v; fi
fail=()
for m in "${sel[@]}"; do
  f="$INSTALL_DIR/${MOD[$m]:?unknown module $m}"
  [ -f "$f" ] || { warn "module $m: $f missing, skipped"; continue; }
  log "== $m"
  if [ $mode = check ] && [ "$m" = klayout ]; then args=(--check); else args=(); fi
  # NB: a failing module must not hide behind tee: PIPESTATUS carries its real exit code
  bash "$f" "${args[@]}" 2>&1 | tee -a "$LOG_DIR/$m.log"; rc=${PIPESTATUS[0]}
  [ "$rc" -eq 0 ] || { warn "module $m FAILED (rc=$rc), see $LOG_DIR/$m.log"; fail+=("$m"); }
done
if [ ${#fail[@]} -eq 0 ]; then log "all modules OK"; else die "failed modules: ${fail[*]}"; fi
