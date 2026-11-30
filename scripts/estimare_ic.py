"""Estimarea dinainte a latimii IC si a verdictelor accesibile (PROTOCOL 5.5; L21). Determinist.

python scripts/estimare_ic.py

Simulare orientativa, nu calcul formal de putere. Structura e cea a designului: 30 de notite x 2 sarcini
implicite, o rulare pe sarcina si conditie, bootstrap pe notite (1.000 de extrageri pe set; analiza foloseste
10.000), 300 de seturi pe scenariu, pragul PRAG din analiza.py.

Fiecare sarcina are o probabilitate de reusita in D, p_D ~ uniform(0,1) pe notita (cele doua sarcini ale unei
notite au aceeasi p_D: corelatie intre sarcinile aceleiasi notite), iar p_B = p_D + efect, limitat la [0, 1].
Perechile (D, B) ale aceleiasi sarcini au concordanta rho: cu probabilitatea rho, B foloseste acelasi numar
aleator ca D; altfel unul nou. rho = 0 inseamna perechi independente; rho = 0,8 perechi puternic legate.
"""
from __future__ import annotations

import random
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analiza as A  # noqa: E402

N_NOTITE, PE_NOTITA, N_SETURI, N_BOOT_SIM, SEED = 30, 2, 300, 1000, 20261130
SCENARII = [("fără efect, perechi independente", 0, 0.0), ("fără efect, perechi legate (ρ = 0,8)", 0, 0.8),
            ("efect +10 pp, ρ = 0,5", 10, 0.5), ("efect +15 pp, ρ = 0,5", 15, 0.5),
            ("efect +20 pp, ρ = 0,5", 20, 0.5), ("efect +30 pp, ρ = 0,5", 30, 0.5),
            ("efect −15 pp, ρ = 0,5", -15, 0.5)]


def un_set(rng: random.Random, efect: float, rho: float) -> dict[str, float]:
    d = {}
    for n in range(N_NOTITE):
        p_d = rng.random()
        p_b = min(1.0, max(0.0, p_d + efect / 100))
        for k in range(PE_NOTITA):
            u = rng.random()
            v = u if rng.random() < rho else rng.random()
            d[f"N{n}_{k}"] = 100.0 * ((v < p_b) - (u < p_d))
    return d


def ruleaza() -> list[tuple]:
    rng = random.Random(SEED)
    grupuri = {f"N{n}": [f"N{n}_{k}" for k in range(PE_NOTITA)] for n in range(N_NOTITE)}
    chei = sorted(grupuri)
    out = []
    for nume, efect, rho in SCENARII:
        lat, verd = [], {}
        for _ in range(N_SETURI):
            d = un_set(rng, efect, rho)
            v = [A.medie_pe_extragere(d, grupuri, [rng.choice(chei) for _ in chei]) for _ in range(N_BOOT_SIM)]
            r = {"ic95": [A.percentila(v, 0.025), A.percentila(v, 0.975)]}
            lat.append((r["ic95"][1] - r["ic95"][0]) / 2)
            vv = A.verdict(r, "BD")[0].split(":")[0].split(" (")[0]
            verd[vv] = verd.get(vv, 0) + 1
        out.append((nume, statistics.median(lat), verd))
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(f"| Scenariu | semi-lățimea mediană a IC (pp) | verdicte (din {N_SETURI}) |\n|---|---|---|")
    for nume, w, verd in ruleaza():
        print(f"| {nume} | {w:.1f} | " + "; ".join(f"{k}: {v}" for k, v in sorted(verd.items(), key=lambda x: -x[1])) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
