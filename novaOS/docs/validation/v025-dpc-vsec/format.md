# Annexe du relevé optique · Optical report appendix

[Retour à la fiche / Back to record](campagne.md) · [Producteur / Producer](../../../boot/preparation-a8/annexe_optique.rs) · [Lecteur / Reader](../../../boot/collecte-pci/relire.py) · [Tests](../../../boot/collecte-pci/test_retour.py)

Format de diagnostic privé, sans nouveau sélecteur, IPC ou droit d'accès. Il réutilise le transport NVP1 et le préfixe NVPCID01. Le lecteur accepte un relevé EFI historique seul (`NovaOS/PCI/1`) ou le préfixe suivi d'une annexe complète (`NovaOS/PCI/1+natif1`). Utiliser ce lecteur pour les nouveaux relevés. Les anciens outils exigeant une égalité stricte avec la remise EFI doivent recevoir le préfixe restauré.

Private diagnostic format using the existing NVP1 transport and NVPCID01 prefix. No new selector, IPC or access right. This reader accepts both EFI-only historical reports and the extended schema above. Use it for new reports. Give older tools that compare directly with the EFI handoff the restored prefix.

Tous les entiers sont non signés, petit-boutistes, sans remplissage. Les textes sont UTF-8 sans terminateur. Les TLV sont ordonnés 12, puis tous les 13, puis tous les 14. Leur en-tête de 16 octets contient type u8, état u8, index u16, longueur du contenu u32 et champ natif u64. Ce dernier remplace la colonne EFI de statut pour ces trois types.

Unsigned little-endian integers, no padding, UTF-8 without terminators. Order is 12, all 13s, then all 14s. Each 16-byte header holds type u8, state u8, index u16, payload length u32 and native field u64 in the former EFI status slot.

| Type | État / State | Index | Champ / Field | Contenu / Payload |
|---|---|---|---|---|
| 12 | 0 ou/or 1 retrait incertain / uncertain unmap | 1 | nombre de retraits vérifiés / verified unmaps | u32 × 3 longueur EFI, fonctions, unités / EFI length, functions, units. u16 × 2 longueurs veto, arrêt / veto and stop lengths. Puis les deux textes / then both strings |
| 13 | 0 observation, 1 refus / refusal, 2 absente / missing | 0 | segment << 16, bus << 8, devfn combinés par OU / combined using OR | u32 ID, u32 classe et révision / class and revision (EFI), u16 longueur du motif / reason length, texte / string, puis / then (u16 déplacement / offset, u32 mot / word) × N |
| 14 | 0 lecture / read, 1 refus / refusal | segment | base DMAR | si succès / success, VER u32, CAP u64, ECAP u64, GSTS u32, FSTS u32. Sinon motif / otherwise reason |

L'état local 0 du type 13 peut coexister avec un veto global. Les mots n'accordent jamais un droit de lecture supplémentaire. Leur ordre ne représente pas toutes les répétitions du bus. Une fonction sans observation n'a aucun mot. Un arrêt global peut limiter le nombre de fonctions effectivement lues. Un refus ou un retrait incertain interdit d'utiliser les résultats comme preuve d'admission. L'annexe ne suit aucun pointeur DMA hérité.

Local type 13 state 0 can coexist with a global veto. Words never confer additional read rights. Order is not a trace of every bus repetition. A missing function has no words. Global interruption may restrict coverage. A refusal or uncertain unmap prevents using the result as admission evidence. No inherited DMA pointer is followed.

Pour retrouver la remise EFI, prendre les N premiers octets du binaire vérifié (N = longueur EFI du type 12) et remettre N en u32 à l'offset 8. Le lecteur calcule ce SHA séparé sous `sha256_efi`. Il vérifie la cohérence interne de l'annexe, pas la véracité des données matérielles. Conserver le fichier binaire entier lié au SHA du flux.

To recover the EFI handoff, take the first N bytes of the verified binary (N is the type 12 EFI length) and write N as a u32 at offset 8. The reader computes this separate digest as `sha256_efi`. It checks structural consistency. Hardware truth requires independent evidence. Keep the entire binary bound to the stream digest.
