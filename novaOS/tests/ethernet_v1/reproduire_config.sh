#!/bin/sh
# Rejouer le profil réseau configurable sur le banc Darwin. Les preuves vont dans un dossier neuf.
set -eu
if [ "$#" != 1 ]; then
    echo 'Usage: sh novaOS/tests/ethernet_v1/reproduire_config.sh DOSSIER_DE_PREUVES_NEUF' >&2
    exit 2
fi
mkdir -m 700 "$1"
preuves=$(cd "$1" && pwd -P)
banc=$(cd "$(dirname "$0")" && pwd -P)
depot=$(cd "$banc/../../.." && pwd -P)
build=$(cd "$depot/../OS-build" && pwd -P)
cd "$depot"
python3 -c 'import shutil, sys; sys.exit(shutil.disk_usage(sys.argv[1]).free < (32 << 30))' "$build"
temporaire=$(mktemp -d "$build/reseau-config.XXXXXXXX")
nettoyer() {
    code=$?
    trap - EXIT
    # Seul le répertoire privé créé par mktemp appartient à cette campagne.
    if [ "$code" -ne 0 ]; then
        echo "Reproduction interrompue. Consulter le journal privé dans $preuves." >&2
    fi
    rm -rf -- "$temporaire"
    df -k "$build"
    exit "$code"
}
trap nettoyer EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
export PYTHONDONTWRITEBYTECODE=1
python3 "$banc/qualifier_config_hote.py" "$temporaire/hotes"
for arch in q35 arm; do
    for cas in config4 config6 config-shell reseau udp tcp4 historique-88b5; do
        python3 "$banc/qualifier_ipv4.py" "$temporaire/final" --arch "$arch" --cas "$cas" \
            > "$preuves/en-cours.log" 2>&1
        echo "$arch $cas OK"
    done
    elf="$temporaire/final/config-shell/$arch/observation/novaos.elf"
    python3 "$banc/qualifier_ipv4.py" "$temporaire/operateur" --arch "$arch" --cas config-shell \
        --elf-qualifie "$elf" --commandes "$banc/commandes_config_fr.txt" > "$preuves/en-cours.log" 2>&1
    python3 "$banc/qualifier_ipv4.py" "$temporaire/sonde" --arch "$arch" --cas config-shell \
        --elf-qualifie "$elf" --sonder-adresses > "$preuves/en-cours.log" 2>&1
done
kit="$temporaire/sdk"
mkdir -p "$kit/source"
python3 "$banc/sdk_udp.py" --pack "$kit/sdk-source.tar.gz"
tar -xzf "$kit/sdk-source.tar.gz" -C "$kit/source"
for arch in aarch64 x86_64; do
    python3 "$kit/source/sdk.py" --protocol config --arch "$arch" --out "$kit/$arch" > "$kit/$arch.log"
done
python3 "$banc/preuves_config.py" --campagne "$temporaire" --preuves "$preuves" --sources --tcpdump
rm -- "$preuves/en-cours.log"
