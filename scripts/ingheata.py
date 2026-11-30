"""Inghetarea (PROTOCOL 7): scrie scripts/SHA256SUMS. Se ruleaza o singura data, dupa corectura unica.

python scripts/ingheata.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun as C  # noqa: E402
import plan  # noqa: E402
import verifica  # noqa: E402


def ingheata() -> int:
    if C.SUMS.exists():
        print("OPRIT: SHA256SUMS exista deja; inghetarea se face o singura data.")
        return 2
    lipsa = [p.name for p in verifica.fisiere_inghetate() if not p.exists()]
    if lipsa:
        print("OPRIT: lipsesc fisiere: " + ", ".join(lipsa))
        return 2
    planuri = {f: C.citeste_json(C.cale_plan(f)) for f in ("pilot", "minipilot", "principal")}
    if planuri != plan.construieste_toate():
        print("OPRIT: planurile nu corespund generatorului (ruleaza scripts/plan.py).")
        return 2
    C.scrie_atomic(C.SUMS, verifica.text_manifest())
    print(f"Scris {C.SUMS.relative_to(C.ROOT)}; SHA-256 al manifestului: {verifica.sha_manifest()}")
    print("Urmeaza: commit, apoi tagul Git v1.0-inghetat (din GitHub, Releases).")
    return 0


if __name__ == "__main__":
    sys.exit(ingheata())
