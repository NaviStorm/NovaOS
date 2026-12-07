#!/bin/sh
# Sortie neuve. Les deux images ont été construites dans des répertoires privés.
set -eu
racine=${1:?répertoire de sortie neuf}
candidat=${2:?répertoire de construction du candidat}
pannes=${3:?répertoire de construction du témoin de pannes}
: "${NOVAOS_TMPDIR:?répertoire temporaire NovaOS requis}"
: "${OVMF:?firmware Q35 à 1–8 CPU}"
: "${OVMF16:?firmware Q35 à 16 CPU}"
: "${OVMF_VARS:?magasin initial copié par le banc}"
sha_candidat=2739e8719378720af51f764e9b5b4191276689c25dc1214e38c90b611a198b62
sha_pannes=17df2d1921d90d23da9862a9d8f7bc322c90269b9ac863c69373cc59ff54335d
mkdir "$racine"
outil=novaOS/boot/live-6b/qualifier.py
for profil in 1 2 4-smt 6-discontinus 8-smt 16; do
    fw=$OVMF
    if test "$profil" = 16; then fw=$OVMF16; fi
    python3 -B "$outil" "$candidat" "$racine/$profil" "$profil" --calibrage \
        --sha256 "$sha_candidat" --firmware "$fw" --variables "$OVMF_VARS" >"$racine/$profil.log" 2>&1
done
for n in 5 6 7 8 9 10 11 12 13; do
    python3 -B "$outil" "$pannes" "$racine/panne-$n" 2 --calibrage --panne "$n" \
        --sha256 "$sha_pannes" --firmware "$OVMF" --variables "$OVMF_VARS" >"$racine/panne-$n.log" 2>&1
done
