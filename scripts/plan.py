"""Planurile rularilor (PROTOCOL 4.2). Deterministe: regenerarea produce exact aceleasi fisiere.

python scripts/plan.py

- Un bloc = un model; in bloc, toate perechile (sarcina, conditie) in ordine amestecata, ca toate conditiile sa
  ruleze in acelasi interval de timp. Ordinea blocurilor: 4B, apoi 9B. Conditia C nu se aplica sarcinilor G.
- Seed-ul unei rulari depinde doar de (faza, sarcina): este acelasi pentru toate conditiile si ambele modele
  (comparatie pereche). seed = (SHA-256("cm|faza|sarcina|k") mod 200000) * 10000 + 5000, cu k = 0, 1, ...
  pana la primul seed liber. Apelurile modelului adauga +0..+3. Seed-urile seriei verificare-sau-model-mai-mare
  (data/seeduri_anterioare.json) sunt multipli de 10000, iar apelurile lor adauga +0..+5; resturile difera,
  deci intervalele nu se pot suprapune. Verificarea se face oricum si explicit (L18).
"""
from __future__ import annotations

import hashlib
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun as C  # noqa: E402
import agent  # noqa: E402

SEED_PLAN = 20261130
FAZE_PLAN = {"pilot": "pilot", "minipilot": "pilot", "principal": "principal"}   # faza -> setul de sarcini
DECALAJ_APELURI = agent.MAX_APELURI                                              # seed + 0 .. seed + 3


def _seed(faza: str, sarcina: str, k: int) -> int:
    h = int(hashlib.sha256(f"cm|{faza}|{sarcina}|{k}".encode("utf-8")).hexdigest(), 16)
    return (h % 200_000) * 10_000 + 5_000


def seeduri_anterioare() -> list[int]:
    return C.citeste_json(C.DATA / "seeduri_anterioare.json")["seeduri"]


def interval_ocupat_anterior() -> set[int]:
    """Toate seed-urile de apel ale seriei anterioare: seed + 0..5."""
    return {s + d for s in seeduri_anterioare() for d in range(6)}


def construieste(faza: str, ocupate: set[int]) -> dict:
    sarcini = C.incarca_sarcini(FAZE_PLAN[faza])
    seeds = {}
    for sid in sorted(sarcini):
        k = 0
        while any(_seed(faza, sid, k) + d in ocupate for d in range(DECALAJ_APELURI)):
            k += 1
        s = _seed(faza, sid, k)
        ocupate.update(s + d for d in range(DECALAJ_APELURI))
        seeds[sid] = s
    rng = random.Random(f"{SEED_PLAN}|{faza}")
    blocuri = []
    for model in C.MODELE:
        perechi = [(sid, c) for sid in sorted(sarcini) for c in C.CONDITII
                   if not (c == "C" and sarcini[sid]["tip"] == "G")]
        rng.shuffle(perechi)
        blocuri.append({"bloc": len(blocuri) + 1, "model": model, "model_id": C.MODELE[model],
                        "rulari": [{"id": f"{faza}-{model}-{sid}-{c}", "sarcina": sid, "conditie": c,
                                    "seed": seeds[sid]} for sid, c in perechi]})
    return {"faza": faza, "set_sarcini": FAZE_PLAN[faza], "seed_plan": SEED_PLAN, "blocuri": blocuri}


def construieste_toate() -> dict:
    ocupate = set(interval_ocupat_anterior())
    return {f: construieste(f, ocupate) for f in ("pilot", "minipilot", "principal")}


def verifica_seeduri(planuri: dict) -> list[str]:
    """Seed-urile: unul pe (faza, sarcina), acelasi in toate conditiile si modelele; intervalele de apel
    disjuncte intre (faza, sarcina) diferite si disjuncte de seria anterioara."""
    probleme = []
    pe_cheie: dict[tuple, set] = {}
    for f, p in planuri.items():
        for b in p["blocuri"]:
            for r in b["rulari"]:
                pe_cheie.setdefault((f, r["sarcina"]), set()).add(r["seed"])
    for cheie, s in pe_cheie.items():
        if len(s) != 1:
            probleme.append(f"{cheie}: seed-uri diferite intre conditii/modele: {sorted(s)}")
    anterior = interval_ocupat_anterior()
    vazute: dict[int, tuple] = {}
    for cheie, s in pe_cheie.items():
        for seed in s:
            for d in range(DECALAJ_APELURI):
                x = seed + d
                if x in anterior:
                    probleme.append(f"{cheie}: seed de apel {x} folosit in seria anterioara")
                if x in vazute and vazute[x] != cheie:
                    probleme.append(f"{cheie}: seed de apel {x} coincide cu {vazute[x]}")
                vazute[x] = cheie
            if not 0 < seed + DECALAJ_APELURI < 2 ** 31:
                probleme.append(f"{cheie}: seed {seed} in afara intervalului")
    return probleme


def main() -> int:
    planuri = construieste_toate()
    probleme = verifica_seeduri(planuri)
    if probleme:
        print("OPRIT: seed-uri invalide:\n  " + "\n  ".join(probleme))
        return 2
    for f, p in planuri.items():
        C.scrie_json(C.cale_plan(f), p)
        print(f"{f}: {sum(len(b['rulari']) for b in p['blocuri'])} rulari in {len(p['blocuri'])} blocuri")
    return 0


if __name__ == "__main__":
    sys.exit(main())
