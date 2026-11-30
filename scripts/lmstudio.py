"""Apelurile catre LM Studio si verificarile de provenienta (PROTOCOL 4.1; L05-L08, L15).

- ID-ul modelului se trimite explicit; din fiecare raspuns se salveaza `model` si `system_fingerprint`;
  un `model` diferit de cel cerut face rularea INVALIDA (L05).
- Modelul incarcat se verifica prin /api/v0/models: starea `loaded`, cuantizarea, contextul incarcat (L06).
- Rationamentul se detecteaza la fiecare apel: `reasoning_content`/`reasoning`, `<think>` in continut,
  `reasoning_tokens > 0`; oricare face rularea INVALIDA (L07).
- Toti parametrii de esantionare se trimit explicit (L08).
- La orice eroare se pastreaza etapa, mesajul complet si corpul raspunsului HTTP (L15).
"""
from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.request

import comun as C

GAZDA = "http://127.0.0.1:1234"
TIMEOUT_APEL_S = 300
ESANTIONARE = {"temperature": 0.0, "top_p": 1.0, "top_k": 1, "min_p": 0.0, "repeat_penalty": 1.0}
MAX_TOKENS = 400


class EroareInfrastructura(Exception):
    """Rulare INVALIDA: nu este o greseala a modelului. `detalii` pastreaza diagnosticul complet (L15)."""

    def __init__(self, mesaj: str, etapa: str, corp_http: str | None = None):
        super().__init__(mesaj)
        self.detalii = {"etapa": etapa, "mesaj": mesaj, "corp_http": corp_http}


def get_json(cale: str) -> dict | None:
    """Citire informativa (mediul sesiunii). Intoarce None daca serverul nu raspunde."""
    try:
        with urllib.request.urlopen(f"{GAZDA}{cale}", timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - doar informativ
        return None


def apel(messages: list[dict], model_id: str, seed: int, tools: list[dict]) -> dict:
    """Un apel /v1/chat/completions. Intoarce mesajul asistentului si metadatele de provenienta."""
    payload = {"model": model_id, "messages": messages, **ESANTIONARE, "seed": seed, "max_tokens": MAX_TOKENS,
               "stream": False}
    if tools:                                       # apelul de incalzire nu trimite unelte
        payload.update(tools=tools, tool_choice="auto")
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(f"{GAZDA}/v1/chat/completions", data=data,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_APEL_S) as reply:
            corp = reply.read()
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", "replace")
        raise EroareInfrastructura(f"HTTP {exc.code} {exc.reason}", "http", text) from exc
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, http.client.HTTPException) as exc:
        raise EroareInfrastructura(f"retea/timeout: {exc!r}", "retea") from exc
    durata = time.monotonic() - t0
    try:
        raspuns = json.loads(corp.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise EroareInfrastructura(f"raspuns HTTP necitibil: {exc}", "decodare",
                                   corp.decode("utf-8", "replace")) from exc
    return interpreteaza(raspuns, model_id, durata)


def interpreteaza(raspuns: dict, model_id: str, durata: float) -> dict:
    """Separata de `apel` ca sa poata fi testata cu raspunsuri simulate."""
    corp = json.dumps(raspuns, ensure_ascii=False)
    try:
        mesaj = raspuns["choices"][0]["message"]
    except (KeyError, IndexError, TypeError) as exc:
        raise EroareInfrastructura("raspuns fara choices[0].message", "structura", corp) from exc
    model_raspuns = raspuns.get("model")
    if model_raspuns != model_id:                                                          # L05
        raise EroareInfrastructura(f"modelul din raspuns ({model_raspuns!r}) difera de cel cerut ({model_id!r})",
                                   "provenienta", corp)
    continut = mesaj.get("content") or ""
    rationament = mesaj.get("reasoning_content") or mesaj.get("reasoning") or ""
    if (isinstance(rationament, str) and rationament.strip()) or "<think>" in continut:     # L07
        raise EroareInfrastructura("rationament detectat in raspunsul modelului", "rationament", corp)
    usage = raspuns.get("usage") or {}
    detalii = usage.get("completion_tokens_details") or {}
    if (detalii.get("reasoning_tokens") or 0) > 0:                                         # L07
        raise EroareInfrastructura(f"rationament raportat de server ({detalii['reasoning_tokens']} tokeni)",
                                   "rationament", corp)
    return {"continut": continut,
            "tool_calls": mesaj.get("tool_calls") or [],
            "finish_reason": raspuns["choices"][0].get("finish_reason"),
            "model": model_raspuns,
            "system_fingerprint": raspuns.get("system_fingerprint"),
            "tokeni_prompt": usage.get("prompt_tokens"),
            "tokeni_completare": usage.get("completion_tokens"),
            "durata_s": round(durata, 3)}


def verifica_model_incarcat(model_id: str, v0: dict | None) -> list[str]:
    """L06: modelul cerut apare in /api/v0/models cu state=loaded, cuantizarea si contextul din protocol."""
    if not v0 or not isinstance(v0.get("data"), list):
        return ["/api/v0/models nu a raspuns"]
    m = next((x for x in v0["data"] if x.get("id") == model_id), None)
    if m is None:
        return [f"{model_id} nu apare in /api/v0/models"]
    probleme = []
    if m.get("state") != "loaded":
        probleme.append(f"{model_id}: state={m.get('state')!r}, nu 'loaded'")
    if m.get("quantization") != C.CUANTIZARE:
        probleme.append(f"{model_id}: cuantizare {m.get('quantization')!r}, nu {C.CUANTIZARE}")
    if m.get("loaded_context_length") != C.CONTEXT:
        probleme.append(f"{model_id}: context incarcat {m.get('loaded_context_length')!r}, nu {C.CONTEXT}")
    return probleme
