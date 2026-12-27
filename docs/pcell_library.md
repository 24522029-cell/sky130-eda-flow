# SKY130 PCell libraries for KLayout

Both libraries are pure pya (no gdsfactory). They load automatically when `KLAYOUT_PATH` contains
`klayout/sky130_fa` (done by `env/sky130.env`). Open with `klayout -e -n sky130`, then *Libraries* panel.

## SKY130_FA  (devices)
| PCell | Notes |
|---|---|
| nfet_01v8, pfet_01v8 | 1.8 V, DRC and LVS clean in KLayout and magic/netgen |
| nfet_01v8_lvt, pfet_01v8_lvt | + `lvtn` 125/44 marker, 0.18 um margin around diff; pfet_lvt needs L >= 0.35 um (not enforced) |
| pfet_01v8_hvt | + `hvtp` 78/44 marker |
| nfet_g5v0d10v5, pfet_g5v0d10v5 | + `hvi` 75/20 marker (0.33 um around everything), L >= 0.5 um; nfet: keep `tap` = none (diff/tap.15b); pfet nwell enclosure 0.43 um |
| via | old PCON/MCON/VIA1 auto-via type (kept for compatibility) |

Parameters: `w`, `l`, `nf`, `gate` (none/top/bottom gate contact), `sd_met1`, `tap` (none/left/right/both).
The marker layers follow `sky130.lvs` (pgate_1p8v_lvt, pgate_1p8v_hvt, pgate_5p0v_hv, ngate_5p0v_hv).
Not covered by the available DRC deck (it has only width/spacing for lvtn/hvtp/hvi): the official HV spacing rules.

## SKY130_VIA  (routing)
| PCell | Draws |
|---|---|
| mcon, via, via2, via3, via4 | one cut level, `nx` x `ny` array, both metal pads |
| via_stack | any `bottom` (li1..met4) to `top` (met1..met5), pad `w` x `h` um (0 = minimum), arrays in every level |
| via_auto | KLayout automatic via tool (keys `U` up, `L` down, `O` ask): MCON, VIA1, VIA2, VIA3, VIA4 |
| licon_ndiff, licon_pdiff | licon on n+/p+ diff with nsdm/psdm (+ nwell for p) and li1; `met1` adds mcon + met1 |
| licon_ptap, licon_ntap | substrate / well tap contact (+ nwell for n) |
| licon_poly | poly contact with npc |

Rule numbers (nm): licon 170/170, mcon 170/190, via 150/170, via2 200/200, via3 200/200, via4 800/800 (size/spacing);
metal width/area: li1 170/0.0561, met1 140/0.083, met2 140/0.0676, met3 300/0.24, met4 300/0.24, met5 1600/4.0 (um, um2).
Enclosure (x = "two adjacent edges" value, y = base): see `CUTS` in `klayout/src/sky130_via_pcells.py`.
Edit the source, then run `python3 tools/build_lym.py` to regenerate the `.lym` files in `klayout/sky130_fa/pymacros/`.

## Not written (use the Mabrains library via `install_eda.sh --only klayout_conda`)
Native nvt FETs, poly/diff/well resistors, MiM and MoM/VPP capacitors, BJT, diodes, varactors, ESD, RF, inductors.

## Tests
`bash tests/run_pcell_tests.sh [--drc]` runs: via_geom_check (3320 checks), fet_variants_check (672 cells),
then the sweep report with optional real DRC (sky130A_mr.drc) including a negative control.
