"""Agentul cu memorie (PROTOCOL 3.3). O sarcina = o conversatie noua.

Bucla: cel mult MAX_APELURI apeluri ale modelului. Daca raspunsul contine apeluri de unealta, fiecare apel se
executa (sau se respinge ca invalid) si conversatia continua; un raspuns fara apeluri de unealta este raspunsul
final. Daca si al MAX_APELURI-lea raspuns cere unealta, rularea se incheie fara raspuns („limita”).
Apelul k (k = 0, 1, ...) al modelului foloseste seed-ul rularii + k.
"""
from __future__ import annotations

import json
import time
from typing import Callable

import lmstudio
import memorie as M
import prompturi as P

MAX_APELURI = 4
NUME_UNEALTA = P.UNEALTA["function"]["name"]
SEMNE_APEL_TEXT = ("<tool_call", NUME_UNEALTA, '"name"', "function_call")


def apel_in_text(continut: str | None) -> bool:
    """Tentativa vizibila de apel scrisa ca text in raspunsul final (fara `tool_calls` structurate).
    Doar pentru lectura pilotului si raportare descriptiva; scorarea ramane cea nativa."""
    return bool(continut) and any(semn in continut for semn in SEMNE_APEL_TEXT)


def _executa(tc: dict, mem: M.Memorie) -> tuple[dict, str]:
    """Intoarce (inregistrarea cautarii, textul intors modelului)."""
    fn = (tc or {}).get("function") or {}
    nume, arg_text = fn.get("name"), fn.get("arguments")
    inreg = {"nume": nume, "argumente": arg_text, "valid": False, "interogare": None, "rezultate": []}
    if nume != NUME_UNEALTA:
        return inreg, f"Eroare: unealta „{nume}” nu există. Singura unealtă este {NUME_UNEALTA}."
    try:
        arg = json.loads(arg_text) if isinstance(arg_text, str) else arg_text
    except json.JSONDecodeError:
        return inreg, "Eroare: argumentele nu sunt JSON valid."
    if not isinstance(arg, dict) or not isinstance(arg.get("interogare"), str) or not arg["interogare"].strip():
        return inreg, "Eroare: lipsește argumentul „interogare” (text)."
    rez = mem.cauta(arg["interogare"])
    inreg.update(valid=True, interogare=arg["interogare"], rezultate=[n["id"] for n in rez])
    return inreg, M.Memorie.formateaza(rez)


def ruleaza_sarcina(sarcina: dict, conditie: str, notite: list[dict], model_id: str, seed: int,
                    apel: Callable[[list[dict], str, int, list[dict]], dict]) -> dict:
    """Ruleaza o sarcina. `apel` ridica lmstudio.EroareInfrastructura pentru rularile invalide."""
    mem = M.Memorie(notite)
    msgs = P.mesaje_initiale(conditie, notite, sarcina)
    apeluri, cautari = [], []
    raspuns = None
    t0 = time.monotonic()
    for k in range(MAX_APELURI):
        try:
            r = apel(msgs, model_id, seed + k, [P.UNEALTA])
        except lmstudio.EroareInfrastructura as exc:          # L15: pastram si apelurile deja reusite
            exc.detalii["apeluri_anterioare"] = apeluri
            exc.detalii["cautari_anterioare"] = cautari
            raise
        apeluri.append({k2: r[k2] for k2 in ("model", "system_fingerprint", "finish_reason", "tokeni_prompt",
                                             "tokeni_completare", "durata_s", "continut", "tool_calls")})
        if not r["tool_calls"]:
            raspuns = r["continut"]
            break
        msgs.append({"role": "assistant", "content": r["continut"] or "", "tool_calls": r["tool_calls"]})
        for i, tc in enumerate(r["tool_calls"]):
            inreg, text = _executa(tc, mem)
            inreg["apel_model"] = k
            cautari.append(inreg)
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": text})   # ID validat in lmstudio
    return {"raspuns": raspuns, "apeluri": apeluri, "cautari": cautari, "apel_in_text": apel_in_text(raspuns),
            "timp_s": round(time.monotonic() - t0, 3),
            "prompt_sistem": msgs[0]["content"], "mesaj_utilizator": msgs[1]["content"]}
