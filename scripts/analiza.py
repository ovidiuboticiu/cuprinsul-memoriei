"""Analiza confirmatorie (PROTOCOL 5). Se scrie si se ingheata inainte de rulare si se executa o singura data.

python scripts/analiza.py              (cere planul principal complet)
python scripts/analiza.py --partial    (analiza partiala, marcata „PARTIAL”; dupa ea rularea principala nu continua)

Masura principala: reusita = „litera corecta si tinta prezenta” (vezi oracol.py) la cele 60 de sarcini implicite.
Comparatia principala, pe fiecare model: dBD = reusita(B) - reusita(D), in puncte procentuale, pereche pe sarcina.
IC 95%: bootstrap pe notite (cele 30 de notite-tinta, fiecare cu cele 2 sarcini implicite ale ei), 10.000 de
extrageri, seed SEED_BOOT, intervale percentilice. Prag de relevanta practica: PRAG pp.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun as C  # noqa: E402
import verifica  # noqa: E402

PRAG = 15.0
N_BOOT = 10_000
SEED_BOOT = 20261130
NAN = float("nan")
CATEGORII = ("reusita", "gasita_gresit", "nota_negasita", "apel_invalid", "fara_apel", "limita")
VERDICTE = {
    "BD": ("practic fără efect: cuprinsul nu adaugă relevant peste reamintire",
           "cuprinsul ajută peste reamintire (B > D)",
           "cuprinsul strică față de reamintire (B < D)"),
    "BA": ("practic fără efect: cuprinsul cu reamintire nu schimbă relevant față de unealta simplă",
           "cuprinsul cu reamintire ajută față de unealta simplă (B > A)",
           "cuprinsul cu reamintire strică față de unealta simplă (B < A)"),
}


# ---------------------------------------------------------------- statistici

def percentila(v: list[float], q: float) -> float:
    v = sorted(v)
    if not v:
        return NAN
    poz = (len(v) - 1) * q
    j = int(poz)
    f = poz - j
    return v[j] if j + 1 >= len(v) else v[j] * (1 - f) + v[j + 1] * f


def succese(rulari: list[dict]) -> dict:
    """(model, sarcina, conditie) -> 0/1, din rularile valide (incercarea valida)."""
    return {(x["model"], x["sarcina"], x["conditie"]): int(x["evaluare"]["reusita"])
            for x in rulari if x["stare"] == "VALIDA"}


def diferente(s: dict, model: str, sarcini: list[dict], c1: str, c2: str) -> dict[str, float]:
    """sarcina -> 100 * (s[c1] - s[c2]), doar pentru sarcinile cu ambele conditii valide."""
    out = {}
    for t in sarcini:
        a, b = s.get((model, t["id"], c1)), s.get((model, t["id"], c2))
        if a is not None and b is not None:
            out[t["id"]] = 100.0 * (a - b)
    return out


def medie_pe_extragere(d: dict[str, float], grupuri: dict[str, list[str]], extragere: list[str]) -> float:
    vals = [d[t] for g in extragere for t in grupuri[g] if t in d]
    return statistics.fmean(vals) if vals else NAN


def extrageri(grupuri: dict[str, list[str]]) -> list[list[str]]:
    rng = random.Random(SEED_BOOT)
    chei = sorted(grupuri)
    return [[rng.choice(chei) for _ in chei] for _ in range(N_BOOT)]


def estimeaza(d: dict[str, float], grupuri: dict[str, list[str]], ex: list[list[str]]) -> dict:
    est = statistics.fmean(d.values()) if d else NAN
    v = [medie_pe_extragere(d, grupuri, e) for e in ex]
    ic = [NAN, NAN] if any(x != x for x in v) or not d else [percentila(v, 0.025), percentila(v, 0.975)]
    notite = sorted(g for g, ts in grupuri.items() if any(t in d for t in ts))
    return {"estimare": est, "ic95": ic, "n_sarcini": len(d), "n_notite": len(notite),
            "discordante_plus": sum(1 for x in d.values() if x > 0),
            "discordante_minus": sum(1 for x in d.values() if x < 0),
            "ic_degenerat": bool(d) and ic[0] == ic[1]}


def verdict(r: dict, cheie: str) -> tuple[str, str]:
    lo, hi = r["ic95"]
    fara, ajuta, strica = VERDICTE[cheie]
    if lo != lo or hi != hi:
        v = "neconcludent (IC nedefinit)"
    elif -PRAG < lo and hi < PRAG:
        v = fara + (" (IC exclude 0)" if lo > 0 or hi < 0 else "")
    elif lo > 0:
        v = ajuta
    elif hi < 0:
        v = strica
    else:
        v = "neconcludent"
    r["depaseste_pragul"] = (lo == lo and lo > PRAG) or (hi == hi and hi < -PRAG)
    opus = (f"IC observat [{lo:+.1f}; {hi:+.1f}] pp. „{ajuta}” ar fi cerut limita inferioară > 0 (și superioară "
            f"≥ +{PRAG:g}); „{strica}” ar fi cerut limita superioară < 0 (și inferioară ≤ −{PRAG:g}); "
            f"„practic fără efect” ar fi cerut IC complet în (−{PRAG:g}; +{PRAG:g}); "
            "„neconcludent” = IC care conține 0 și iese din acest interval. „Ajută”/„strică” arată direcția; "
            f"un beneficiu (sau o pierdere) de peste {PRAG:g} pp ar cere ca întregul IC să fie dincolo de ±{PRAG:g}.")
    return v, opus


# ---------------------------------------------------------------- incarcare si verificari

def verificari_inainte(partial: bool) -> tuple[list[dict] | None, bytes, str]:
    """Toate verificarile si datele provin din aceeasi citire a jurnalului, facuta sub rezervare."""
    pb = verifica.verifica_sums()
    if pb:
        return None, b"", "fisierele difera de versiunea inghetata: " + "; ".join(pb)
    man = verifica.sha_manifest()
    alte = {s.get("sha256_manifest") for s in verifica.sesiuni("principal") if s.get("tip") in ("pornire", "inchidere")}
    if not alte or alte != {man}:
        return None, b"", "sesiunile principale lipsesc sau au rulat cu alt manifest"
    p = C.cale_rulari("principal")
    octeti = p.read_bytes() if p.exists() else b""
    pb = verifica.verifica_checkpoint("principal", exact=True, octeti=octeti)
    ok, probleme, _ = verifica.integritate("principal", octeti)
    if pb or not ok:
        return None, octeti, "; ".join(pb + probleme)
    rulari = C.jsonl_din_octeti(octeti, p.name)
    st = verifica.stare_plan("principal", rulari)
    if not partial and not verifica.plan_incheiat(st):
        return None, octeti, "planul principal nu este complet (foloseste --partial doar daca s-a decis oprirea)"
    return rulari, octeti, ""


def calculeaza(rulari: list[dict], octeti: bytes, partial: bool) -> dict:
    sarcini = C.incarca_sarcini("principal")
    impl = [s for s in sarcini.values() if s["tip"] == "I"]
    grupuri: dict[str, list[str]] = {}
    for s in impl:
        grupuri.setdefault(s["notita"], []).append(s["id"])
    ex = extrageri(grupuri)
    s = succese(rulari)
    st = verifica.stare_plan("principal", rulari)
    plan = C.citeste_json(C.cale_plan("principal"))
    rez: dict = {"partial": partial, "prag_pp": PRAG, "n_boot": N_BOOT, "seed_boot": SEED_BOOT,
                 "sha256_rulari": C.sha256_bytes(octeti), "octeti_rulari": len(octeti),
                 "sha256_manifest": verifica.sha_manifest(), "modele": {}}
    # Rulari invalide: numitorul = pozitiile incheiate (valide + invalide definitiv), si pe model x conditie.
    incheiate = [i for i, v in st.items() if v in ("valida", "invalida_definitiv")]
    n_def = sum(st[i] == "invalida_definitiv" for i in incheiate)
    pe_celula: dict = {}
    for b in plan["blocuri"]:
        for r in b["rulari"]:
            cel = pe_celula.setdefault(f"{b['model']}|{r['conditie']}", {"invalide_definitiv": 0, "incheiate": 0,
                                                                         "neincheiate": 0})
            if st[r["id"]] == "invalida_definitiv":
                cel["invalide_definitiv"] += 1
            if st[r["id"]] in ("valida", "invalida_definitiv"):
                cel["incheiate"] += 1
            else:
                cel["neincheiate"] += 1
    rez["infrastructura"] = {"invalide_definitiv": n_def, "pozitii_incheiate": len(incheiate),
                             "pozitii_in_plan": len(st),
                             "proportie_din_incheiate": (n_def / len(incheiate)) if incheiate else NAN,
                             "pe_model_conditie": pe_celula}
    rez["afectat_de_infrastructura"] = bool(incheiate) and n_def > 0.05 * len(incheiate)
    d_bd = {}
    for m in C.MODELE:
        r: dict = {}
        r["implicite_rate"] = {}
        for c in C.CONDITII:
            vals = [s[(m, t["id"], c)] for t in impl if (m, t["id"], c) in s]
            r["implicite_rate"][c] = {"reusite": sum(vals), "valide": len(vals),
                                      "rata": 100.0 * sum(vals) / len(vals) if vals else NAN}
        d_bd[m] = diferente(s, m, impl, "B", "D")
        r["BD"] = estimeaza(d_bd[m], grupuri, ex)
        r["BD"]["verdict"], r["BD"]["opus"] = verdict(r["BD"], "BD")
        r["BA"] = estimeaza(diferente(s, m, impl, "B", "A"), grupuri, ex)
        r["BA"]["verdict"], r["BA"]["opus"] = verdict(r["BA"], "BA")
        r["descriptiv"] = {k: estimeaza(diferente(s, m, impl, a, b), grupuri, ex)
                           for k, (a, b) in {"DA": ("D", "A"), "CD": ("C", "D"), "CB": ("C", "B")}.items()}
        per: dict = {}
        for x in rulari:
            if x["stare"] != "VALIDA" or x["model"] != m:
                continue
            ev, c, rz = x["evaluare"], x["conditie"], x["rezultat"]
            k = f"{x['tip']}|{c}"
            d = per.setdefault(k, Counter())
            d["valide"] += 1
            d["timp_total_s"] += rz["timp_s"]
            d["taiate_la_limita"] += any(a.get("finish_reason") == "length" for a in rz["apeluri"])
            d["apel_in_text"] += bool(rz.get("apel_in_text"))
            d["cu_apel_de_unealta"] += ev["apeluri_unealta"] > 0
            d["litera_corecta"] += ev["corect"]
            if x["tip"] == "G":
                d["apeluri_inutile"] += ev["apel_inutil"]
            else:
                d[ev["categorie"]] += 1
                d["tinta_prezenta"] += bool(ev.get("nota_gasita"))
                d["corect_fara_tinta"] += bool(ev.get("corect_fara_tinta"))
        r["pe_tip_conditie"] = {k: dict(v) for k, v in sorted(per.items())}
        rez["modele"][m] = r
    # H2, exploratoriu: dBD(4B) - dBD(9B), pe intersectia sarcinilor valide la ambele modele.
    a, b = d_bd.get("4B", {}), d_bd.get("9B", {})
    comune = sorted(set(a) & set(b))
    rez["H2_exploratoriu"] = {**estimeaza({t: a[t] - b[t] for t in comune}, grupuri, ex),
                              "sarcini_comune": len(comune)}
    return rez


def fara_nan(x):
    """NaN -> null, pentru cititoarele JSON stricte."""
    if isinstance(x, float) and x != x:
        return None
    if isinstance(x, dict):
        return {k: fara_nan(v) for k, v in x.items()}
    if isinstance(x, list):
        return [fara_nan(v) for v in x]
    return x


# ---------------------------------------------------------------- iesiri

def fmt(x) -> str:
    return "—" if x is None or x != x else f"{x:+.1f}"


def rezumat(rez: dict) -> str:
    inf = rez["infrastructura"]
    L = [f"# Rezultatele rulării principale{' — PARȚIAL' if rez['partial'] else ''}", "",
         f"Prag de relevanță practică: {rez['prag_pp']:g} pp. IC 95%: bootstrap pe notițe, {rez['n_boot']} extrageri.",
         "Măsura principală: „literă corectă și țintă prezentă” la sarcinile implicite.",
         f"Încercări invalide definitiv: {inf['invalide_definitiv']} din {inf['pozitii_incheiate']} poziții încheiate "
         f"({inf['pozitii_in_plan']} în plan)"
         + (" — **rezultat afectat de infrastructură** (peste 5%)." if rez["afectat_de_infrastructura"] else "."),
         f"Pe model și condiție: {inf['pe_model_conditie']}", ""]
    for m, r in rez["modele"].items():
        L += [f"## Modelul {m}", "", "Reușita la sarcinile implicite (reușite/valide):", ""]
        L += [f"- {c}: {v['reusite']}/{v['valide']}" for c, v in r["implicite_rate"].items()]
        for k, titlu in (("BD", "Comparația principală, B − D"),
                         ("BA", "Comparația secundară, B − A (efectul pachetului reamintire + cuprins)")):
            x = r[k]
            L += ["", f"**{titlu}:** {fmt(x['estimare'])} pp, IC 95% [{fmt(x['ic95'][0])}; {fmt(x['ic95'][1])}] "
                      f"({x['n_sarcini']} sarcini pereche din {x['n_notite']} notițe; perechi discordante: "
                      f"+{x['discordante_plus']} / −{x['discordante_minus']}"
                      + ("; **IC degenerat**" if x["ic_degenerat"] else "") + ").",
                  f"Verdict: **{x['verdict']}**" + (" — limita IC dincolo de prag." if x.get("depaseste_pragul") else "."),
                  f"_{x['opus']}_"]
        L += ["", "Descriptiv (fără verdict): " + "; ".join(
            f"{k}: {fmt(v['estimare'])} pp [{fmt(v['ic95'][0])}; {fmt(v['ic95'][1])}]" for k, v in r["descriptiv"].items()),
            "", "Pe tip și condiție (valide, apeluri, țintă prezentă, literă corectă, categorii, tăiate la limită, "
            "apeluri scrise ca text):", ""]
        L += [f"- {k}: {v}" for k, v in r["pe_tip_conditie"].items()]
        L.append("")
    h = rez["H2_exploratoriu"]
    L += ["## H2 (exploratoriu, fără verdict)", "",
          f"dBD(4B) − dBD(9B): {fmt(h['estimare'])} pp, IC 95% [{fmt(h['ic95'][0])}; {fmt(h['ic95'][1])}], "
          f"pe {h['sarcini_comune']} sarcini valide la ambele modele.", ""]
    return "\n".join(L) + "\n"


def raspunsuri(rulari: list[dict], partial: bool) -> str:
    sarcini = C.incarca_sarcini("principal")
    L = [f"# Răspunsurile rulării principale{' — PARȚIAL' if partial else ''}", ""]
    for x in sorted(rulari, key=lambda y: (y["sarcina"], y["model"], y["conditie"], y["incercare"])):
        if x["stare"] != "VALIDA":
            continue
        s, ev, rz = sarcini[x["sarcina"]], x["evaluare"], x["rezultat"]
        caut = "; ".join(f"„{c['interogare']}” → {','.join(c['rezultate']) or '-'}" if c["valid"]
                         else "invalid" for c in rz["cautari"]) or "fără căutări"
        L += [f"## {x['sarcina']} | {x['model']} | {x['conditie']} — {ev['categorie']}",
              f"Corect: {s['corect']}; notița-țintă: {s['notita'] or '-'}; căutări: {caut}; litera: {ev['litera']}",
              "", "```", (rz["raspuns"] or "(fără răspuns final)").strip(), "```", ""]
    return "\n".join(L) + "\n"


def analizeaza(partial: bool) -> int:
    with C.Rezervare("analiza") as r:                 # aceeasi rezervare ca rularea (L17)
        if r is None:
            print(C.MESAJ_REZERVAT)
            return 2
        return _analizeaza(partial)


def _analizeaza(partial: bool) -> int:
    dosar = C.REZULTATE / "principal"
    rulari, octeti, motiv = verificari_inainte(partial)
    if rulari is None:
        print(f"OPRIT: {motiv}")
        return 2
    rj = dosar / "rezultate.json"
    if rj.exists():
        vechi = C.citeste_json(rj)
        if vechi["sha256_rulari"] != C.sha256_bytes(octeti):
            print("OPRIT: analiza a fost deja publicata pe alt jurnal; nu se repeta.")
            return 2
        for nume, text in (("rezumat.md", rezumat(vechi)), ("raspunsuri.md", raspunsuri(rulari, vechi["partial"]))):
            if not (dosar / nume).exists():
                C.scrie_atomic(dosar / nume, text)
                print(f"Refacut {nume} din rezultate.json (fara a repeta calculul).")
        print("Analiza exista deja; calculul nu se repeta.")
        return 0
    rez = fara_nan(calculeaza(rulari, octeti, partial))
    C.scrie_atomic(rj, json.dumps(rez, ensure_ascii=False, indent=1, allow_nan=False) + "\n")
    C.scrie_atomic(dosar / "rezumat.md", rezumat(rez))
    C.scrie_atomic(dosar / "raspunsuri.md", raspunsuri(rulari, partial))
    print(rezumat(rez))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partial", action="store_true")
    return analizeaza(ap.parse_args().partial)


if __name__ == "__main__":
    sys.exit(main())
