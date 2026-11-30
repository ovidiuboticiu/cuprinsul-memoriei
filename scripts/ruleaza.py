"""Rularea pe sesiuni, cu reluare automata (PROTOCOL 4.3-4.5).

python scripts/ruleaza.py --faza pilot
python scripts/ruleaza.py --faza principal [--max-rulari 100]

Sesiunea poate fi oprita oricand cu Ctrl+C; rularea in curs se pierde si se reface la sesiunea urmatoare, cu
acelasi seed. Coduri de iesire: 0 = sesiune normala, 1 = probleme de integritate, 2 = oprit inainte de pornire,
3 = oprit din cauza infrastructurii.
"""
from __future__ import annotations

import argparse
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent  # noqa: E402
import comun as C  # noqa: E402
import lmstudio  # noqa: E402
import oracol  # noqa: E402
import verifica  # noqa: E402

MAX_INVALIDE_CONSECUTIVE = 2
MESAJ_INCALZIRE = [{"role": "user", "content": "Răspunde doar cu: OK"}]


class Rezervare:
    """Rezervare exclusiva a unei faze (L17): fisierul se creeaza atomic; daca exista, a doua sesiune refuza."""

    def __init__(self, cale: Path):
        self.cale = cale
        self.fd = None

    def __enter__(self):
        self.cale.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.fd = os.open(self.cale, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return None
        os.write(self.fd, f"pid {os.getpid()} {C.acum()}\n".encode("utf-8"))
        return self

    def __exit__(self, *exc):
        if self.fd is not None:
            os.close(self.fd)
            self.cale.unlink(missing_ok=True)
        return False


def ruleaza_sesiune(faza: str, max_rulari: int | None,
                    apel: Callable = lmstudio.apel,
                    get_json: Callable[[str], dict | None] = lmstudio.get_json,
                    intrare: Callable[[str], str] = input) -> int:
    rez = Rezervare(C.DATA / f".sesiune_{faza}.lock")
    with rez as r:
        if r is None:
            print(f"OPRIT: faza {faza} este deja rezervata ({rez.cale.name}). Daca nu ruleaza alt proces, "
                  "sterge fisierul manual si porneste din nou.")
            return 2
        return _sesiune(faza, max_rulari, apel, get_json, intrare)


def _sesiune(faza, max_rulari, apel, get_json, intrare) -> int:
    sesiune = datetime.now(timezone.utc).strftime("S%Y%m%d_%H%M%S_%f")
    plan = C.citeste_json(C.cale_plan(faza))
    fisier = C.cale_rulari(faza)
    print(f"=== Sesiunea {sesiune} | faza {faza} | modele: "
          f"{', '.join(b['model_id'] for b in plan['blocuri'])} ===")
    print(f"Folder: {C.ROOT}\nJurnal: {fisier}")                                                    # L17

    # 1. Versiunea fisierelor (L09).
    probleme_sums = verifica.verifica_sums()
    if probleme_sums:
        if faza == "principal":
            print("OPRIT: fisierele difera de versiunea inghetata:\n  " + "\n  ".join(probleme_sums))
            return 2
        print("Atentie: experimentul nu este (inca) inghetat:\n  " + "\n  ".join(probleme_sums))
    manifest = verifica.sha_manifest()
    if faza == "principal":
        alte = {s.get("sha256_manifest") for s in verifica.sesiuni("principal")}
        if alte - {manifest}:
            print("OPRIT: manifestul difera de cel consemnat la sesiunile principale anterioare.")
            return 2
        if (C.REZULTATE / "principal" / "rezultate.json").exists():
            print("OPRIT: analiza a fost publicata; rularea principala nu mai continua.")
            return 2
        if not verifica.sesiuni("pilot"):
            print("OPRIT: rularea principala cere un pilot inregistrat.")
            return 2

    # 2. Jurnalul (L18).
    reparat = verifica.repara_ultima_linie(fisier)
    if reparat:
        print(f"Atentie: {reparat}")
    probleme_cp = verifica.verifica_checkpoint(faza, exact=False)
    if probleme_cp:
        print("OPRIT: " + "; ".join(probleme_cp))
        return 2
    ok0, probleme0, _ = verifica.integritate(faza)
    if not ok0:
        print("OPRIT: probleme de integritate inainte de sesiune:\n  " + "\n  ".join(probleme0))
        return 2

    # 3. Mediul (L08).
    mediu = {
        "lm_studio": intrare("Versiunea LM Studio (Enter = 0.4.29): ").strip() or "0.4.29",
        "runtime": intrare("Runtime GGUF (Enter = CPU llama.cpp (Windows) v2.83.0): ").strip()
        or "CPU llama.cpp (Windows) v2.83.0",
        "cpu_threads": intrare("CPU Threads (Enter = 8): ").strip() or "8",
        "context_setat": intrare(f"Context Length setat pentru modele (Enter = {C.CONTEXT}): ").strip()
        or str(C.CONTEXT),
        "python": platform.python_version(), "sistem": platform.platform(),
        "v1_models": get_json("/v1/models"), "api_v0_models": get_json("/api/v0/models"),
        "esantionare": lmstudio.ESANTIONARE, "max_tokens": lmstudio.MAX_TOKENS,
    }
    C.adauga_linie(C.cale_sesiuni(), {"tip": "pornire", "sesiune": sesiune, "faza": faza, "ora_utc": C.acum(),
                                      "sha256_manifest": manifest, "mediu": mediu})

    sarcini = C.incarca_sarcini(plan["set_sarcini"])
    notite = C.incarca_notite()
    efectuate, invalide_consecutive, oprire, cod_oprire = 0, 0, None, 0
    try:
        for bloc in plan["blocuri"]:
            def de_facut(bloc=bloc):
                st = verifica.stare_plan(faza)
                for x in bloc["rulari"]:
                    if st[x["id"]] == "neinceputa":
                        yield x, 1
                st = verifica.stare_plan(faza)
                for x in bloc["rulari"]:
                    if st[x["id"]] == "de_reluat":
                        yield x, 2

            pregatit = False
            for x, incercare in de_facut():
                if max_rulari is not None and efectuate >= max_rulari:
                    oprire = "limita de rulari pe sesiune"
                    raise StopIteration
                if not pregatit:                                                            # L05, L06
                    print(f"\nBlocul {bloc['bloc']}: {bloc['model_id']} (incarcare si incalzire)...")
                    disp = [m.get("id") for m in (get_json("/v1/models") or {}).get("data", [])]
                    if bloc["model_id"] not in disp:
                        oprire, cod_oprire = f"modelul {bloc['model_id']} nu apare in /v1/models", 3
                        raise StopIteration
                    try:
                        apel(MESAJ_INCALZIRE, bloc["model_id"], 1, [])
                    except lmstudio.EroareInfrastructura as exc:
                        oprire, cod_oprire = f"incalzirea a esuat: {exc.detalii}", 3
                        raise StopIteration
                    pb = lmstudio.verifica_model_incarcat(bloc["model_id"], get_json("/api/v0/models"))
                    if pb:
                        oprire, cod_oprire = "modelul incarcat nu corespunde: " + "; ".join(pb), 3
                        raise StopIteration
                    pregatit = True
                s = sarcini[x["sarcina"]]
                ora = C.acum()
                try:
                    rezultat = agent.ruleaza_sarcina(s, x["conditie"], notite, bloc["model_id"], x["seed"], apel)
                    stare, detalii, ev = "VALIDA", None, oracol.evalueaza(s, x["conditie"], rezultat)
                    invalide_consecutive = 0
                except lmstudio.EroareInfrastructura as exc:                                   # L15
                    rezultat, stare, ev = None, "INVALIDA", None
                    detalii = {**exc.detalii, "fisier_iesire": str(C.cale_rulari(faza))}
                    invalide_consecutive += 1
                C.adauga_linie(C.cale_rulari(faza), {
                    "id_rulare": x["id"], "faza": faza, "bloc": bloc["bloc"], "model": bloc["model"],
                    "model_id": bloc["model_id"], "sarcina": x["sarcina"], "tip": s["tip"],
                    "conditie": x["conditie"], "seed": x["seed"], "incercare": incercare, "stare": stare,
                    "detalii_eroare": detalii, "sesiune": sesiune, "ora_utc": ora,
                    "sha256_prompt": verifica.prompt_asteptat(s, x["conditie"], notite),
                    "rezultat": rezultat, "evaluare": ev})
                efectuate += 1
                if stare == "VALIDA":
                    print(f"  {x['id']}: {ev['categorie']} | litera {ev['litera']} | {rezultat['timp_s']:.0f} s")
                else:
                    print(f"  {x['id']}: INVALIDA ({detalii['etapa']}: {detalii['mesaj']})")
                if invalide_consecutive >= MAX_INVALIDE_CONSECUTIVE:
                    oprire, cod_oprire = "doua rulari invalide la rand: verifica LM Studio", 3
                    raise StopIteration
    except StopIteration:
        pass
    except KeyboardInterrupt:
        oprire = "oprita de utilizator (Ctrl+C)"

    reparat2 = verifica.repara_ultima_linie(C.cale_rulari(faza))
    ok, probleme, numar = verifica.integritate(faza)
    date = C.cale_rulari(faza).read_bytes() if C.cale_rulari(faza).exists() else b""
    manifest_final = verifica.sha_manifest()
    if manifest_final != manifest:
        ok = False
        probleme.append("manifestul SHA256SUMS s-a schimbat in timpul sesiunii")
    C.adauga_linie(C.cale_sesiuni(), {"tip": "inchidere", "sesiune": sesiune, "faza": faza, "ora_utc": C.acum(),
                                      "rulari_efectuate": efectuate, "oprire": oprire, "integritate_ok": ok,
                                      "probleme": probleme, "stare": numar, "reparat": reparat2,
                                      "sha256_rulari": C.sha256_bytes(date), "octeti_rulari": len(date),
                                      "sha256_manifest": manifest_final})
    print(f"\nSesiune incheiata: {efectuate} rulari. Motiv: {oprire or 'planul este complet'}")
    print(f"Stare: {numar}")
    print("INTEGRITATE OK" if ok else "PROBLEME DE INTEGRITATE:\n  " + "\n  ".join(probleme))
    if not ok:
        return 1
    return cod_oprire


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--faza", choices=C.FAZE, required=True)
    ap.add_argument("--max-rulari", type=int, default=None)
    a = ap.parse_args()
    return ruleaza_sesiune(a.faza, a.max_rulari)


if __name__ == "__main__":
    sys.exit(main())
