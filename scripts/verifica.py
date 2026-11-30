"""Integritatea: manifestul SHA256SUMS (L09), jurnalele (L18), punctele de control si concordanta cu planul.

Fisierele inghetate (FISIERE_INGHETATE): protocolul, toate scripturile .py, notitele, sarcinile, planurile si
lista seed-urilor anterioare. Manifestul se scrie cu `python scripts/ingheata.py`.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import agent
import comun as C
import oracol

CAMPURI = {"id_rulare": str, "faza": str, "bloc": int, "model": str, "model_id": str, "sarcina": str,
           "conditie": str, "seed": int, "incercare": int, "stare": str, "sesiune": str, "ora_utc": str,
           "sha256_prompt": str}


def fisiere_inghetate() -> list[Path]:
    fis = [C.ROOT / "PROTOCOL.md"]
    fis += sorted(p for p in C.SCRIPTS.glob("*.py"))
    fis += [C.DATA / n for n in ("notite.json", "sarcini.json", "sarcini_pilot.json", "seeduri_anterioare.json",
                                 "plan_pilot.json", "plan_minipilot.json", "plan_principal.json")]
    return fis


def text_manifest() -> str:
    linii = []
    for p in fisiere_inghetate():
        rel = p.relative_to(C.ROOT).as_posix()
        linii.append(f"{C.sha256_fisier(p) if p.exists() else 'LIPSA'}  {rel}")
    return "\n".join(linii) + "\n"


def verifica_sums() -> list[str]:
    """Diferentele fata de SHA256SUMS: fisiere schimbate, lipsa, in plus sau nelistate."""
    if not C.SUMS.exists():
        return ["SHA256SUMS lipseste (experimentul nu este inghetat)"]
    asteptat = {}
    for linie in C.SUMS.read_text(encoding="utf-8").splitlines():
        if linie.strip():
            h, rel = linie.split("  ", 1)
            asteptat[rel] = h
    probleme = []
    actual = {p.relative_to(C.ROOT).as_posix(): p for p in fisiere_inghetate()}
    for rel, p in actual.items():
        if rel not in asteptat:
            probleme.append(f"{rel}: nu este in SHA256SUMS")
        elif not p.exists():
            probleme.append(f"{rel}: lipseste")
        elif C.sha256_fisier(p) != asteptat[rel]:
            probleme.append(f"{rel}: difera de versiunea inghetata")
    for rel in asteptat:
        if rel not in actual:
            probleme.append(f"{rel}: listat in SHA256SUMS, dar nu mai face parte din pachet")
    return probleme


def sha_manifest() -> str | None:
    return C.sha256_fisier(C.SUMS) if C.SUMS.exists() else None


def repara_ultima_linie(p: Path) -> str | None:
    """O ultima linie incompleta (oprire brusca) se muta intr-un fisier .fragment (L18)."""
    if not p.exists():
        return None
    b = p.read_bytes()
    if not b or b.endswith(b"\n"):
        return None
    taie = b.rfind(b"\n") + 1
    frag = p.with_name(p.name + ".fragment")
    with frag.open("ab") as f:
        f.write(b[taie:] + b"\n")
    p.write_bytes(b[:taie])
    return f"ultima linie incompleta din {p.name} a fost mutata in {frag.name}"


def sesiuni(faza: str | None = None) -> list[dict]:
    toate = C.citeste_jsonl(C.cale_sesiuni())
    return [s for s in toate if faza is None or s.get("faza") == faza]


def verifica_checkpoint(faza: str, exact: bool) -> list[str]:
    """Jurnalul incepe (exact=False) sau coincide (exact=True) cu continutul consemnat la ultima inchidere."""
    inchideri = [s for s in sesiuni(faza) if s.get("tip") == "inchidere"]
    p = C.cale_rulari(faza)
    b = p.read_bytes() if p.exists() else b""
    if not inchideri:
        return [] if (not exact or not b) else ["jurnal fara nicio sesiune inchisa"]
    ult = inchideri[-1]
    n = ult["octeti_rulari"]
    if len(b) < n or hashlib.sha256(b[:n]).hexdigest() != ult["sha256_rulari"]:
        return [f"jurnalul {p.name} nu mai contine exact datele consemnate la sesiunea {ult['sesiune']}"]
    if exact and len(b) != n:
        return [f"jurnalul {p.name} are date dupa ultima sesiune inchisa ({len(b) - n} octeti)"]
    return []


def stare_plan(faza: str, rulari: list[dict] | None = None) -> dict[str, str]:
    """neinceputa / valida / de_reluat / invalida_definitiv, pentru fiecare rulare din plan."""
    plan = C.citeste_json(C.cale_plan(faza))
    rulari = C.citeste_jsonl(C.cale_rulari(faza)) if rulari is None else rulari
    st = {r["id"]: "neinceputa" for b in plan["blocuri"] for r in b["rulari"]}
    for x in rulari:
        i = x.get("id_rulare")
        if i not in st:
            continue
        if x.get("stare") == "VALIDA":
            st[i] = "valida"
        elif x.get("incercare") == 1:
            st[i] = "de_reluat"
        else:
            st[i] = "invalida_definitiv"
    return st


def sha_prompt(rez_sau_msgs: dict) -> str:
    return C.sha256_bytes((rez_sau_msgs["prompt_sistem"] + "\n␞\n" + rez_sau_msgs["mesaj_utilizator"]).encode("utf-8"))


def prompt_asteptat(sarcina: dict, conditie: str, notite: list[dict]) -> str:
    import prompturi as P
    m = P.mesaje_initiale(conditie, notite, sarcina)
    return sha_prompt({"prompt_sistem": m[0]["content"], "mesaj_utilizator": m[1]["content"]})


def integritate(faza: str) -> tuple[bool, list[str], dict]:
    probleme: list[str] = []
    try:
        rulari = C.citeste_jsonl(C.cale_rulari(faza))
        ses = sesiuni(faza)
    except ValueError as exc:
        return False, [str(exc)], {}
    plan = C.citeste_json(C.cale_plan(faza))
    in_plan = {r["id"]: (b, r) for b in plan["blocuri"] for r in b["rulari"]}
    sarcini = C.incarca_sarcini(plan["set_sarcini"])
    notite = C.incarca_notite()
    porniri = {s["sesiune"]: s for s in ses if s.get("tip") == "pornire"}
    incercari: dict[str, list[dict]] = {}
    for k, x in enumerate(rulari, 1):
        lipsa = [c for c, t in CAMPURI.items() if not isinstance(x.get(c), t) or isinstance(x.get(c), bool)]
        if lipsa:
            probleme.append(f"linia {k}: campuri lipsa sau de tip gresit: {lipsa}")
            continue
        if x["faza"] != faza:
            probleme.append(f"linia {k}: faza {x['faza']} in jurnalul fazei {faza}")
        if x["id_rulare"] not in in_plan:
            probleme.append(f"linia {k}: {x['id_rulare']} nu este in plan")
            continue
        b, r = in_plan[x["id_rulare"]]
        for camp, val in (("bloc", b["bloc"]), ("model", b["model"]), ("model_id", b["model_id"]),
                          ("sarcina", r["sarcina"]), ("conditie", r["conditie"]), ("seed", r["seed"])):
            if x[camp] != val:
                probleme.append(f"linia {k}: {camp}={x[camp]!r}, in plan {val!r}")
        if x["sesiune"] not in porniri:
            probleme.append(f"linia {k}: sesiunea {x['sesiune']} nu are linie de pornire")
        s = sarcini[r["sarcina"]]
        if x["sha256_prompt"] != prompt_asteptat(s, r["conditie"], notite):
            probleme.append(f"linia {k}: promptul trimis difera de cel definit pentru {r['sarcina']}/{r['conditie']}")
        if x["stare"] == "VALIDA":
            rez = x.get("rezultat")
            if not isinstance(rez, dict):
                probleme.append(f"linia {k}: rulare valida fara rezultat")
            else:
                if sha_prompt(rez) != x["sha256_prompt"]:
                    probleme.append(f"linia {k}: digestul promptului nu corespunde rezultatului")
                if len(rez.get("apeluri", [])) > agent.MAX_APELURI:
                    probleme.append(f"linia {k}: prea multe apeluri ale modelului")
                if any(a.get("model") != x["model_id"] for a in rez.get("apeluri", [])):
                    probleme.append(f"linia {k}: apel cu alt model decat cel din plan")
                if oracol.evalueaza(s, r["conditie"], rez) != x.get("evaluare"):
                    probleme.append(f"linia {k}: evaluarea salvata difera de oracol")
        elif x["stare"] != "INVALIDA":
            probleme.append(f"linia {k}: stare necunoscuta {x['stare']!r}")
        incercari.setdefault(x["id_rulare"], []).append(x)
    for i, xs in incercari.items():
        seq = [(y["incercare"], y["stare"]) for y in xs]
        if seq not in ([(1, "VALIDA")], [(1, "INVALIDA")], [(1, "INVALIDA"), (2, "VALIDA")],
                       [(1, "INVALIDA"), (2, "INVALIDA")]):
            probleme.append(f"{i}: secventa de incercari nepermisa: {seq}")
    st = stare_plan(faza, rulari)
    numar = {k: sum(1 for v in st.values() if v == k)
             for k in ("valida", "de_reluat", "invalida_definitiv", "neinceputa")}
    return not probleme, probleme, numar


def json_compact(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True)
