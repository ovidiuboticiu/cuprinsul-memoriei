"""Analiza confirmatorie (PROTOCOL 5). Se scrie si se ingheata inainte de rulare si se executa o singura data.

python scripts/analiza.py              (cere planul principal complet)
python scripts/analiza.py --partial    (analiza partiala, marcata „PARTIAL”; dupa ea rularea principala nu continua)

Masura principala: reusita (raspuns corect sustinut de notita gasita) la cele 60 de sarcini implicite.
Comparatia principala, pe fiecare model: dBD = reusita(B) - reusita(D), in puncte procentuale, pereche pe sarcina.
IC 95%: bootstrap pe notite (cele 30 de notite-tinta, fiecare cu cele 2 sarcini implicite ale ei), 10.000 de
extrageri, seed SEED_BOOT, intervale percentilice. Prag de relevanta practica: PRAG pp.
"""
from __future__ import annotations

import argparse
import json
import os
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
    return {"estimare": est, "ic95": ic, "n_sarcini": len(d)}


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
    opus = (f"IC observat [{lo:+.1f}; {hi:+.1f}] pp. „{ajuta}” ar fi cerut limita inferioară > 0 (și superioară "
            f"≥ +{PRAG:g}); „{strica}” ar fi cerut limita superioară < 0 (și inferioară ≤ −{PRAG:g}); "
            f"„practic fără efect” ar fi cerut IC complet în (−{PRAG:g}; +{PRAG:g}); "
            "„neconcludent” = IC care conține 0 și iese din acest interval.")
    return v, opus


# ---------------------------------------------------------------- incarcare si verificari

def verificari_inainte(partial: bool) -> tuple[list[dict] | None, str]:
    pb = verifica.verifica_sums()
    if pb:
        return None, "fisierele difera de versiunea inghetata: " + "; ".join(pb)
    man = verifica.sha_manifest()
    alte = {s.get("sha256_manifest") for s in verifica.sesiuni("principal")}
    if not alte or alte != {man}:
        return None, "sesiunile principale lipsesc sau au rulat cu alt manifest"
    pb = verifica.verifica_checkpoint("principal", exact=True)
    ok, probleme, _ = verifica.integritate("principal")
    if pb or not ok:
        return None, "; ".join(pb + probleme)
    rulari = C.citeste_jsonl(C.cale_rulari("principal"))
    st = verifica.stare_plan("principal", rulari)
    if not partial and any(v in ("neinceputa", "de_reluat") for v in st.values()):
        return None, "planul principal nu este complet (foloseste --partial doar daca s-a decis oprirea)"
    return rulari, ""


def calculeaza(rulari: list[dict], partial: bool) -> dict:
    sarcini = C.incarca_sarcini("principal")
    impl = [s for s in sarcini.values() if s["tip"] == "I"]
    expl = [s for s in sarcini.values() if s["tip"] == "E"]
    grupuri: dict[str, list[str]] = {}
    for s in impl:
        grupuri.setdefault(s["notita"], []).append(s["id"])
    ex = extrageri(grupuri)
    s = succese(rulari)
    st = verifica.stare_plan("principal", rulari)
    rez: dict = {"partial": partial, "prag_pp": PRAG, "n_boot": N_BOOT, "seed_boot": SEED_BOOT,
                 "sha256_rulari": C.sha256_fisier(C.cale_rulari("principal")),
                 "octeti_rulari": C.cale_rulari("principal").stat().st_size,
                 "sha256_manifest": verifica.sha_manifest(), "modele": {}}
    n_def = sum(v == "invalida_definitiv" for v in st.values())
    rez["invalide_definitiv"] = n_def
    rez["afectat_de_infrastructura"] = n_def > 0.05 * len(st)
    d_bd = {}
    for m in C.MODELE:
        r: dict = {}
        rate = {}
        for c in C.CONDITII:
            vals = [s[(m, t["id"], c)] for t in impl if (m, t["id"], c) in s]
            rate[c] = {"reusite": sum(vals), "n": len(vals), "rata": 100.0 * sum(vals) / len(vals) if vals else NAN}
        r["implicite_rate"] = rate
        d_bd[m] = diferente(s, m, impl, "B", "D")
        r["BD"] = estimeaza(d_bd[m], grupuri, ex)
        r["BD"]["verdict"], r["BD"]["opus"] = verdict(r["BD"], "BD")
        r["BA"] = estimeaza(diferente(s, m, impl, "B", "A"), grupuri, ex)
        r["BA"]["verdict"], r["BA"]["opus"] = verdict(r["BA"], "BA")
        r["descriptiv"] = {k: estimeaza(diferente(s, m, impl, a, b), grupuri, ex)
                           for k, (a, b) in {"DA": ("D", "A"), "CD": ("C", "D"), "CB": ("C", "B")}.items()}
        r["explicite_rate"] = {c: sum(s.get((m, t["id"], c), 0) for t in expl) for c in C.CONDITII}
        cat, g, corect_fara_dovada, timp = {}, {}, {}, {}
        for x in rulari:
            if x["stare"] != "VALIDA" or x["model"] != m:
                continue
            ev, c = x["evaluare"], x["conditie"]
            timp.setdefault(c, []).append(x["rezultat"]["timp_s"])
            if x["tip"] == "G":
                gg = g.setdefault(c, {"corecte": 0, "apeluri_inutile": 0, "n": 0})
                gg["corecte"] += ev["corect"]
                gg["apeluri_inutile"] += ev["apel_inutil"]
                gg["n"] += 1
            else:
                cat.setdefault(f"{x['tip']}|{c}", Counter())[ev["categorie"]] += 1
                if c != "C" and ev["corect"] and not ev["nota_gasita"]:
                    corect_fara_dovada[f"{x['tip']}|{c}"] = corect_fara_dovada.get(f"{x['tip']}|{c}", 0) + 1
        r["categorii"] = {k: dict(v) for k, v in sorted(cat.items())}
        r["generale"] = g
        r["corect_fara_dovada"] = corect_fara_dovada
        r["timp_mediu_s"] = {c: statistics.fmean(v) for c, v in sorted(timp.items())}
        rez["modele"][m] = r
    # H2, exploratoriu: dBD(4B) - dBD(9B), pe aceleasi extrageri de notite.
    a, b = d_bd.get("4B", {}), d_bd.get("9B", {})
    comune = sorted(set(a) & set(b))
    dd = {t: a[t] - b[t] for t in comune}
    rez["H2_exploratoriu"] = estimeaza(dd, grupuri, ex)
    return rez


