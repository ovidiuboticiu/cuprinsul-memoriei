"""Raportul pilotului si al mini-pilotului (PROTOCOL 6). Datele pilotului nu intra in analiza.

python scripts/raport_pilot.py --faza pilot
python scripts/raport_pilot.py --faza minipilot      (include comparatia cu pilotul si pragul de „schimbare mare”)

Raportul se scrie doar din date validate: cel putin o sesiune inchisa a fazei, jurnalul identic cu ultimul punct
de control si integritatea in regula (altfel cod 2). Cu pozitii neincheiate, raportul e marcat „INCOMPLET” (cod 1).
"""
from __future__ import annotations

import argparse
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun as C  # noqa: E402
import verifica  # noqa: E402

CATEGORII = ("reusita", "gasita_gresit", "nota_negasita", "apel_invalid", "fara_apel", "limita")
PRAG_MEM = 5          # din 20 de sarcini cu memorie (E + I), pe celula model x conditie
PRAG_G = 3            # din 10 sarcini generale, pe celula model x conditie


def date_validate(faza: str) -> tuple[list[dict] | None, str]:
    if not [s for s in verifica.sesiuni(faza) if s.get("tip") == "inchidere"]:
        return None, f"faza {faza} nu are nicio sesiune inchisa"
    pb = verifica.verifica_checkpoint(faza, exact=True)
    ok, probleme, _ = verifica.integritate(faza)
    if pb or not ok:
        return None, "; ".join(pb + probleme)
    return C.citeste_jsonl(C.cale_rulari(faza)), ""


def contoare(rulari: list[dict]) -> dict:
    """Pe (model, conditie): categoriile la E+I, corecte si apeluri inutile la G, timp."""
    out: dict = {}
    for x in rulari:
        if x["stare"] != "VALIDA":
            continue
        c = out.setdefault((x["model"], x["conditie"]), {"cat": Counter(), "g_corect": 0, "g_inutil": 0, "timp": []})
        ev = x["evaluare"]
        if x["tip"] == "G":
            c["g_corect"] += ev["corect"]
            c["g_inutil"] += ev["apel_inutil"]
        else:
            c["cat"][ev["categorie"]] += 1
        c["timp"].append(x["rezultat"]["timp_s"])
    return out


def compara_minipilot(p: dict, m: dict) -> list[str]:
    """Pragul de „schimbare mare”, fixat dinainte (PROTOCOL 6.4)."""
    atinse = []
    for cheie in sorted(set(p) | set(m)):
        a, b = p.get(cheie), m.get(cheie)
        if a is None or b is None:
            atinse.append(f"{cheie}: celula lipseste intr-una dintre faze")
            continue
        for cat in CATEGORII:
            if abs(a["cat"][cat] - b["cat"][cat]) >= PRAG_MEM:
                atinse.append(f"{cheie} {cat}: {a['cat'][cat]} -> {b['cat'][cat]}")
        for k in ("g_corect", "g_inutil"):
            if abs(a[k] - b[k]) >= PRAG_G:
                atinse.append(f"{cheie} {k}: {a[k]} -> {b[k]}")
    return atinse


