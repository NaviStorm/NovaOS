# Consolidating the NovaOS integrator

[Français](README.md) · [Assembly](../raccordement/README.en.md) · [Offline replay](offline.md) · [Catalogue and registry](catalogue.md)

## Source ownership

NovaOS retains long-term ownership of `nova-cli`, the twelve modules below in `components/libraries/`, and both `components/Cargo.toml` and `components/Cargo.lock`.

```text
command.rs          console.rs               directory.rs
documentation.rs    documentation_iana.rs    documentation_locale.rs
focused_input.rs    lib.rs                   options.rs
process.rs          terminal_decode.rs       terminal_key.rs
```

The manifest covers fourteen CoreUtils commands, nsh and vi. Execution clients and the system builder also rely on this layout. Moving the library to Shell or CoreUtils would add a dependency for other consumers. Edit the shared modules here and check affected consumers in the assembly. Only NovaSDK owns the adjacent `vi_wire.rs`. Change it there and review the SDK pin. Keep relative paths and all nine locks. The CUT laboratory uses a separate CoreUtils variant.

The seven reserved projects have no imports of their own. The proposed [French](profile/README.md) and [English](profile/README.en.md) organization profiles are drafts. Their language links target the intended public repository after publication.

## Proposed transition, subject to review

1. Record the full commit F and its tree. Verify independent recovery, lateral history, all nine providers, effective Git destinations and disabled historical synchronization. Review publishable changes and object sizes. Once separately authorized, publish only the NaviStorm/NovaOS review branch `codex/consolidation-finale` using an explicit GitHub URL and one refspec. Check F there. Keep tags and auxiliary references out of the push.
2. After approval, read the public base again. Stop for review on divergence or any rule incompatible with the exact commit. Respect main protections and use only a fast-forward to F. Read back the commit and tree after each publication. Branch protection, review and Pages deployment are separate operations. Leave the existing Pages deployment unchanged.
3. With separate approval, prepare an empty private NovaOS-Foundation/NovaOS repository without automatic initialization. Disable Actions at repository level and verify the setting before the first push. The imported history includes a transition workflow. Check access and protection rules, including those affecting initial creation of main. Stop if they require different history. Publish only F to main. Fetch independently and require identical commits, trees and ancestry on both main branches. Confirm protection, visibility, absence of workflow runs and the default branch.
4. Only then use the Foundation checkout at `repos/NovaOS` for development. Keep the existing `OS` directory in place as the logical OS-Legacy history. Preserve chat, script, suspended tree and backup paths and existing remotes. Keep public URLs, NovaFS MPL source, lateral references, tags, evidence and the OD review. Exclude personal and suspended state. Use OS-build for outputs.
5. A future public organization profile contains only the two pages under `profile/`. Verify their links at destination. Publish no inherited policies, integrator history or Pages site as part of this step.

Restrict administrative access to creation, visibility, protections and disabling automation. Separate this from read access to providers and content write access to the approved destination. Check separately any permission needed to introduce the existing workflow. Stop on denial. [Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository) · [Organization profile](https://docs.github.com/en/organizations/collaborating-with-groups-in-organizations/customizing-your-organizations-profile)

On mismatch, pause the transition and retain the last verified integrator, F, the base, auxiliary objects and receipts. Published corrections require a new review without rewriting history. Moving repositories does not qualify native installation, self-hosting or experimental profiles.
