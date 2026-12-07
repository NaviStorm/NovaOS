# Protocoles et décisions de gel · Protocols and freeze decisions

[Audit français](README.md) · [English audit](README.en.md) · [Mesures / Measurements](mesures.md)

État documentaire vérifié le 4 décembre 2026. Relire les textes, leurs errata, les registres et les obligations de licence à la sélection puis au gel. Conserver dans le registre NovaOS la version, la référence, le statut et les essais avec deux implémentations indépendantes. Une affectation IANA peut précéder la publication d'un RFC. Aucun identifiant privé proposé ici.

Documentary status checked on 4 December 2026. At selection and freeze, review specifications, errata, registries and licensing again. Record the exact edition, status, reference and tests with two independent implementations in the NovaOS registry. IANA allocation can precede RFC publication. No private identifier is proposed here.

## Primitives et formats · Primitives and formats

| Référence officielle / Primary source | Décision de conception / Design decision |
|---|---|
| [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) | ML-KEM-768 final, encapsulation de clé avec X25519, validation des entrées et traitement des erreurs suivant le protocole. / Final ML-KEM-768 with X25519, protocol-specific input validation and failure handling. |
| [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) | ML-DSA-65 obligatoire. Distinguer mode pur, préhachage et contexte. / Required ML-DSA-65. Distinguish pure mode, prehash and context. |
| [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final) | SLH-DSA est une autre famille. Suivre la norme si retenue ultérieurement. Aucun remplacement de ML-DSA-65. / Separate SLH-DSA family. Follow this standard if selected later. ML-DSA-65 stays mandatory. |
| [Ed25519](https://www.rfc-editor.org/rfc/rfc8032.html) · [X25519](https://www.rfc-editor.org/rfc/rfc7748.html) | Garder des clés et usages séparés. Ne pas convertir les clés de signature en clés d'accord. / Separate keys and uses. No conversion of signing keys to agreement keys. |
| [RFC 9881](https://www.rfc-editor.org/rfc/rfc9881.html) · [RFC 9935](https://www.rfc-editor.org/rfc/rfc9935.html) | Distinguer OID, usages de signature ML-DSA et encapsulation ML-KEM en X.509. / Separate OIDs and X.509 signature and encapsulation purposes. |
| [RFC 10073](https://www.rfc-editor.org/rfc/rfc10073.html) | Profil composite X.509 ML-DSA-65 avec Ed25519 et SHA-512, candidat pour la PKI. Respecter les encodages, contextes et clés dédiées. Les paquets NovaOS et les négociations de transport exigent leur propre contrat. / Composite ML-DSA-65 with Ed25519 and SHA-512 is a PKI candidate. Follow its encodings, contexts and dedicated keys. Package and transport formats need their own contracts. |
| [UEFI 2.11 §32](https://uefi.org/specs/UEFI/2.11/32_Secure_Boot_and_Driver_Signing.html) | Documenter les vérificateurs OEM, db/dbx, révocations et le premier composant capable de vérifier les deux signatures. / Document the OEM verifier, db/dbx, revocations and first component capable of checking both signatures. |

## Registres de transport · Transport registries

| Couche / Layer | Référence et portée / Reference and scope |
|---|---|
| TLS 1.3, accord / agreement | [IANA Supported Groups](https://www.iana.org/assignments/tls-parameters/tls-parameters.xhtml#tls-parameters-8) · [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html) (Standards Track). `X25519MLKEM768` = 4588 = `0x11EC`. Les parts ML-KEM précèdent X25519. Les deux secrets alimentent la dérivation TLS dans cet ordre. / ML-KEM shares precede X25519 and the two secrets enter TLS key derivation in that order. |
| SSH, échange / exchange | [IANA SSH](https://www.iana.org/assignments/ssh-parameters/ssh-parameters.xhtml) · [RFC 10042](https://www.rfc-editor.org/rfc/rfc10042.html) (Informational). `mlkem768x25519-sha256` enregistré, recommandation SHOULD. SHA-256 combine les secrets dans le format SSH, avec transcription et authentification de l'hôte distinctes. / Registered, SHOULD. SHA-256 combines secrets under SSH framing, separate transcript and host authentication. |
| TLS, signature | [IANA SignatureScheme](https://www.iana.org/assignments/tls-parameters/tls-parameters.xhtml#tls-signaturescheme) et [suivi IETF](https://datatracker.ietf.org/doc/draft-ietf-tls-mldsa/). `mldsa65` à `0x0905`, projet 06 en file RFC Editor lors du relevé. Signature simple. Revérifier la publication et la prise en charge des pairs. / Single signature, draft 06 in the RFC Editor queue at review. Recheck publication and peer support. |
| SSH, signature | [Registre des clés SSH](https://www.iana.org/assignments/ssh-parameters/ssh-parameters.xhtml) · [projet individuel 08](https://datatracker.ietf.org/doc/draft-sfluhrer-ssh-mldsa/). `ssh-mldsa-65` référencé, statut à revoir avant gel. / Referenced individual draft, review status before freeze. |

Pour les deux transports, vérifier séparément échange, identité de l'hôte, authentification client, certificats et politique de reprise. Un échange hybride seul laisse la signature du pair à qualifier. Ne figer aucun identifiant de signature hybride par analogie. En l'absence de profil interopérable exigé, signaler l'écart à la MOE et refuser l'usage qui exige cette assurance. Écarter les anciens identifiants expérimentaux Kyber/Dilithium. Utiliser les vecteurs publiés et les [programmes de validation NIST](https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program) applicables. Aucune certification FIPS revendiquée.

For both transports assess key exchange, host identity, client authentication, certificates and resumption separately. Hybrid exchange alone leaves peer signature assurance open. Never infer a hybrid signature identifier. Where a required interoperable profile is unavailable, report the gap and deny uses requiring that assurance. Exclude earlier experimental Kyber/Dilithium identifiers. Use published vectors and applicable NIST validation programmes. No FIPS certification is claimed.
