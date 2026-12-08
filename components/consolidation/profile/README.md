# NovaOS Foundation

[English](https://github.com/NovaOS-Foundation/.github/blob/main/profile/README.en.md)

NovaOS est un projet de système d’exploitation pour x86_64 et AArch64. Le [dépôt public NovaOS](https://github.com/NaviStorm/NovaOS) donne accès à l’historique, aux décisions d’architecture et aux preuves publiées. La portée de chaque résultat dépend de la révision, du profil et de la cible indiqués.

## Organisation des sources

L’intégrateur NovaOS assemble neuf composants à des révisions précises. NovaCoreUtils, NovaFS, NovaSDK, NovaKernel, NovaDrivers, NovaShell, NovaNet et NovaAuth fournissent des sources. NovaKeyStore fournit deux contrats de conception, en français et en anglais. La migration de ces contrats ne qualifie aucun service de garde de clés.

Sept noms sont réservés pour des travaux futurs. Il s’agit de NovaCompatPOSIX, NovaCompatDarwin, NovaCompatWin32, NovaToolchain, NovaUI, NovaWM et NovaGPU. Aucun ensemble de sources propre à ces projets n’a été extrait pendant cette migration.

## Consulter les preuves

Le [guide public d’assemblage](https://github.com/NaviStorm/NovaOS/blob/accf28479ba381577ac6ab9e572b28e95fdbc26c/components/raccordement/README.md) décrit les dépendances de cette révision. Les dépôts de développement de NovaOS Foundation sont privés et leur accès nécessite une autorisation. Cet accès est nécessaire pour reconstituer l’assemblage complet. Les documents et les preuves publics restent consultables sans cette autorisation.
