# Installation on WSL2

## 0. Windows side (once)
1. `wsl --install -d Ubuntu` (Windows 11, or Windows 10 22H2 with WSLg). Check: `wsl -l -v` shows VERSION 2.
2. Disk: the PDK build needs ~10 GB; to move the distro off C: use `wsl --export` / `wsl --import <name> D:\WSL\Ubuntu <tar>`.
3. GUI apps (xschem, magic, KLayout) use WSLg: no X server to install. Test: `xeyes` or `xclock` (apt `x11-apps`).

## 1. Get the repo INSIDE the Linux filesystem
Clone to `~/sky130-eda-flow`, not to `/mnt/c/...` (slow, loses file modes).

## 2. Run the installer
`bash install/install_eda.sh --all` runs, in order: `apt magic netgen xschem pdk env klayout klayout_pdk verify`.
* `--only a,b` runs selected modules, `--list` prints module names, `--check` runs the checks only.
* Every module is idempotent; `FORCE=1 bash install/install_eda.sh --only magic` rebuilds.
* Logs: `$EDA_ROOT/logs/<module>.log` (default `EDA_ROOT=~/eda_tools`).
* Optional: `--only klayout_conda` (Python 3.12 + gdsfactory environment for the Mabrains PCells: BJT, MiM, inductors...).

## 3. Environment
`env/sky130.env` exports `PDK_ROOT`, `PDK=sky130A`, `KLAYOUT_PATH`, `PATH`, `QT_QPA_PLATFORM=xcb`; module `env` appends
`source <repo>/env/sky130.env` to `~/.bashrc` and copies the PDK `xschemrc` / `spinit` if you have none.
`KLAYOUT_PATH` has two entries: the repo `klayout/sky130_fa` (PCell libraries) and the PDK `libs.tech/klayout` (technology, DRC, LVS).

## 4. Verify
`bash install/90_verify.sh` : binaries present, PDK found, klayout version, ngspice inverter smoke, PCell smoke (libraries load, GDS written).

## 5. Windows-side KLayout (optional)
Not needed. If you do want it: run `windows/set_klayout_path.ps1` and point it to the `\\wsl$\Ubuntu\...` PDK path.
