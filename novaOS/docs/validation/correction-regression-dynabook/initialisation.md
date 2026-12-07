# Ordre d’initialisation x86 · x86 boot dependencies

**Sources examinées en lecture seule** — Linux **7.4.0-rc2**, dépôt local `/Volumes/LinuxSources/linux`, commit `97d73c8251226cf27cc6656b4c542869bb8c69fa`. Les fichiers étudiés correspondent à ce commit. Les numéros ci-dessous nomment des lignes de cette révision. Le noyau Linux indique GPL-2.0 avec l’exception applicable aux appels système. L’examen porte sur les dépendances d’initialisation. Le correctif NovaOS reste une implémentation MIT native.

**Source provenance** — The local Linux tree, revision and line numbers above identify the read-only reference. The inspected files match HEAD. No Linux implementation code was incorporated. Each edge below means the next operation relies on an earlier state.

```mermaid
flowchart TD
  subgraph L["Linux x86, chemin natif SMP / native SMP path"]
    L1["setup_arch · ACPI/MADT · CPU possibles"] --> L2["sched_init · IRQ · timers · IRQ locales"]
    L2 --> L3["rest_init · PID 1 fixé au BSP / pinned · kthreadd"]
    L3 --> L4["clockevent BSP · pre-SMP initcalls"]
    L4 --> L5["smp_init · start_secondary · sched_init_smp"]
    L5 --> L6["driver_init · initcalls · exec init"]
  end
  subgraph B["NovaOS 39f84c67 · profil A8"]
    B1["Limine · découverte CPU · mémoire · ordonnanceur BSP"] --> B2["main_thread · inventaire ACPI/PCI"]
    B2 --> B3["Gestionnaire CPL3 · join · sleep 1 tick"]
    B3 --> B4["IRQ0 livrée / delivered → résultat PCI · arrêt BSP"]
    B3 --> B5["IRQ0 absente / missing → parent endormi · BSP idle"]
  end
  subgraph N["NovaOS · candidat corrigé / corrected candidate"]
    N1["Limine · mémoire · ordonnanceur BSP"] --> N2["BSP seul / alone · remise + ACPI → copie privée"]
    N2 --> N3["LAPIC A00 · 2 IRQ · lancement AP / AP startup"]
    N3 --> N4["Masque en ligne complet / all online"]
    N4 --> N5["Gestionnaire puis pilote CPL3 · identification"]
    N5 --> N6["Accusés de stationnement / park ACKs · verdict · HLT"]
  end
```