# ---------------------------------------------------------------- iesiri

def fmt(x: float) -> str:
    return "—" if x != x else f"{x:+.1f}"


def rezumat(rez: dict) -> str:
    L = [f"# Rezultatele rulării principale{' — PARȚIAL' if rez['partial'] else ''}", "",
         f"Prag de relevanță practică: {rez['prag_pp']:g} pp. IC 95%: bootstrap pe notițe, {rez['n_boot']} extrageri.",
         f"Încercări invalide definitiv: {rez['invalide_definitiv']}"
         + (" — **rezultat afectat de infrastructură** (peste 5%)." if rez["afectat_de_infrastructura"] else "."), ""]
    for m, r in rez["modele"].items():
        L += [f"## Modelul {m}", "", "Reușita la cele 60 de sarcini implicite:", ""]
        L += [f"- {c}: {v['reusite']}/{v['n']}" for c, v in r["implicite_rate"].items()]
        for k, titlu in (("BD", "Comparația principală, B − D"), ("BA", "Comparația secundară, B − A")):
            x = r[k]
            L += ["", f"**{titlu}:** {fmt(x['estimare'])} pp, IC 95% [{fmt(x['ic95'][0])}; {fmt(x['ic95'][1])}] "
                      f"({x['n_sarcini']} sarcini pereche).", f"Verdict: **{x['verdict']}**.", f"_{x['opus']}_"]
        L += ["", "Descriptiv (fără verdict): " + "; ".join(
            f"{k}: {fmt(v['estimare'])} pp [{fmt(v['ic95'][0])}; {fmt(v['ic95'][1])}]" for k, v in r["descriptiv"].items()),
            "", f"Explicite (din 10): {r['explicite_rate']}", f"Generale: {r['generale']}",
            f"Corecte fără notița găsită (ghicite): {r['corect_fara_dovada']}", f"Categorii: {r['categorii']}",
            f"Timp mediu pe rulare (s): { {k: round(v, 1) for k, v in r['timp_mediu_s'].items()} }", ""]
    h = rez["H2_exploratoriu"]
    L += ["## H2 (exploratoriu, fără verdict)", "",
          f"dBD(4B) − dBD(9B): {fmt(h['estimare'])} pp, IC 95% [{fmt(h['ic95'][0])}; {fmt(h['ic95'][1])}].", ""]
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
    dosar = C.REZULTATE / "principal"
    dosar.mkdir(parents=True, exist_ok=True)
    blocare = dosar / ".analiza.lock"
    try:
        fd = os.open(blocare, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        print("OPRIT: analiza este rezervata de alt proces sau o executie anterioara s-a intrerupt "
              f"({blocare.name}). Verifica si sterge manual fisierul.")
        return 2
    try:
        rulari, motiv = verificari_inainte(partial)
        if rulari is None:
            print(f"OPRIT: {motiv}")
            return 2
        rj = dosar / "rezultate.json"
        if rj.exists():
            vechi = C.citeste_json(rj)
            if vechi["sha256_rulari"] != C.sha256_fisier(C.cale_rulari("principal")):
                print("OPRIT: analiza a fost deja publicata pe alt jurnal; nu se repeta.")
                return 2
            for nume, text in (("rezumat.md", rezumat(vechi)), ("raspunsuri.md", raspunsuri(rulari, vechi["partial"]))):
                if not (dosar / nume).exists():
                    C.scrie_atomic(dosar / nume, text)
                    print(f"Refacut {nume} din rezultate.json (fara a repeta calculul).")
            print("Analiza exista deja; calculul nu se repeta.")
            return 0
        rez = calculeaza(rulari, partial)
        C.scrie_atomic(rj, json.dumps(rez, ensure_ascii=False, indent=1) + "\n")
        C.scrie_atomic(dosar / "rezumat.md", rezumat(rez))
        C.scrie_atomic(dosar / "raspunsuri.md", raspunsuri(rulari, partial))
        print(rezumat(rez))
        return 0
    finally:
        os.close(fd)
        blocare.unlink(missing_ok=True)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--partial", action="store_true")
    return analizeaza(ap.parse_args().partial)


if __name__ == "__main__":
    sys.exit(main())
