# Offline assembly of NovaCoreUtils, NovaFS, NovaSDK, NovaKernel, NovaDrivers, NovaShell, NovaNet, NovaAuth and NovaKeyStore

[Consolidation, nova-cli ownership and historical objects](../consolidation/README.en.md)

[NovaKeyStore 09C](novakeystore/retrait/index.md) · [Public contract EN](https://github.com/NaviStorm/NovaOS/blob/86942c20123ca37da584fd06e4e4466c6173f367/novaOS/docs/novakeystore/contrat.en.md) · [FR](https://github.com/NaviStorm/NovaOS/blob/86942c20123ca37da584fd06e4e4466c6173f367/novaOS/docs/novakeystore/contrat.fr.md) · [Lock](../novakeystore.lock.json). Both contracts are available together in the assembly from the private provider. NovaSDK supplies the MIT notice. For earlier evidence see the [09B guide](https://github.com/NaviStorm/NovaOS/blob/86942c20123ca37da584fd06e4e4466c6173f367/components/raccordement/README.en.md).

At revisions 09B and 09C, the generated page check run with `--catalogue` failed. The reports for those revisions preserve that result. Consolidation [corrected edition ordering and registry links](../consolidation/catalogue.md). The [verification procedure](../consolidation/offline.md) checks the pages locally without publishing them to GitHub Pages.

[NovaAuth 08C](novaauth/retrait/README.en.md) · [Lock](../novaauth.lock.json) · [Replay](novaauth/retrait/replay.md) · [Historical index](novaauth/retrait/index.md). Create a fresh nine-provider assembly. Only locked NovaAuth objects supply the 113 removed paths. Keep Cargo and Python outputs outside the shared directory. Use the [07C base](https://github.com/NaviStorm/NovaOS/tree/af302a9b0b63df88b9b808914c21ad4ffd4691de/components/raccordement) for seven-provider evidence and recipes.

[NovaNet 07C](novanet/retrait/README.en.md) · [Lock](../novanet.lock.json) · [Historical index](novanet/retrait/index.md) · [Checks](novanet/retrait/replay.md). Recreate older assemblies. NovaNet supplies the 71 paths removed from the checkout. Campaign records retain their original links. Check the 07B manifest against the [evidence and guides at their recorded revision](https://github.com/NaviStorm/NovaOS/tree/cebbfd50aafe000a883280943764f1b243cb7ea3/components/raccordement).

[NovaShell 06C](novashell/retrait/README.en.md) removed the 40 shell copies. For the evidence and earlier six-provider commands see the [historical guide](https://github.com/NaviStorm/NovaOS/blob/18148241348f8cff5bb464efe467b39a5eb64349/components/raccordement/README.en.md).

[NovaDrivers removal 05C](novadrivers/retrait/README.en.md) · [Historical index and corrected links](novadrivers/retrait/index.md) · [NovaDrivers lock](../novadrivers.lock.json). All 165 paths come from the pinned provider. The SDK supplies the shared MIT notice. Recreate older assemblies. Use the exact [05B revision](https://github.com/NaviStorm/NovaOS/tree/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers) for its evidence and commands.

[Kernel withdrawal 04C and checked 5I/5U/5W commands](novakernel/retrait/README.en.md) · [Historical evidence index](novakernel/retrait/historique.md) · [Kernel lock](../novakernel.lock.json). NovaKernel supplies all 252 files. Use the original revision for [04B](https://github.com/NaviStorm/NovaOS/tree/05f1e7351da45de46abeb91574fc68f985ae815c/components/raccordement/novakernel). Keep the delivery, projection and connecting history locally via NOVAKERNEL_REPO.

Create a fresh assembly for this revision. Validation now checks the receipt schema and its local digest. Keep both hidden files together under components. This detects accidental substitution and assumes a trusted private directory with one writer.

[SDK withdrawal, decisions and replay](novasdk/retrait/README.en.md). Run current direct Cargo, rustc or client commands inside the private assembly through `python3 -B components/novacoreutils.py run -- command arguments`. Run `python3 -B components/check_sdk_registry.py "$os"` there with full local NovaOS history and the qualified compiler. Historical Git export recipes require their original revision.

[Build commands](README.md) · [SDK integration evidence](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/components/raccordement/novasdk/README.en.md) · [SDK lock](../novasdk.lock.json) · [Evidence](evidence.json) · [Source lock](../novacoreutils.lock.json)

NovaCoreUtils supplies the migrated utilities. This branch proposes [NovaFS integration](novafs/README.en.md) with a [separate lock](../novafs.lock.json). [Lot 02C](novafs/retrait/README.en.md) removes the historical copy. Run consumers of `novaFS/` inside the assembly. Replay historical recipes at their recorded revisions.

Run the shell recipe in the French guide from the committed NovaOS checkout. Supply all nine local Git repositories containing the pinned Foundation objects and a fresh destination under OS-build. Python 3.12+, Git, Make, stable Rust, both bare-metal targets and an offline Cargo cache are required. Use paths without spaces or commas for the historical linker. Explicitly obtain missing private Git objects before assembly. No developer home path is required.

The assembler exports committed NovaOS inputs, excludes legacy copies, checks commit and tree IDs, then verifies a SHA-256 digest of sorted relative paths and file hashes, including Git modes for NovaFS, NovaSDK, NovaKernel, NovaDrivers, NovaShell, NovaNet, NovaAuth and NovaKeyStore. It reads Git objects offline without replacement refs. A dirty Foundation checkout cannot change the selected blobs. Existing destinations are rejected. Retry in a fresh directory after a failure. The receipt records provenance, without authenticating a hostile build host.

Set COREUTILS_REPO, NOVAFS_REPO, NOVASDK_REPO, NOVAKERNEL_REPO, NOVADRIVERS_REPO, NOVASHELL_REPO, NOVANET_REPO, NOVAAUTH_REPO and NOVAKEYSTORE_REPO to the nine local Git roots. Use canonical absolute paths without symlinks or parent traversals. Set ASSEMBLY to a fresh directory under OS-build. From the NovaOS repository root run the following with the offline prerequisites above.

```sh
set -eu
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 PYTHONDONTWRITEBYTECODE=1
unset CARGO_TARGET_DIR
export TMPDIR="$(dirname "$ASSEMBLY")/" NOVAOS_TMPDIR="$(dirname "$ASSEMBLY")"
make -C novaOS assemble COREUTILS_REPO="$COREUTILS_REPO" NOVAFS_REPO="$NOVAFS_REPO" NOVASDK_REPO="$NOVASDK_REPO" NOVAKERNEL_REPO="$NOVAKERNEL_REPO" NOVADRIVERS_REPO="$NOVADRIVERS_REPO" NOVASHELL_REPO="$NOVASHELL_REPO" NOVANET_REPO="$NOVANET_REPO" NOVAAUTH_REPO="$NOVAAUTH_REPO" NOVAKEYSTORE_REPO="$NOVAKEYSTORE_REPO" ASSEMBLY="$ASSEMBLY"
cd "$ASSEMBLY"
make -C novaOS sources-check
make -j8 -C novaOS ARCH=aarch64 kernel
make -j8 -C novaOS ARCH=x86_64 kernel
```

Run subsequent recipes inside the export. The five Make entry points through kernel, CLI image, threads, driver and VT-d builds validate the receipt and file contents first, including parallel builds. The vi memory, hardware, mount-progress and instance models also check inputs before rustc. Use `python3 -B components/novacoreutils.py run -- command arguments` for current direct callers. Keep writers out during the build. Use the original revision for deliberately instrumented historical recipes.

The 13 ordinary commands and the probe compile against the same NovaOS CLI libraries, SDK, ABI, shell and linker as before. No Foundation build or reverse checkout runs. CUT is a separate laboratory import selected with `--with-cut`. OD remains suspended. Neither command gains ordinary execution rights. The frozen shared changes remain excluded.

In lot 01B, before and after removing the utility copies, all 42 compared outputs per architecture matched the previously exercised images’ kernel and payload hashes at the same build path. The [previous qualification](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/543aeb997dc2edca011e4ed5123c615a3c9eeb27/qualification) remains applicable to those exact inputs and conditions. No new guest or hardware run took place. This does not establish arbitrary path or toolchain reproducibility. The 48 ABI selectors and kernel sources are unchanged.

For NovaFS rollback see the linked integration report. For historical utility rollback, keep using the original NovaOS revision `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` in a separate export. Preserve both histories. After a future integration, revert the reviewed series in reverse order on a review branch. Do not rewrite main.
