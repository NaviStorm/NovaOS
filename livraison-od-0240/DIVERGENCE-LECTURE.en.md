# Explicit GNU 9.12 divergences

[Français](DIVERGENCE-LECTURE.md). Reference: coreutils tag v9.12, commit c0f8514d989184921d9b12a4d103a7b23abc5af8, src/od.c; oracle SHA-256 d2a6fc516ec0745eded51099914c5ed51fd006c9251a086b90bf914611ace71d.

## Read error followed by a valid file

For `od -j1 DIRECTORY FILE`, both tools return status 1 and report the directory read error. Nova continues through the following file. GNU's read_block fills a block from that file but returns failure due to the preceding input. dump prints the full block, switches the buffer index, exits on the error, and processes the other buffer with the still nonzero read count. That other buffer has not yet been initialized from input. gnulib xinmalloc does not zero the allocation (xmalloc.c, commit 106e9b2384d08a1696fcbd40cbab52237943f208).

The original independent allocator interposer in allocator-probe.c fills new 32-byte allocations with A5. GNU's extra row changes to eight octal words 122645 (A5A5), absent from the input. The first valid row and failure status remain. MallocPreScribble alone did not change the result and is not claimed as proof. gnu-read-error.py records all three runs and the active interposition trace. The strict differential failure remains visible; Nova does not read uninitialized bytes to imitate this defect.

## Zero-length string threshold and finite byte limit

With -An -S0 -N1, dump_strings can reach end_offset while string_min is zero, continue its outer loop and emit empty lines without making progress. gnu-strings-limit.py runs the oracle with a two-second deadline and discards potentially unlimited output. Nova terminates at the requested limit. The strict divergence remains documented; the infinite loop is not implemented.

regressions-od.py checks Nova independently: after the read error all bytes of the synthetic next file are rendered, with status 1; the finite string limit terminates with the one-byte string. These safety checks supplement, rather than replace or normalize, the failing strict GNU comparison. No GPL source or upstream tests are incorporated into MIT code.

The same GNU defect occurs when initially closed stdin precedes a valid file (`od - FILE`), with stderr either open or closed. Both strict mismatches remain recorded. Nova independently checks every rendered input byte. Because Nova finishes and closes the following file, its final stdin close can also report EBADF, while GNU's prematurely interrupted path still has the next file open on the reused descriptor. Neither output nor diagnostics are normalized.
