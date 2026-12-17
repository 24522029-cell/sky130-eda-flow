# Troubleshooting (problems actually hit while building this flow)

| Symptom | Cause | Fix |
|---|---|---|
| VirtualBox VM: clipboard dead; Xfce session: mouse/keyboard dead | Ubuntu 26.04 only ships Wayland GNOME | use WSL2 instead |
| netgen/magic build: errors about `bool`, K&R prototypes | GCC defaults to C23 | build with `CC="gcc -std=gnu17"` (already in `install/lib.sh`) |
| C: drive full during PDK build | WSL vhdx on C: | `wsl --export` then `wsl --import` onto D: |
| KLayout: floating, unresponsive Cells/Layers docks | stale `~/.klayout/klayoutrc` | `bash tools/klayout_gui_diag.sh reset` then `run xcb` |
| KLayout opens, canvas empty | wrong/empty GDS (e.g. `fa_tg.gds` has 0 shapes) | open `designs/fa_tg/fa_tg_xs.gds`; `klayout_gui_diag.sh info <gds>` counts shapes |
| Toolbar says `(Default)` technology, no sky130 libs | started without tech | `klayout -e -n sky130` |
| SKY130_VIA / SKY130_FA missing in Libraries | `KLAYOUT_PATH` not set | `source env/sky130.env`; check `echo $KLAYOUT_PATH` |
| Mabrains PCells missing | gdsfactory not installed (silently skipped) | `install_eda.sh --only klayout_conda`, or `50_klayout_pdk.sh --with-gdsfactory` |
| xschem: sky130 symbols not found | `xschemrc` does not add the PDK path | OPEN: see Open issues |
| xschem netlist: "Please set netlisting mode" | Options -> Netlist format unset | OPEN: set Options -> Netlisting mode (spice) |

## Open issues
* xschem library path / netlisting mode: documented only, not fixed here.
* PCells not written: native nvt FETs, resistors, MiM/MoM caps, BJT, diodes, varactors, ESD, RF (use Mabrains via conda route).
* New PCells verified by geometry checks (own rule table); real DRC via `run_pcell_tests.sh --drc` must be run by you in WSL.
