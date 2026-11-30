"""Cai, constante si utilitare comune (PROTOCOL 4, 7). Toate fisierele se scriu explicit in UTF-8 (L16)."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent          # radacina repo-ului = singurul folder activ (L17)
SCRIPTS = ROOT / "scripts"
DATA = ROOT / "data"
REZULTATE = ROOT / "rezultate"
SUMS = SCRIPTS / "SHA256SUMS"

FAZE = ("pilot", "minipilot", "principal")
CONDITII = ("A", "D", "B", "C")                         # C nu se aplica sarcinilor generale (G)
MODELE = {                                              # eticheta -> ID LM Studio (verificat in /v1/models)
    "4B": "qwen3.5-4b",
    "9B": "qwen3.5-9b",
}
CUANTIZARE = "Q4_K_M"
CONTEXT = 8192


def seteaza_radacina(p: Path) -> None:
    """Doar pentru testele automate: muta toate caile intr-o copie temporara a repo-ului."""
    global ROOT, SCRIPTS, DATA, REZULTATE, SUMS
    ROOT = Path(p)
    SCRIPTS = ROOT / "scripts"
    DATA = ROOT / "data"
    REZULTATE = ROOT / "rezultate"
    SUMS = SCRIPTS / "SHA256SUMS"


def acum() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_fisier(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def citeste_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def scrie_json(p: Path, obiect) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obiect, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def scrie_atomic(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, p)


def adauga_linie(p: Path, obiect: dict) -> None:
    """Jurnal append-only: o linie JSON completa, urmata de flush si fsync (L18)."""
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obiect, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def citeste_jsonl(p: Path) -> list[dict]:
    """Citeste un jurnal complet. O linie corupta ridica ValueError (verificarea de integritate o raporteaza)."""
    if not p.exists():
        return []
    out = []
    for i, linie in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
        if not linie.strip():
            continue
        try:
            out.append(json.loads(linie))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{p.name}: linia {i} nu este JSON valid ({exc})") from exc
    return out


def cale_plan(faza: str) -> Path:
    return DATA / f"plan_{faza}.json"


def cale_rulari(faza: str) -> Path:
    return DATA / f"rulari_{faza}.jsonl"


def cale_sesiuni() -> Path:
    return DATA / "sesiuni.jsonl"


def cale_sarcini(faza: str) -> Path:
    return DATA / ("sarcini.json" if faza == "principal" else "sarcini_pilot.json")


def incarca_notite() -> list[dict]:
    return citeste_json(DATA / "notite.json")["notite"]


def incarca_sarcini(faza: str) -> dict[str, dict]:
    return {s["id"]: s for s in citeste_json(cale_sarcini(faza))["sarcini"]}
