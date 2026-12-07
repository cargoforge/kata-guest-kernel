# Kata guest kernels

Linux guest kernels for [Kata Containers](https://katacontainers.io), built
from newer 6.18 stable releases than Kata has published, with Kata's own
kernel build script, patches and config fragments.

Each release has one tarball, `kata-guest-kernel-<kernel>-<config>-amd64.tar.zst`,
and its `.sha256`. It is laid out like a kata-static release:

```
./opt/kata/share/kata-containers/vmlinux-<kernel>-<config>
./opt/kata/share/kata-containers/vmlinuz-<kernel>-<config>
./opt/kata/share/kata-containers/vmlinux-<kernel>-<config>-dragonball-experimental
./opt/kata/share/kata-containers/vmlinuz-<kernel>-<config>-dragonball-experimental
```

plus the `config-*` and `System.map-*` files for each. The plain kernels are
for Cloud Hypervisor and QEMU and the `dragonball-experimental` ones are for
Dragon Ball. They use the same flags as Kata's own x86_64 release.

## Building

On x86_64 Debian or Ubuntu with `git curl xz-utils zstd build-essential flex
bison bc libelf-dev libssl-dev yq` installed:

```
bash build.sh                                   # 6.18.67, Kata 4.4.0 scripts
KERNEL=6.18.68 KATA_REF=4.4.0 bash build.sh
```

The output goes to `./out`. The kernel source comes from kernel.org and is
checked against kernel.org's `sha256sums.asc`.

## Releases

Pushing a tag such as `v6.18.67-kata4.4.0` builds that kernel with that Kata
release's scripts and publishes the tarball as a GitHub release.
