# OD — observed laboratory lease limit

The historical AArch64/P9-512 harness used twelve 108-byte donnees.tsv operands in cat, followed by `od -An -tx1 -j1295 -N2`. The first run passed four 216/324-byte cases and then reached its 55-second host deadline. A bounded 180-second rerun completed after 76.751 seconds with overall status **5**, not GNU's expected 0. Both traces remain preserved.

The rerun records all twelve attested opens, cat and OD exiting with 0, and the expected visible ` ff` output. The final NSHLIVE1 check nevertheless records decision=68028, expiry=67316, valid=0, return=5. nsh reports access denied and does not publish the aggregate NXFLUX records. This command is not claimed to match GNU. The same twelve-open scenario has not been qualified on the other three profiles.

No lease, right, syscall, service or kernel is changed. The longer host timeout identified the cause; it did not turn the failure into a pass.

The first single-file fixture used a new name, donnees-longues.bin. The laboratory correctly denied it: NXScope identifies the delegated data object, rather than every added file in the folder. The producer returned 5 and OD, receiving no input, returned 1. This evidence (od-qemu-pipes-single-aarch64-1796668323322660000) is retained; no right is added.

A new fictional copy places the identical 1296-byte input in the donnees.tsv object already named by NXScope. The provisioner reads back and compares every byte. Opening this one object preserves its delegation, permissions and lease duration. The explicit OD_QEMU_LONG_INPUT=single profile records both actual-file and oracle-corpus hashes. Four 216/324-byte cases use the original fixture; three long cases use the new 1296-byte copy. Successful results on this separate workload do not erase the twelve-open limitation.

The exact-main launch blocker is separate from this laboratory expiration. See [INTEGRATION.en.md](INTEGRATION.en.md).
