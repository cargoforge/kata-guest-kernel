#!/usr/bin/env bash
# Builds Kata guest kernels from a newer 6.18 stable release than Kata has
# published, with Kata's own kernel scripts, patches and config fragments
# from KATA_REF.
#
#   bash kata-kernel/build.sh                      # 6.18.67 with Kata 4.4.0
#   KERNEL=6.18.68 bash kata-kernel/build.sh
#
# Writes to ./out (OUT changes it):
#   kata-guest-kernel-<kernel>-<config version>-amd64.tar.zst
#   kata-guest-kernel-<kernel>-<config version>-amd64.tar.zst.sha256
# The tarball has the layout of a kata-static release
# (./opt/kata/share/kata-containers/vmlinu[xz]-<kernel>-<config version>
# plain and -dragonball-experimental, with config and System.map files).
#
# Kata's build-kernel.sh downloads the kernel from kernel.org and checks it
# against kernel.org's sha256sums.asc. Needs an x86_64 Debian/Ubuntu box
# with: git curl xz-utils zstd build-essential flex bison bc libelf-dev
# libssl-dev yq python3 (about 15 minutes on 8 cores for both kernels).

set -euo pipefail

KERNEL=${KERNEL:-6.18.67}
KATA_REF=${KATA_REF:-4.4.0}
# Hardening fragments for the Dragonball kernel (see hardening.conf).
# HARDENING=1 (default) adds tier 1, HARDENING=2 adds tiers 1 and 2,
# HARDENING=0 builds Kata's config unchanged.
HARDENING=${HARDENING:-1}
here=$(cd "$(dirname "$0")" && pwd)
OUT=$(readlink -m "${OUT:-out}")
JOBS=${JOBS:-$(nproc)}

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$OUT"

git clone -q --depth 1 --branch "$KATA_REF" \
  https://github.com/kata-containers/kata-containers "$work/kata"
cd "$work/kata/tools/packaging/kernel"
dest="$work/root"

# One source tree per flavour: setup applies the flavour's patches in place.
build() {
  local tree=$1; shift
  ./build-kernel.sh -v "$KERNEL" "$@" -k "$work/$tree" setup
  # build-kernel.sh runs make -j$(nproc); JOBS caps it on a shared box.
  MAKEFLAGS="-j$JOBS" ./build-kernel.sh -v "$KERNEL" "$@" -k "$work/$tree" build
  DESTDIR="$dest" PREFIX=/opt/kata ./build-kernel.sh -v "$KERNEL" "$@" -k "$work/$tree" install
}
# The flags Kata's own release uses (kata-deploy-binaries.sh install_kernel
# and install_kernel_dragonball_experimental, static-build/kernel/build.sh):
# on x86_64 the plain kernel is a confidential-guest build with measured
# rootfs support (-x -m). Same configs as the kernels hosts boot today.
build plain -x -m

# The dragonball-experimental build type merges every *.conf in its
# directory, in find(1) order. Tier 2 only overrides tier 1 if both are
# in one file, so they're concatenated into a single fragment.
frag="$PWD/configs/fragments/build-type/dragonball-experimental/zz-cargoforge-hardening.conf"
case "$HARDENING" in
  0) ;;
  1) cat "$here/hardening.conf" >"$frag" ;;
  2) cat "$here/hardening.conf" "$here/hardening-tier2.conf" >"$frag" ;;
  *) echo "HARDENING must be 0, 1 or 2" >&2; exit 1 ;;
esac
build dragonball -e -t dragonball

share="$dest/opt/kata/share/kata-containers"
config_version=$(cat kata_config_version)
v="$KERNEL-$config_version"
for f in "vmlinuz-$v" "vmlinuz-$v-dragonball-experimental"; do
  test -s "$share/$f" || { echo "missing $f" >&2; exit 1; }
done
for f in "vmlinux-$v" "vmlinux-$v-dragonball-experimental"; do
  grep -aq "Linux version $KERNEL " "$share/$f" || { echo "$f is not $KERNEL" >&2; exit 1; }
done
# Kconfig silently drops an option whose dependencies aren't met; fail the
# build if any hardening line didn't make it into the Dragonball config.
if [ "$HARDENING" != 0 ]; then
  python3 "$here/check-hardening.py" "$share/config-$v-dragonball-experimental" "$frag"
fi

name="kata-guest-kernel-$v-amd64.tar.zst"
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 \
  --zstd -cf "$OUT/$name" -C "$dest" ./opt
(cd "$OUT" && sha256sum "$name" >"$name.sha256")
echo "Built $OUT/$name"
echo "  kernel version: $v"
echo "  sha256: $(cut -d' ' -f1 "$OUT/$name.sha256")"
