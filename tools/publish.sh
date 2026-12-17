#!/usr/bin/env bash
# Safe first publication to GitHub. Nothing leaves your machine without an explicit YES.
#   bash tools/publish.sh                          # init + safety scan + local commit only
#   bash tools/publish.sh --push NAME [--public]   # also create GitHub repo NAME (private by default) and push; needs `gh auth login`
cd "$(dirname "$0")/.." || exit 1
PUSH=0; NAME=""; VIS=--private
while [ $# -gt 0 ]; do case "$1" in --push) PUSH=1; NAME="${2:?repo name}"; shift;; --public) VIS=--public;; --private) VIS=--private;; *) echo "unknown: $1"; exit 1;; esac; shift; done
case "$PWD" in /mnt/*) echo "WARNING: repo is on a Windows drive ($PWD). Git works but is slow and file modes are lost."
  echo "         Recommended: cp -r $PWD ~/sky130-eda-flow && cd ~/sky130-eda-flow && bash tools/publish.sh";; esac
command -v git >/dev/null || { echo "git missing"; exit 1; }
[ -d .git ] || git init -q -b main
git config user.name  >/dev/null || { echo "set your identity first: git config --global user.name 'Your Name'; git config --global user.email you@example.com"; exit 1; }
# 1) what would be committed
files="$(git ls-files -co --exclude-standard)"
echo "files to commit: $(echo "$files" | wc -l)"
# 2) safety scan: big files, secrets, absolute personal paths
bad=0
while IFS= read -r f; do
  [ -f "$f" ] || continue
  sz=$(stat -c %s "$f"); [ "$sz" -gt 5242880 ] && { echo "TOO BIG (>5 MB): $f"; bad=1; }
done <<<"$files"
if echo "$files" | xargs -d '\n' grep -IlE 'ghp_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY|password *= *[^ ]+' 2>/dev/null | grep -v '^tools/publish.sh$'; then echo "^ possible secrets in these files"; bad=1; fi
if echo "$files" | xargs -d '\n' grep -IlE '/mnt/c/Users/[A-Za-z0-9_.-]+|C:\\Users\\[A-Za-z0-9_.-]+' 2>/dev/null | grep -vE '^(tools/publish.sh|docs/)'; then echo "^ personal absolute paths (warning only)"; fi
[ $bad -eq 0 ] || { echo "Fix the items above, then re-run."; exit 1; }
# 3) executable bits (lost on Windows drives)
for f in $(echo "$files" | grep -E '\.sh$|^flow/|^tools/.*\.(sh|py)$'); do git add "$f" 2>/dev/null; git update-index --chmod=+x "$f" 2>/dev/null; done
git add -A
if git diff --cached --quiet; then echo "nothing new to commit"; else git commit -q -m "Initial import: SKY130 EDA flow (installer, KLayout PCells, DRC/LVS flow, designs)"; echo "committed: $(git rev-parse --short HEAD)"; fi
[ $PUSH -eq 1 ] || { echo "Local commit done. To publish: bash tools/publish.sh --push <repo-name> [--public]"; exit 0; }
command -v gh >/dev/null || { echo "gh not installed: sudo apt install gh  (then: gh auth login)"; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "not logged in: run  gh auth login"; exit 1; }
echo "About to create a ${VIS#--} GitHub repository '$NAME' under your account and push $(git rev-parse --short HEAD)."
read -r -p "Type YES to continue: " a; [ "$a" = YES ] || { echo "aborted"; exit 1; }
if git remote get-url origin >/dev/null 2>&1; then git push -u origin HEAD; else gh repo create "$NAME" $VIS --source . --remote origin --push; fi
