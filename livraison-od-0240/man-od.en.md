# od — NovaOS 0.24.0

Original manual, MIT license. Native manual integration remains unqualified.

`od [OPTIONS] [FILE...]` concatenates input files and displays their bytes.
With no file, or with `-`, it reads standard input. Diagnostics go to stderr.
Successful operation returns 0; errors return 1. On macOS, a closed consumer
also follows SIGPIPE semantics. Input files are never modified.

`-t TYPE` appends output formats: `a` seven-bit ASCII names, `c` characters,
`d` signed decimal, `u` unsigned decimal, `o` octal, `x` hexadecimal, and `f`
floating point. Numeric types accept a byte count. Integer sizes also accept
C/S/I/L, and floating sizes accept H/B/F/D/L. A trailing `z` adds printable
characters. Formats accumulate in the order supplied.

The current explicit type profile follows the macOS ARM64 GNU reference:
C=1, S=2, I=4, integer L=8; H/B=2, F=4, floating D/L=8. This is not a claim
of GNU x86_64 extended long-double support. That architecture matrix remains
separate from the shared engine tests.

Shortcuts `-a -b -c -d -f -i -l -o -s -x` select, respectively,
a/o1/c/u2/fF/dI/dL/o2/d2/x2. Historical GNU aliases D/e/F/H/X/I/L/O/B/h
are also recognized. Both shortcut and explicit formats accumulate.

`-A` / `--address-radix` selects d/o/x/n. `-j` / `--skip-bytes` skips input
bytes across the concatenated stream. `-N` / `--read-bytes` limits conversion
after the skip. Numeric quantities accept octal leading zero, hexadecimal 0x,
and multiplier suffixes: b=512, K=1024, KB=1000, KiB=1024, followed by
M/G/T/P/E/Z/Y/R/Q subject to overflow checks.

`--endian=big|little` selects numeric byte order. `-w[N]` / `--width[=N]`
sets bytes per row; an omitted value means 32, while the ordinary default is
16. A width incompatible with the selected units is adjusted with a warning.
`-v` / `--output-duplicates` retains repeated rows instead of replacing
consecutive duplicates with an asterisk.

`-S N` / `--strings[=N]` emits printable sequences ending in NUL or at the
explicit read limit. The long form without a value uses 3. String mode cannot
be combined with explicit output formats. Memory use for a candidate string
is proportional to its length.

Historical offsets are octal, with a trailing dot selecting decimal and b
multiplying by 512. `--traditional` also accepts a starting label. `--` ends
option processing. Unambiguous long-option prefixes are accepted.

`--help` and `--version` are handled before business file access. Documentation
uses French for a valid BCP47 primary language fr, and English otherwise.
The version identifies NovaOS and its actual MIT implementation.

Native operation uses existing delegated input and output capabilities.
The 32-argument/2560-byte launch limit, frame-based stdin consumption, manual
registration, and the public documentation route remain integration limits.
No static OD role or shared ABI change is introduced.
