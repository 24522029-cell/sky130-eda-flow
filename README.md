# sky130-eda-flow

Complete, reproducible SKY130 analog/custom layout flow on **WSL2 (Ubuntu)**:
xschem + ngspice + magic + netgen + KLayout, with an installer, environment loader,
pure-Python KLayout PCell libraries (devices + all routing vias) and a one-command DRC / LVS / PEX / post-layout check.

```
install/   modular installer (apt, magic, netgen, xschem, open_pdks sky130A, env, klayout, klayout PDK, verify)
env/       sky130.env  -> PDK_ROOT, KLAYOUT_PATH, PATH (sourced from ~/.bashrc)
klayout/   sky130_fa/pymacros: libraries SKY130_FA (nfet/pfet 1.8 V, lvt/hvt, 5 V) and SKY130_VIA (mcon, via..via4, licon*, via_stack)
flow/      check_cell, check_all (KLayout DRC+LVS, magic DRC/extract, netgen LVS, ngspice pre/post-layout)
designs/   inv, fa_tg (transmission-gate full adder) : GDS, schematics, testbenches, .conf
tests/     PCell sweep + DRC, geometry checks, ngspice smoke
tools/     snapshot_versions.sh, publish.sh, klayout_gui_diag.sh, build_lym.py
windows/   set_klayout_path.ps1 (only if you run KLayout on Windows)
docs/      install guide, workflow, troubleshooting, PCell reference
```

## Quick start (fresh WSL2 Ubuntu)
```bash
git clone https://github.com/<you>/sky130-eda-flow.git ~/sky130-eda-flow && cd ~/sky130-eda-flow
bash install/install_eda.sh --all          # ~1 h, needs sudo, ~10 GB (PDK build is the long part)
source env/sky130.env                       # (new shells get it from ~/.bashrc)
bash install/90_verify.sh                   # all checks + smoke tests
bash tests/run_pcell_tests.sh --drc         # PCell sweep with real DRC
flow/check_all designs/inv                  # DRC/LVS/sim of the sample inverter
```
Already have magic/xschem/PDK? Only the KLayout side: `bash install/install_eda.sh --only klayout,klayout_pdk,verify`.
Open KLayout with the sky130 technology: `bash tools/klayout_gui_diag.sh run xcb designs/fa_tg/fa_tg_xs.gds`
(equivalent to `klayout -e -n sky130 file.gds`); the libraries appear as **SKY130_FA** and **SKY130_VIA**.

## Reproducibility
`install/versions.env` pins tool versions. On the machine where everything works, run
`bash tools/snapshot_versions.sh`, paste the `*_REF` lines into `versions.env`, commit. Empty refs install the default branch.

See `docs/INSTALL.md`, `docs/WORKFLOW.md`, `docs/TROUBLESHOOTING.md`, `docs/pcell_library.md`.
Third-party software is downloaded, not redistributed: `THIRD_PARTY.md`.
