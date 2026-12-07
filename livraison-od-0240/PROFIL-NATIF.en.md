# OD — native profile and integration limits

[Français](PROFIL-NATIF.md). Qualification separates actual ELF execution, exact published main, and the proposed shared changes. No static OD role, NovaFS change or signature bypass is introduced.

Two static ELFs use nova-exec-client, the aarch64-unknown-none-softfloat and x86_64-unknown-none targets, and the existing service.ld linker script. PT_INTERP, PT_DYNAMIC and writable/executable segments are rejected. Parsing, formatting and floating conversion are shared with the Mach-O build; no Linux executable or snprintf is required.

Both ISAs use the explicitly documented GNU 9.12 macOS ARM64 numeric profile: integer C/S/I/L are 1/2/4/8 bytes; fH/fB are 2, fF is 4, and fD/fL are 8. GNU x86 extended long double is neither claimed nor approximated. Unsupported sizes are rejected. Native byte classification is ASCII.

NXEXEC01 carries arguments and delegated capabilities. OD uses Launch::with_input and write_stdout/write_stderr. The ELFs do not call IPC_PIPE_READ=0x1003c or its partial-read facades. Their OD-specific signatures are verified against the laboratory public key; CUT signatures are not reused.

Historical transport allows 32 UTF-8 arguments and 2560 encoded bytes. The laboratory constructor does not propagate LANG/POSIXLY_CORRECT flags. stdin receives whole messages of up to 128 bytes; OD requests at least 128 bytes and then applies -j/-N. Output can be correct while the remaining suffix has already been consumed. Local buffering cannot return it after process exit. Only one reader is attached to a pipe; partial reception alone does not provide reader handoff or a shared open file description.

Additional pipe cases use 216, 324 and 1296 bytes, cross message boundaries and exercise limits and EOF. Their observed results are recorded separately. Native closure/revocation returns a runtime error, converted to OD exit status 1; it is not POSIX SIGPIPE. Darwin signal results are not attributed to NovaOS.

The historical laboratory runs real signed OD ELFs through a dedicated generic launch connection. NXFLUX exposes the total length and at most 64 bytes per output; every selected case fits entirely within that bound and producer stderr is checked. Exact published main is tested separately without shared commit 33bfa7c6 or export patches. A successful laboratory run does not qualify ordinary main integration.

The shared documentation route provides --help, --version and man before business capability access. All 36 consultations across four profiles passed, covering French, English and invalid-tag fallback with zero measured P9 writes. These unchanged historical proofs are reused. The route remains pending MOE integration. The ELF itself handles help/version before input opening; this alone does not prove that the historical launcher's TMP preparation performs no write.

Partial reception is optional for the current ELFs. An authorized generic signed admission provider and its nsh connection are required for ordinary delivery without a static OD role. Shared suffix preservation requires a further contract. Neither engine correctness nor macOS benchmarks settle these architecture decisions. See INTEGRATION.en.md and LOT-PARTAGE.en.md.

[Twelve-open lease limitation under TCG](LIMITE-BAIL-LAB.en.md): overall status 5 remains a failure despite correct visible OD output; the single-long-file profile is separate.