| Fichier Linux, fonctions et lignes | Lecture technique / interpretation |
|---|---|
| `init/main.c`, `start_kernel` 1044, appels 1066, 1075–1076, 1119, 1150–1160, 1175, 1211–1213 et 1247 | Architecture et préparation par CPU, ordonnanceur initial, infrastructure IRQ et temps, autorisation locale des interruptions, initialisation temporelle tardive et calibration. Initial scheduler readiness precedes full SMP and late clock setup. |
| `arch/x86/kernel/setup.c`, `setup_arch` 884, `early_cpu_init` 949, ACPI 1198 et 1241, MP/topologie 1242 et 1247. `arch/x86/kernel/acpi/boot.c`, `acpi_parse_x2apic` 180, `acpi_parse_lapic` 259, prise en compte des types MADT 1076–1078, lecture MADT 1282 et 1664 | MADT décrit les identités matérielles. Linux construit l’ensemble possible avant de rendre un CPU utilisable. NovaOS reçoit les descriptions multiprocesseurs par Limine et établit une correspondance des identifiants matériels avec ses indices internes. MADT information alone does not establish an online CPU. |
| `arch/x86/kernel/time.c`, `x86_late_time_init` 67–83. `arch/x86/kernel/x86_init.c`, opérations APIC/horloge 88, 102 et 135. `arch/x86/kernel/apic/apic.c`, `apic_intr_mode_init` 1365, `apic_bsp_setup` 2342, `setup_local_APIC` 1509, `x2apic_setup` 1771, `enable_IR_x2apic` 1906 | Sélection de mode, routage et préparation des horloges ont des étapes distinctes. Routing and delivery are separate from an advertised x2APIC capability. |
| `arch/x86/kernel/apic/apic.c`, `calibrate_APIC_clock` 799, `setup_boot_APIC_clock` 977–1011 et `setup_secondary_APIC_clock` 1014. `arch/x86/kernel/smpboot.c`, `native_smp_prepare_cpus` 1220–1240 | Le chemin normal prépare la source d’événements du BSP. Linux peut choisir un repli selon le mode et les horloges. NovaOS 6B.1 vérifie son compteur local et deux livraisons réelles avant de libérer les AP. The NovaOS acceptance criterion is specific to its own clock implementation. |
| `arch/x86/kernel/smpboot.c`, `native_kick_ap` 1081, `do_boot_cpu` 1015 et `start_secondary` 229–312 (online 301, IRQ 307, horloge 309, idle 312). `kernel/smp.c`, `smp_init` 1142–1151. `kernel/cpu.c`, `bringup_nonboot_cpus` 1870 et état CPUHP scheduler 2144 | Le réveil matériel d’un AP et son entrée dans l’ordonnanceur sont observables séparément. Limine fournit les points d’entrée AP à NovaOS ; l’identité, la pile, l’installation locale et l’acquittement restent des responsabilités du noyau. |
| `kernel/sched/core.c`, `sched_init` 8919, `sched_cpu_starting` 8772, `sched_cpu_activate` 8660, `sched_init_smp` 8864. `init/main.c`, `rest_init` 738, création PID 1 ligne 754, affinité initiale 763, attente 1620 ; `kernel_init_freeable` 1703, appels 1715, 1721, 1724, 1725, 1732 | PID 1 existe d’abord comme tâche noyau sur le CPU de démarrage. Des initcalls précoces existent avant SMP. Linux establishes scheduling dependencies in stages, including the completion for kthreadd and CPU hotplug states. |
| `drivers/base/init.c`, `driver_init` 21, devices 26, buses 27, plateforme 38 ; `init/main.c`, `do_basic_setup` appels 1514 et 1517, `run_init_process` 1529 puis exécution depuis 1648 | Le modèle de périphériques puis les initcalls précèdent l’exécution du programme init utilisateur sur ce chemin. Early console and platform setup can occur earlier. NovaOS consulte un processus Ring 3, puis peut charger un ELF de pilote pour sa seule identification. Sa progression dépend donc d’une jonction de processus. |

**Diagnostic architectural.** L’ordonnanceur BSP était correctement entré. Le branchement terminal spécifique à A8 violait une dépendance d’initialisation déjà fournie par le noyau. Le correctif rétablit l’ordre des consommateurs et conserve la fenêtre de lecture réservée au BSP. Le mode, le nombre de CPU ou la présence d’une DMAR ne déclenchent aucune exception par constructeur. Le calibrage et l’algorithme de l’ordonnanceur restent ceux de NovaOS.

**Architectural diagnosis.** The A8 branch ran to completion or blocked before control could reach the existing local-clock and AP startup code. A userspace child could finish during this interval, leaving its sleeping parent dependent on the legacy tick. Capture loader-owned data while the BSP scratch mapping is legal. Start and acknowledge the clock and CPUs before making process completion a dependency. This fixes the implementation of the boot sequence and preserves the Ring 3 driver boundary. The original Dynabook interrupt state remains unknown.

Relecture locale d’un extrait à sa révision exacte / repeatable local lookup:

```sh
git -C /Volumes/LinuxSources/linux show 97d73c8251226cf27cc6656b4c542869bb8c69fa:init/main.c | nl -ba | sed -n '1703,1733p'
git show 5879dc09b7844eecaacf4886bc1d34745e4e9045:novaOS/kernel/src/main.rs | nl -ba | sed -n '105,113p;147,150p'
git log -S 'admission_a8::executer()' -- novaOS/kernel/src/main.rs
```
