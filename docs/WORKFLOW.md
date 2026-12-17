# Design flow

1. Schematic: `xschem` (sky130 symbols), netlist to SPICE (`designs/*/sch/*.spice`).
2. Layout: KLayout with PCells (SKY130_FA devices, SKY130_VIA vias) or scripted (`designs/fa_tg/gen_fa.py`):
   `python3 gen_fa.py sky130_fa_pcells.py out/` (run inside `klayout -b -r` or with the pip `klayout` module).
3. Check one cell: write a `.conf` (template `templates/MAU.conf.txt`; paths relative to the .conf) and run
   `check_cell designs/inv/INV.conf`; whole directory: `check_all designs/inv`.
   Stages: KLayout DRC (sky130A_mr.drc) -> KLayout LVS -> magic DRC + extract -> netgen LVS -> ngspice pre-layout -> post-layout (PEX).
   Results go to `ket_qua/<conf-name>/` with `summary.txt` (git-ignored).
4. PCell regression: `bash tests/run_pcell_tests.sh --drc` (report in `$EDA_ROOT/..`/printed path; negative control must say OK).
