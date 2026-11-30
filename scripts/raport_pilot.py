"""Raportul pilotului si al mini-pilotului (PROTOCOL 6). Datele acestor faze nu intra in analiza.

python scripts/raport_pilot.py --faza pilot
python scripts/raport_pilot.py --faza minipilot      (include comparatia cu reperul pilotului si pragul)

Raportul se scrie doar din date validate: cel putin o sesiune inchisa, jurnalul identic cu ultimul punct de
control si integritatea in regula (altfel cod 2). Cu pozitii neincheiate, raportul e marcat „INCOMPLET” (cod 1).
La pilotul incheiat se scrie o singura data reperul `rezultate/pilot/reper.json`: digestul jurnalului, versiunile
cu care a rulat si contoarele. Mini-pilotul se compara cu acest reper, nu cu o reconstructie facuta de codul
curent (PROTOCOL 6.4). Pentru comparatie, ambele faze sunt evaluate cu aceeasi regula (oracolul curent), din
transcrierile salvate; evaluarile initiale raman neschimbate in jurnale.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun as C  # noqa: E402
import oracol  # noqa: E402
import verifica  # noqa: E402

CATEGORII = ("reusita", "gasita_gresit", "nota_negasita", "apel_invalid", "fara_apel", "limita")
PRAG_MEM = 5          # din 20 de sarcini cu memorie (E + I), pe celula model x conditie
PRAG_G = 3            # din 10 sarcini generale, pe celula model x conditie
PLAFON_I = 9          # din 10 sarcini implicite (PROTOCOL 6.3)


def date_validate(faza: str) -> tuple[list[dict] | None, bytes, str]:
    if not [s for s in verifica.sesiuni(faza) if s.get("tip") == "inchidere"]:
        return None, b"", f"faza {faza} nu are nicio sesiune inchisa"
    p = C.cale_rulari(faza)
    octeti = p.read_bytes() if p.exists() else b""
    pb = verifica.verifica_checkpoint(faza, exact=True, octeti=octeti)
    ok, probleme, _ = verifica.integritate(faza, octeti)
    if pb or not ok:
        return None, octeti, "; ".join(pb + probleme)
    return C.jsonl_din_octeti(octeti, p.name), octeti, ""


def contoare(rulari: list[dict], sarcini: dict, plan: dict, reevalueaza: bool) -> dict:
    """Pe (model, conditie): categoriile separat la E si I, G corecte si apeluri inutile, numitorii (valide
    si planificate), raspunsuri taiate la limita de tokeni, apeluri scrise ca text, timpul."""
    planificate: Counter = Counter()
    for b in plan["blocuri"]:
        for r in b["rulari"]:
            planificate[(b["model"], r["conditie"], sarcini[r["sarcina"]]["tip"])] += 1
    out: dict = {}
    for (m, c, tip), n in planificate.items():
        cel = out.setdefault(f"{m}|{c}", {"E": Counter(), "I": Counter(), "G": Counter(), "valide": Counter(),
                                          "planificate": Counter(), "timp": []})
        cel["planificate"][tip] = n
    for x in rulari:
        if x["stare"] != "VALIDA":
            continue
        cel = out[f"{x['model']}|{x['conditie']}"]
        rez = x["rezultat"]
        ev = oracol.evalueaza(sarcini[x["sarcina"]], x["conditie"], rez) if reevalueaza else x["evaluare"]
        cel["valide"][x["tip"]] += 1
        cel["timp"].append(rez["timp_s"])
        if x["tip"] == "G":
            cel["G"]["corecte"] += ev["corect"]
            cel["G"]["apeluri_inutile"] += ev["apel_inutil"]
        else:
            cel[x["tip"]][ev["categorie"]] += 1
            cel[x["tip"]]["corect_fara_tinta"] += bool(ev.get("corect_fara_tinta"))
        cel[x["tip"]]["taiate_la_limita"] += any(a.get("finish_reason") == "length" for a in rez["apeluri"])
        cel[x["tip"]]["apel_in_text"] += bool(rez.get("apel_in_text"))
        cel[x["tip"]]["unealta_nativa_folosita"] += any(c["valid"] for c in rez["cautari"])
    return out


def serializabil(cnt: dict) -> dict:
    return {k: {kk: (dict(vv) if isinstance(vv, Counter) else vv) for kk, vv in v.items() if kk != "timp"}
            for k, v in cnt.items()}


def compara_cu_reper(rep: dict, mini: dict) -> tuple[list[str], list[str]]:
    """Pragul de „schimbare mare”, fixat dinainte (PROTOCOL 6.4). Intoarce (atinse, neevaluabile)."""
    atinse, neevaluabile = [], []
    for cheie in sorted(set(rep) | set(mini)):
        a, b = rep.get(cheie), mini.get(cheie)
        if a is None or b is None:
            neevaluabile.append(f"{cheie}: celula lipseste intr-una dintre faze")
            continue
        incomplet = [t for t in ("E", "I", "G")
                     if a["valide"].get(t, 0) != a["planificate"].get(t, 0)
                     or b["valide"].get(t, 0) != b["planificate"].get(t, 0)]
        if incomplet:
            neevaluabile.append(f"{cheie}: observatii lipsa la {incomplet}")
            continue
        for cat in CATEGORII:
            va = a["E"].get(cat, 0) + a["I"].get(cat, 0)
            vb = b["E"].get(cat, 0) + b["I"].get(cat, 0)
            if abs(va - vb) >= PRAG_MEM:
                atinse.append(f"{cheie} {cat} (E+I): {va} -> {vb}")
        for k in ("corecte", "apeluri_inutile"):
            if abs(a["G"].get(k, 0) - b["G"].get(k, 0)) >= PRAG_G:
                atinse.append(f"{cheie} G {k}: {a['G'].get(k, 0)} -> {b['G'].get(k, 0)}")
    return atinse, neevaluabile


def _tabel(cnt: dict, tip: str) -> list[str]:
    cols = CATEGORII + ("corect_fara_tinta", "taiate_la_limita", "apel_in_text", "unealta_nativa_folosita")
    L = ["| Model | Condiție | valide/planificate | " + " | ".join(cols) + " |", "|---|---|---|" + "---|" * len(cols)]
    for cheie, v in sorted(cnt.items()):
        if v["planificate"].get(tip, 0) == 0:
            continue
        m, c = cheie.split("|")
        L.append(f"| {m} | {c} | {v['valide'].get(tip, 0)}/{v['planificate'][tip]} | "
                 + " | ".join(str(v[tip].get(k, 0)) for k in cols) + " |")
    return L


def raport(faza: str) -> int:
    with C.Rezervare(f"raport {faza}") as r:
        if r is None:
            print(C.MESAJ_REZERVAT)
            return 2
        return _raport(faza)


def _raport(faza: str) -> int:
    rulari, octeti, motiv = date_validate(faza)
    if rulari is None:
        print(f"OPRIT: {motiv}")
        return 2
    st = verifica.stare_plan(faza, rulari)
    incheiat = verifica.plan_incheiat(st)
    plan = C.citeste_json(C.cale_plan(faza))
    sarcini = C.incarca_sarcini(plan["set_sarcini"])
    cnt = contoare(rulari, sarcini, plan, reevalueaza=False)
    L = [f"# Raportul fazei {faza}{'' if incheiat else ' — INCOMPLET'}", ""]
    L.append(f"Rulări în plan: {len(st)}; valide: {sum(v == 'valida' for v in st.values())}; "
             f"invalide definitiv: {sum(v == 'invalida_definitiv' for v in st.values())}; "
             f"neîncheiate: {sum(v in ('neinceputa', 'de_reluat') for v in st.values())}.")
    for tip, titlu in (("I", "Sarcini implicite (I)"), ("E", "Sarcini explicite (E)")):
        L += ["", f"## {titlu}: categorii pe model și condiție", ""] + _tabel(cnt, tip)
    L += ["", "## Sarcini generale (G)", "",
          "| Model | Condiție | valide/planificate | corecte | apeluri inutile | tăiate la limită | apel în text |",
          "|---|---|---|---|---|---|---|"]
    for cheie, v in sorted(cnt.items()):
        if v["planificate"].get("G", 0):
            m, c = cheie.split("|")
            L.append(f"| {m} | {c} | {v['valide'].get('G', 0)}/{v['planificate']['G']} | {v['G'].get('corecte', 0)} | "
                     f"{v['G'].get('apeluri_inutile', 0)} | {v['G'].get('taiate_la_limita', 0)} | "
                     f"{v['G'].get('apel_in_text', 0)} |")
    # Criteriul de plafon (PROTOCOL 6.3) si reperul de calibrare (6.2), calculate automat.
    L += ["", "## Criteriul de plafon (PROTOCOL 6.3)", ""]
    plafon = True
    for m in C.MODELE:
        for c in ("A", "D"):
            v = cnt.get(f"{m}|{c}")
            reus, val = (v["I"].get("reusita", 0), v["valide"].get("I", 0)) if v else (0, 0)
            ok = val == 10 and reus >= PLAFON_I
            plafon &= ok
            L.append(f"- {m}, {c}: {reus}/{val} reușite la implicite{' (≥ 9)' if ok else ''}")
    L.append("**Criteriul de plafon este atins** (decizie explicită a autorului)." if plafon and incheiat
             else "Criteriul de plafon nu este atins." if incheiat else "Neevaluabil: pilotul nu este încheiat.")
    L += ["", "## Reper de calibrare (informativ, PROTOCOL 6.2)", ""]
    for m in C.MODELE:
        parti = []
        for c in ("A", "D"):
            v = cnt.get(f"{m}|{c}")
            if v:
                parti.append(f"{c}: {v['E'].get('reusita', 0)}/{v['valide'].get('E', 0)}")
        L.append(f"- {m}, explicite: " + "; ".join(parti))
    inv = [x for x in rulari if x["stare"] == "INVALIDA"]
    L += ["", "## Încercări invalide", ""]
    L += [f"- {x['id_rulare']} (încercarea {x['incercare']}): {x['detalii_eroare'].get('etapa')} — "
          f"{x['detalii_eroare'].get('mesaj')}" for x in inv] or ["- niciuna"]
    timp_model: dict = {}
    for x in rulari:
        if x["stare"] == "VALIDA":
            timp_model.setdefault(x["model"], []).append(x["rezultat"]["timp_s"])
    L += ["", "## Durata estimată a rulării principale (informativ)", ""]
    for m, t in sorted(timp_model.items()):
        L.append(f"- {m}: {statistics.mean(t):.1f} s pe rulare × 310 rulări ≈ {statistics.mean(t) * 310 / 3600:.1f} h")

    cod = 0 if incheiat else 1
    if faza == "pilot" and incheiat:
        cale_rep = C.REZULTATE / "pilot" / "reper.json"
        if cale_rep.exists():
            if C.citeste_json(cale_rep)["sha256_rulari"] != C.sha256_bytes(octeti):
                print("OPRIT: jurnalul pilotului difera de reperul salvat.")
                return 2
        else:
            C.scrie_atomic(cale_rep, json.dumps({
                "sha256_rulari": C.sha256_bytes(octeti), "octeti_rulari": len(octeti),
                "versiuni_sesiuni": {s["sesiune"]: s.get("versiuni") for s in verifica.sesiuni("pilot")
                                     if s.get("tip") == "pornire"},
                "contoare_initiale": serializabil(cnt), "ora_utc": C.acum()}, ensure_ascii=False, indent=1) + "\n")
            L += ["", "Reperul pilotului a fost salvat: `rezultate/pilot/reper.json`."]
    if faza == "minipilot":
        L += ["", "## Comparația cu reperul pilotului (prag fixat dinainte, PROTOCOL 6.4)", ""]
        cale_rep = C.REZULTATE / "pilot" / "reper.json"
        p_oct = C.cale_rulari("pilot").read_bytes() if C.cale_rulari("pilot").exists() else b""
        if not cale_rep.exists() or not incheiat:
            L.append("Pragul este **neevaluabil**: lipsește reperul pilotului sau mini-pilotul nu este încheiat.")
        elif C.citeste_json(cale_rep)["sha256_rulari"] != C.sha256_bytes(p_oct):
            L.append("Pragul este **neevaluabil**: jurnalul pilotului diferă de reperul salvat.")
        else:
            p_plan = C.citeste_json(C.cale_plan("pilot"))
            rep = contoare(C.jsonl_din_octeti(p_oct), sarcini, p_plan, reevalueaza=True)
            mini = contoare(rulari, sarcini, plan, reevalueaza=True)
            atinse, neev = compara_cu_reper(rep, mini)
            L.append("Ambele faze sunt evaluate cu oracolul curent, din transcrierile salvate.")
            if neev:
                L.append("**Celule neevaluabile:**\n" + "\n".join(f"- {n}" for n in neev))
            L.append("**Prag atins:**\n" + "\n".join(f"- {a}" for a in atinse) if atinse
                     else "**Pragul nu a fost atins** la nicio celulă evaluabilă.")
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
              f"Căutări: {caut}", f"Litera extrasă: {ev['litera']}"
              + (" | apel scris ca text" if rez.get("apel_in_text") else "")
              + (" | tăiat la limita de tokeni" if any(a.get("finish_reason") == "length" for a in rez["apeluri"]) else ""),
              "", "```", (rez["raspuns"] if rez["raspuns"] is not None else "(fără răspuns final)").strip(), "```", ""]
    C.scrie_atomic(C.REZULTATE / faza / f"{faza}.md", "\n".join(L) + "\n")
    print(f"Scris rezultate/{faza}/{faza}.md{'' if incheiat else ' (INCOMPLET)'}")
    return cod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--faza", choices=("pilot", "minipilot"), required=True)
    return raport(ap.parse_args().faza)


if __name__ == "__main__":
    sys.exit(main())
