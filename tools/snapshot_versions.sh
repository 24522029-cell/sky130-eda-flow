#!/usr/bin/env bash
# Record what is installed NOW, in versions.env syntax. Run it on the machine where everything works,
# then paste the *_REF lines into install/versions.env and commit.
#   bash tools/snapshot_versions.sh  > versions.snapshot.env
EDA_ROOT="${EDA_ROOT:-$HOME/eda_tools}"
echo "# snapshot $(date -Iseconds) on $(uname -r), $(. /etc/os-release; echo "$PRETTY_NAME")"
for t in magic:MAGIC netgen:NETGEN xschem:XSCHEM open_pdks:OPEN_PDKS; do
  n="${t%%:*}"; V="${t##*:}"; d="$EDA_ROOT/$n"
  if [ -d "$d/.git" ]; then
    echo "${V}_URL=$(git -C "$d" remote get-url origin 2>/dev/null)"
    echo "${V}_REF=$(git -C "$d" rev-parse HEAD)    # $(git -C "$d" log -1 --format=%cs)"
  else
    echo "# $n: no git checkout in $d (installed another way?)"
  fi
done
echo "# --- informational (not pins) ---"
echo "# klayout: $(klayout -v 2>&1 | head -1)"
echo "# ngspice: $(ngspice --version 2>&1 | grep -m1 -i 'ngspice-\|version' )"
echo "# magic  : $(magic --version 2>&1 | head -1)"
echo "# python : $(python3 -V 2>&1)"
echo "# gdsfactory: $(python3 -c 'import gdsfactory;print(gdsfactory.__version__)' 2>/dev/null || echo none)"
echo "# apt: $(dpkg-query -W -f='${Package}=${Version} ' ngspice yosys iverilog gtkwave klayout 2>/dev/null)"
