#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KP_VERSION="0.13.9"
: "${TARGET_COMPILE:?Set TARGET_COMPILE to an AArch64 bare-metal compiler prefix (for example aarch64-none-elf-)}"
WORK="${TMPDIR:-/tmp}/apatch-kpimg-${USER:-builder}"
rm -rf "$WORK"
mkdir -p "$WORK"

git clone --depth 1 --branch "$KP_VERSION" https://github.com/bmax121/KernelPatch.git "$WORK/KernelPatch"
python3 "$ROOT/.github/scripts/strip-selinux-hide.py" "$WORK/KernelPatch"

(
  cd "$WORK/KernelPatch/kernel"
  export ANDROID=1
  make clean
  make hdr kpimg
  test -s kpimg
  mkdir -p "$ROOT/app/src/main/assets"
  install -m 0644 kpimg "$ROOT/app/src/main/assets/kpimg"
)

echo "Built stripped KernelPatch kpimg from KernelPatch $KP_VERSION:"
sha256sum "$ROOT/app/src/main/assets/kpimg"
