# Using NovaFS from nsh in QEMU

[Français](nsh-novafs-6f.md) · [Lease contract](contrat-volume-6f.en.md) · [Results](validation/nsh-novafs-6f/report.en.md) · [Reproduction](validation/nsh-novafs-6f/reproduction.md)

On ArmVirt the USB keyboard sends input to the shell’s private channel. The file service mounts the session’s P9 volume before the prompt appears. Commands use the native file protocol and objects delegated from the current directory. The Q35 combination of native xHCI input and storage is subject to the refusal documented in the lease contract.

| Operation | At the `nsh> ` prompt |
|---|---|
| Navigation and metadata | `pwd`, `cd documents`, `ls -l`, `cd /` |
| Free space | `df` reports bytes per block, capacity in blocks and available blocks after pending reservations. |
| Reading | `cat /documents/exemple.txt`, `head -n1 /lignes`, `tail -n1 /lignes` |
| Creation and copying | `mkdir trial`, `touch trial/empty`, `cp /controle trial/copy` |
| Rename and removal | `mv trial/copy trial/data`, `rm trial/data`, `rm trial/empty`, `rmdir trial` |
| Composition | `cat /documents/exemple.txt \| wc -l`, `nsh examen.nsh` |
| Documentation | `export LANG=en`, `ls --help`, `ls --version`, `man ls`, `man df` |
| Status | `echo $?` shows the previous command’s status. Use `exit` to close the session. |

After following the build instructions, run `python3 -B novaOS/tests/nsh_6f/native.py aarch64 console 4096` from a foreground terminal. The bench creates one disposable volume. Terminal keystrokes reach the emulated USB keyboard. Use `exit` to close the session or Ctrl+] to withdraw the keyboard. This command removes its temporary volume when it finishes. The automated persistence test reattaches the same disk file to a fresh VM.

Tab completes paths from accessible directory entries. The manual renders as text through the session output capability. The focused keyboard driver retains exclusive access to physical events. P9 enforces its existing file permissions and publication rules. For example the copy test uses a free destination name and an independent reader compares binary contents.

The guest profile has no `find` or `grep` executable. The separate `codex/grep-natif-0240` branch documents a Darwin executable and a selection engine built for NovaOS. Existing pipelines work between supported commands. General `>` redirection and multi-volume accounting are unavailable. The built-in manuals document options and return codes for the shipped commands.
