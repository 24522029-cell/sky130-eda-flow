# make install | make verify | make test | make test-drc | make lint | make snapshot
SHELL := /bin/bash
install:        ; bash install/install_eda.sh --all
install-klayout: ; bash install/install_eda.sh --only klayout,klayout_pdk,verify
verify:         ; bash install/90_verify.sh
test:           ; bash tests/run_pcell_tests.sh
test-drc:       ; bash tests/run_pcell_tests.sh --drc
lint:           ; shellcheck -x install/*.sh tools/*.sh tests/*.sh flow/check_cell flow/check_all flow/new_cell flow/netlist flow/run_drc flow/run_lvs flow/run_pex flow/lib/*.sh flow/klayout-sky130 env/sky130.env || true ; python3 -m py_compile tests/*.py tools/*.py klayout/src/*.py
snapshot:       ; bash tools/snapshot_versions.sh | tee versions.snapshot.env
build-lym:      ; python3 tools/build_lym.py
.PHONY: install install-klayout verify test test-drc lint snapshot build-lym