def raport(faza: str) -> int:
    rulari, motiv = date_validate(faza)
    if rulari is None:
        print(f"OPRIT: {motiv}")
        return 2
    st = verifica.stare_plan(faza, rulari)
    incomplet = any(v in ("neinceputa", "de_reluat") for v in st.values())
    plan = C.citeste_json(C.cale_plan(faza))
    sarcini = C.incarca_sarcini(plan["set_sarcini"])
    cnt = contoare(rulari)
    L = [f"# Raportul fazei {faza}{' — INCOMPLET' if incomplet else ''}", ""]
    L.append(f"Rulări în plan: {len(st)}; valide: {sum(v == 'valida' for v in st.values())}; "
             f"invalide definitiv: {sum(v == 'invalida_definitiv' for v in st.values())}; "
             f"neîncheiate: {sum(v in ('neinceputa', 'de_reluat') for v in st.values())}.")
    L += ["", "## Sarcini cu memorie (E + I): categorii pe model și condiție", "",
          "| Model | Condiție | " + " | ".join(CATEGORII) + " | timp mediu (s) |",
          "|---|---|" + "---|" * len(CATEGORII) + "---|"]
    for (m, c), v in sorted(cnt.items()):
        L.append(f"| {m} | {c} | " + " | ".join(str(v["cat"][k]) for k in CATEGORII)
                 + f" | {statistics.mean(v['timp']):.1f} |")
    L += ["", "## Sarcini generale (G)", "", "| Model | Condiție | corecte | apeluri inutile |", "|---|---|---|---|"]
    for (m, c), v in sorted(cnt.items()):
        if c != "C":
            L.append(f"| {m} | {c} | {v['g_corect']} | {v['g_inutil']} |")
    inv = [x for x in rulari if x["stare"] == "INVALIDA"]
    L += ["", "## Încercări invalide", ""]
    L += [f"- {x['id_rulare']} (încercarea {x['incercare']}): {x['detalii_eroare']['etapa']} — "
          f"{x['detalii_eroare']['mesaj']}" for x in inv] or ["- niciuna"]
    timp_model = {}
    for x in rulari:
        if x["stare"] == "VALIDA":
            timp_model.setdefault(x["model"], []).append(x["rezultat"]["timp_s"])
    L += ["", "## Durata estimată a rulării principale (informativ)", ""]
    for m, t in sorted(timp_model.items()):
        L.append(f"- {m}: {statistics.mean(t):.1f} s pe rulare × 310 rulări ≈ {statistics.mean(t) * 310 / 3600:.1f} h")
    if faza == "minipilot":
        rp, motiv_p = date_validate("pilot")
        st_p = verifica.stare_plan("pilot", rp) if rp is not None else {}
        L += ["", "## Comparația cu pilotul (prag fixat dinainte)", ""]
        if rp is None or incomplet or any(v in ("neinceputa", "de_reluat") for v in st_p.values()):
            L.append("Pragul este **neevaluabil** (una dintre faze nu este completă sau integră).")
        else:
            atinse = compara_minipilot(contoare(rp), cnt)
            L.append("**Prag atins:**\n" + "\n".join(f"- {a}" for a in atinse) if atinse
                     else "**Pragul nu a fost atins** la nicio celulă.")
    L += ["", "## Toate răspunsurile (pentru verificarea manuală a oracolului)", ""]
    for x in sorted(rulari, key=lambda y: (y["sarcina"], y["model"], y["conditie"], y["incercare"])):
        if x["stare"] != "VALIDA":
            continue
        s, ev, rez = sarcini[x["sarcina"]], x["evaluare"], x["rezultat"]
        caut = "; ".join(f"„{c['interogare']}” → {','.join(c['rezultate']) or '-'}" if c["valid"]
                         else f"invalid ({c['nume']}: {c['argumente']})" for c in rez["cautari"]) or "fără căutări"
        L += [f"### {x['sarcina']} | {x['model']} | {x['conditie']} — {ev['categorie']}",
              f"Cerere: {s['cerere']} | corect: {s['corect']} ({s['variante'][s['corect']]}) | "
              f"notița-țintă: {s['notita'] or '-'}",
              f"Căutări: {caut}", f"Litera extrasă: {ev['litera']}", "", "```",
              (rez["raspuns"] if rez["raspuns"] is not None else "(fără răspuns final)").strip(), "```", ""]
    C.scrie_atomic(C.REZULTATE / faza / f"{faza}.md", "\n".join(L) + "\n")
    print(f"Scris rezultate/{faza}/{faza}.md{' (INCOMPLET)' if incomplet else ''}")
    return 1 if incomplet else 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--faza", choices=("pilot", "minipilot"), required=True)
    return raport(ap.parse_args().faza)


if __name__ == "__main__":
    sys.exit(main())
