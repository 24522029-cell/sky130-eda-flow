#!/usr/bin/env bash
# bash tests/run_pcell_tests.sh [--drc]
#   1) geometry self-checks (via rules, FET variant markers)   2) PCell sweep report (+ real DRC with --drc)
# Reports: ~/eda/pcell_report/report.md (system klayout), ~/eda/pcell_report_conda/ (conda klayout, Mabrains PCells)
cd "$(dirname "$0")/.." || exit 1
source env/sky130.env
D=0; [ "${1:-}" = "--drc" ] && D=1
rc=0
echo "== geometry self-checks"
klayout -b -r tests/via_geom_check.py        || rc=1
klayout -b -r tests/fet_variants_check.py    || rc=1
echo "== PCell sweep (system klayout)"
klayout -b -r tests/pcell_test_all.py -rd out="$EDA_ROOT/pcell_report" -rd drc=$D || rc=1
if [ -x "$EDA_ROOT/conda-klayout/bin/klayout" ]; then
  echo "== PCell sweep (conda klayout: Mabrains PCells via gdsfactory)"
  bash flow/klayout-sky130 -b -r tests/pcell_test_all.py -rd out="$EDA_ROOT/pcell_report_conda" -rd drc=$D || rc=1
fi
echo "Reports: $EDA_ROOT/pcell_report*/report.md"; exit $rc
