# SPDX-License-Identifier: MIT
"""Mesure en lecture seule. Isoler les imports homonymes des bancs 5M et 5Z."""
import json
from pathlib import Path
import sys
from q35 import etat_banque, originaux, records, h


def verifier(chemin):
    initial = records(originaux()["inactif"])
    db, = (h(b) for (nom, _), (_, b) in initial.items() if nom == "db")
    return etat_banque(chemin, initial, db)


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1]))))
