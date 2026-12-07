# Kata guest kernels

Guest kernels for CargoForge's Kata VMs: a newer 6.18 stable release than
Kata Containers has published, built with Kata's own kernel scripts,
patches and config fragments. The hosts keep the Kata 3.32.0 runtime and
boot these kernels (docs/host-bootstrap.md in dockerstation, "Guest kernel").

`build.sh` builds both flavours (plain for Cloud Hypervisor,
dragonball-experimental for Dragon Ball) into one tarball laid out like a
kata-static release, and prints its SHA-256.

## A new kernel

1. Tag it: `git tag v6.18.68-kata4.4.0 && git push --tags`. The workflow
   builds it and attaches `kata-guest-kernel-<version>-amd64.tar.zst` and
   its `.sha256` to a release.
2. In dockerstation, set the three `provisioning_kata_guest_kernel_*`
   settings to the release's URL, the version the tarball's name shows, and
   its SHA-256.
3. Run `scripts/host-kata-kernel-update.sh` on each host, then
   `app.tools.restart_host_deployments`.

This folder lives in dockerstation's `kata-kernel/` and is copied here
(`cp -R kata-kernel/. <this repo>`), like `cli/`.
