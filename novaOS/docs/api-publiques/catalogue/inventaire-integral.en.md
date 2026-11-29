# API catalogue · expanded extraction

[Offline search](../reference/catalogue.en.html) · [Module coverage](../reference/couverture.en.html) · [Native manual](../reference/manuel.en.md) · [Français](inventaire-integral.fr.md)

Open `reference/index.en.html` in a browser supporting local scripts and `DecompressionStream("gzip")`. Search includes native APIs, historical entries and SDK observations. Select a provider, module, edition, target profile or letter and submit the search. An entry lists all observations for its identifier. Existing bookmarks to historical entries open their detailed reference.

## Interpreting an observation

An identifier denotes an object in a particular source and projection. A Linux syscall, its libc wrapper, its POSIX name and its Swift import can describe different aspects of one operation. Mapping them requires comparing their contracts. A method and a macro with the same name remain separately accessible. An SDK observation establishes presence in that edition. Dates, production architectures, behaviour, errors and replacements require their own evidence.

Microsoft’s `metadata` profile denotes inspection of an ECMA-335 assembly. Target attributes and minimum Windows requirements appear when declared on a member. Assembly, package, GIR namespace and OS versions use distinct axes. For glibc, the profile also identifies the ABI directory in the source release. An ELF export may serve implementation purposes. A system header declaration or a compiler projection alone cannot establish a documented or stable vendor contract.

Coverage reconciles the input units within each manifest’s scope, including variants retained under a common identifier. Rejected headers, unavailable modules and visibility exclusions record their reasons. Unreviewed domains remain unclassified. Reviewed native mappings link to their historical entry and the relevant NovaOS contract.

## Sources and reproducibility

The historical catalogue preserves its scripts, schemas and evidence for all 9,257 original identifiers. The `integral/` directory adds collection manifests and compressed JSON Lines objects. Each row contains the identifier, qualified name, kind, available declaration and additional facts. Each digest covers the uncompressed JSON Lines bytes sorted by identifier. Both languages use the same records. [Locked remote inputs](integral/inputs.lock.json) · [Upstream terms](licences/README.md)

- **Apple.** The Swift collector attempts every top-level framework and Darwin on each target and SDK edition. Underscored modules with unconfirmed public contracts are recorded. C and Objective-C extraction also visits nested frameworks in the current SDK. An authorized local installation supplies the Apple tools and historical SDKs. DocC prose, SDKs and vendor sources stay at their origins.
- **Windows.** The reader inspects the pinned Win32 and Direct3D assemblies together with the WinRT assembly from windows-rs. It retains types, public members, overloads, constants, decodable CLI signatures, properties and events with public accessors. Architecture-specific declarations share an identity where their nominal contract coincides. Variants and available attributes remain accessible.
- **Linux and POSIX.** Source extraction visits the release’s syscall number tables and UAPI headers. It preserves macro conditions and recognized named types. Clang extraction from Debian’s exported headers adds separate observations for two ABIs. GNU symbol version lists, glibc and musl headers and POSIX bibliographic indexes have separate scopes. The POSIX page inventory includes aliases. The optional Issue 8 reader accepts an authorized local HTML tree. Missing editions and restricted inputs remain explicit gaps.
- **Libraries and standards.** Khronos registries supply types, named members, commands, values, aliases and core/extension conditions. Qt meta-object data adds properties, signals and slots of classes tied to public headers alongside the C++ projections. The QML reader reconciles named qmldir and qmltypes exports with their properties, methods, enumerations and signals. GIR namespaces supply interfaces, properties, signals, signatures and declared versions. Installed introspection metadata can include entries marked unavailable for automatic bindings.

## Regeneration and updates

Run the commands at repository root using Python 3.12 or later. Point `NOVAOS_TMPDIR` at a private campaign directory with the required disk reserve. Building the website from Git objects works offline. Locally installed SDKs are only required to repeat their extraction.

```sh
scripts=novaOS/scripts/inventaire_externe
python3 -B "$scripts/reference_api.py" build
python3 -B "$scripts/reference_api.py" verify
python3 -B "$scripts/integral/audit.py" website
python3 -B "$scripts/integral/history.py" diff Khronos Vulkan registry --against 1.3.296 --edition 1.4.363
```

Follow the [shared reproduction procedure](reproduire-integral.md) to repeat extraction. To add an edition, pin its inputs, produce a new manifest, review differences, retain previous observations and regenerate the indexes and both manuals. A changed input digest requires provenance review. A difference between observed editions requires independent evidence before it can establish withdrawal. NovaOS implementation and adapters have separate qualification requirements.
