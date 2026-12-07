# OD — campaigns closed, integration pending

[Français](CLOTURE.md). Qualified sources: `5e67ccb1ea4f0ead7bd6430b252dc7d03bcf85cc`. The following closure commit changes only reports and inventories. Publication for review does not establish ordinary native availability or approve the ABI extension. Failures and limitations remain in [QUALIFICATION.en.md](QUALIFICATION.en.md).

## Deliverables

[LIVRAISON.json](LIVRAISON.json) records absolute paths, sizes, modes and SHA-256 hashes. `OS-archives/od/livraison-5e67ccb1/` preserves 14 verified files: three executables, two signed packages with signatures and manifests, public key, two roff manuals and FR/EN reports, plus manifest and SHA256SUMS. No private key.

The main archive was extracted and its 1,489 files re-read; the supplement contains 55 additional verified evidence files. The shared proposal keeps a separate 91-file archive. All three executable build-source records match the qualified commit; historical observations retain their original references. The documented monorepo and toolchain remain required: this is not a standalone SDK. Before cleanup, 1,105 essential proof files, both new archives and 14 direct deliverables were rechecked. GNU GPL references and the private signer remain outside these deliveries.

## Cleanup

[Raw ledger](nettoyage-final.json). Only `OS-build/od` and `livraison-od-0240/__pycache__` were removed under the shared lock; no moves.

| Measurement | Value |
|---|---:|
| Removed regular files | 20406 |
| Logical size | 2246753692 bytes |
| Previously allocated blocks | 2198175744 bytes |
| Free space before | 561,628,904 KiB |
| Free space after | 561,619,988 KiB |
| Observed global change | −8,916 KiB |
| All OS-build after cleanup | 53,136 KiB |
| OS-archives/od before this metadata | 466,696 KiB |
| All OS-worktrees, including other work | 58,002,084 KiB |

APFS and concurrent writes affect free space; no physical saving equal to removed sizes is claimed. The 30 GiB reserve remains respected. No lsof consumer, external script reference or dependency in the three checked UTM configurations remained; no OD QCOW2 was present. Campaign image and firmware copies had already been removed after integrity checks.

Removal is verified. No QEMU or OD build process remains; the lock is absent. No third-party process was stopped. Sources, restored and committed changes, worktree and branch remain until MOE decision. No new historical cleanup.

## Inventory and decision

Before publication: **64 local branches, 44 GitHub branches, 10 worktrees** (primary plus nine secondary). This mandate resumes only OD. The other nine checkouts are neither resumed nor cleaned; their retention decisions remain unchanged. Excess counts and 55.3 GiB under OS-worktrees are pre-existing, outside authorized OD cleanup; review belongs to a repository lifecycle mandate.

The durable post-push record `OS-archives/od/cloture-5e67ccb1/publication.json` records remote SHA, branch count and MOE review. No main merge, tag, branch or worktree removal.

To limit synchronization of future temporary files, deselecting only `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build` in Synology Drive is proposed, keeping OS-worktrees and OS-archives selected. No setting was changed; intervention requires a separate request.
