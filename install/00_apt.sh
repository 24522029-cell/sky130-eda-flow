#!/usr/bin/env bash
# apt packages: build tools, GUI libs, ngspice, xterm (used by the Simulate button of xschem), yosys, iverilog, gtkwave, python
source "$(dirname "$0")/lib.sh"
export DEBIAN_FRONTEND=noninteractive
$SUDO apt-get update
missing=()
for p in build-essential git curl wget m4 tcsh csh gawk flex bison pkg-config \
  libx11-dev libxrender-dev libxpm-dev libcairo2-dev libjpeg-dev libncurses-dev \
  libreadline-dev libffi-dev tcl-dev tk-dev mesa-common-dev libglu1-mesa-dev \
  libxcb1-dev libx11-xcb-dev python3 python3-pip python3-venv python3-matplotlib \
  python3-numpy graphviz xdot ngspice yosys iverilog gtkwave xterm x11-apps mesa-utils; do
  $SUDO apt-get install -y "$p" || missing+=("$p")
done
[ ${#missing[@]} -eq 0 ] || warn "apt packages not installed: ${missing[*]}"
