# NovaCoreUtils integration · Lot 01B

[Build commands](README.md) · [Evidence](evidence.json) · [Source lock](../novacoreutils.lock.json)

NovaCoreUtils is the source of record for migrated utilities. This NovaOS integration branch awaits approval. Earlier lot 01 documents describe the previous ownership decision.

Run the shell recipe in the French guide from the committed NovaOS checkout. Supply a local Git repository containing the pinned Foundation objects and a fresh destination under OS-build. Python 3.12+, Git, Make, stable Rust, both bare-metal targets and an offline Cargo cache are required. Use paths without spaces or commas for the historical linker. Explicitly obtain missing private Git objects before assembly. No developer home path is required.

The assembler exports committed NovaOS inputs, excludes legacy copies, checks commit and tree IDs, then verifies a SHA-256 digest of sorted relative paths and file hashes. It reads Git objects offline without replacement refs. A dirty Foundation checkout cannot change the selected blobs. Existing destinations are rejected. Retry in a fresh directory after a failure. The receipt records provenance, without authenticating a hostile build host.

Run subsequent recipes inside the export. The three Make entry points that directly invoke Cargo validate the receipt and file contents first, including parallel builds. Direct Cargo callers must explicitly run `python3 -B components/novacoreutils.py check` first. Keep writers out during the build. Use the original revision for deliberately instrumented historical recipes.

The 13 ordinary commands and the probe compile against the same NovaOS CLI libraries, SDK, ABI, shell and linker as before. No Foundation build or reverse checkout runs. CUT is a separate laboratory import selected with `--with-cut`. OD remains suspended. Neither command gains ordinary execution rights. The frozen shared changes remain excluded.

Before and after removing the copies, all 42 compared outputs per architecture matched the previously exercised images’ kernel and payload hashes at the same build path. The [previous qualification](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/543aeb997dc2edca011e4ed5123c615a3c9eeb27/qualification) remains applicable to those exact inputs and conditions. No new guest or hardware run took place. This does not establish arbitrary path or toolchain reproducibility. The 48 ABI selectors and kernel sources are unchanged.

For rollback, keep using the original NovaOS revision `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` in a separate export. Preserve both histories. After a future integration, revert the reviewed series in reverse order on a review branch. Do not rewrite main.
