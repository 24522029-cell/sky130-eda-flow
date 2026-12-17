set -euo pipefail
INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FLOW_ROOT="$(cd "$INSTALL_DIR/.." && pwd)"
# shellcheck disable=SC1091
source "$INSTALL_DIR/versions.env"
EDA_ROOT="${EDA_ROOT:-$HOME/eda_tools}"       # tools are cloned/built here; PDK goes to $EDA_ROOT/pdk
LOG_DIR="$EDA_ROOT/logs"; mkdir -p "$LOG_DIR"
JOBS="$(nproc 2>/dev/null || echo 2)"
CCSTD="gcc -std=gnu17"                         # newer GCC defaults to C23 and breaks the old C code of netgen/magic
log()  { printf '\033[1;34m[eda]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[warn]\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31m[fail]\033[0m %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"

# git_get <dir-name> <url> [ref]   clone into $EDA_ROOT/<dir-name>; ref = full commit SHA or tag (empty = default branch HEAD)
git_get() {
  local name="$1" url="$2" ref="${3:-}" d="$EDA_ROOT/$1"
  have git || die "git missing (run the apt module)"
  mkdir -p "$EDA_ROOT"
  if [ ! -d "$d/.git" ]; then
    if [ -n "$ref" ]; then
      git init -q "$d"; git -C "$d" remote add origin "$url"
      git -C "$d" fetch -q --depth 1 origin "$ref"; git -C "$d" checkout -q FETCH_HEAD
    else
      warn "$name: no pinned ref in versions.env -> default branch HEAD (not reproducible; run tools/snapshot_versions.sh)"
      git clone -q --depth 1 "$url" "$d"
    fi
  elif [ -n "$ref" ]; then
    git -C "$d" fetch -q --depth 1 origin "$ref" && git -C "$d" checkout -q FETCH_HEAD
  fi
  log "$name @ $(git -C "$d" rev-parse --short HEAD)"
}
# build_autotools <dir-name> : configure + make + make install with the gnu17 compiler
build_autotools() {
  cd "$EDA_ROOT/$1"; make distclean >/dev/null 2>&1 || true
  CC="$CCSTD" ./configure
  make -j"$JOBS" CC="$CCSTD"
  $SUDO make install
}
hook_bashrc() {
  grep -qF "# sky130-eda-flow" "$HOME/.bashrc" 2>/dev/null || echo "source $FLOW_ROOT/env/sky130.env   # sky130-eda-flow" >> "$HOME/.bashrc"
}
