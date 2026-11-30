"""Apelurile catre LM Studio si verificarile de provenienta (PROTOCOL 4.1; L05-L08, L15).

- ID-ul modelului se trimite explicit; din fiecare raspuns se salveaza `model` si `system_fingerprint`;
  un `model` diferit de cel cerut face rularea INVALIDA (L05).
- Modelul incarcat se verifica prin /api/v0/models: starea `loaded`, cuantizarea, contextul incarcat si
  faptul ca niciun alt model nu este incarcat in acelasi timp (L06).
- Rationamentul se detecteaza la fiecare apel, fiecare semn separat: `reasoning_content` nevid, `reasoning`
  nevid, `<think>` in continut, `reasoning_tokens > 0`; oricare face rularea INVALIDA (L07).
- Esantionarea recomandata de Qwen pentru modul fara rationament se trimite explicit la fiecare apel (L08).
- Forma raspunsului se valideaza inainte de folosire; orice abatere este o eroare de infrastructura cu
  diagnostic complet: ruta, etapa, mesaj, corpul raspunsului (L15).
"""
from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.request

import comun as C

GAZDA = "http://127.0.0.1:1234"
RUTA_CHAT = "/v1/chat/completions"
TIMEOUT_APEL_S = 300
ESANTIONARE = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0, "repeat_penalty": 1.0}
MAX_TOKENS = 400


class EroareInfrastructura(Exception):
    """Rulare INVALIDA: nu este o greseala a modelului. `detalii` pastreaza diagnosticul complet (L15)."""

    def __init__(self, mesaj: str, etapa: str, corp_http: str | None = None, ruta: str = RUTA_CHAT):
        super().__init__(mesaj)
        self.detalii = {"ruta": ruta, "etapa": etapa, "mesaj": mesaj, "corp_http": corp_http}


def get_json(cale: str) -> tuple[dict | None, str | None]:
    """GET informativ. Intoarce (date, None) sau (None, descrierea erorii: HTTP, retea sau decodare)."""
    try:
        with urllib.request.urlopen(f"{GAZDA}{cale}", timeout=30) as r:
            corp = r.read()
    except urllib.error.HTTPError as exc:
        return None, f"{cale}: HTTP {exc.code} {exc.reason}: {exc.read().decode('utf-8', 'replace')[:2000]}"
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, http.client.HTTPException) as exc:
        return None, f"{cale}: server inaccesibil ({exc!r})"
    try:
        d = json.loads(corp.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return None, f"{cale}: raspuns necitibil ({exc}): {corp[:2000].decode('utf-8', 'replace')}"
    if not isinstance(d, dict):
        return None, f"{cale}: raspunsul nu este un obiect JSON"
    return d, None


def apel(messages: list[dict], model_id: str, seed: int, tools: list[dict]) -> dict:
    """Un apel /v1/chat/completions. Intoarce mesajul asistentului si metadatele de provenienta."""
    payload = {"model": model_id, "messages": messages, **ESANTIONARE, "seed": seed, "max_tokens": MAX_TOKENS,
               "stream": False}
    if tools:                                       # apelul de incalzire nu trimite unelte
        payload.update(tools=tools, tool_choice="auto")
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(f"{GAZDA}{RUTA_CHAT}", data=data,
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


def _nevid(x) -> bool:
    return isinstance(x, str) and bool(x.strip())


def interpreteaza(raspuns, model_id: str, durata: float) -> dict:
    """Valideaza forma raspunsului si provenienta. Separata de `apel` ca sa poata fi testata."""
    corp = json.dumps(raspuns, ensure_ascii=False)

    def rau(mesaj: str, etapa: str = "structura"):
        return EroareInfrastructura(mesaj, etapa, corp)

    if not isinstance(raspuns, dict):
        raise rau("raspunsul nu este un obiect JSON")
    choices = raspuns.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise rau("raspuns fara choices[0]")
    mesaj = choices[0].get("message")
    if not isinstance(mesaj, dict):
        raise rau("choices[0].message lipseste sau nu este un obiect")
    continut = mesaj.get("content")
    if continut is not None and not isinstance(continut, str):
        raise rau("message.content nu este text")
    continut = continut or ""
    tool_calls = mesaj.get("tool_calls")
    if tool_calls is not None and (not isinstance(tool_calls, list)
                                   or not all(isinstance(t, dict) for t in tool_calls)):
        raise rau("message.tool_calls nu este o lista de obiecte")
    tool_calls = tool_calls or []
    for t in tool_calls:                            # fara ID nu se poate lega rezultatul uneltei de apel
        if not _nevid(t.get("id")):
            raise rau("apel de unealta fara id utilizabil")
    usage = raspuns.get("usage")
    if usage is not None and not isinstance(usage, dict):
        raise rau("usage nu este un obiect")
    usage = usage or {}
    detalii = usage.get("completion_tokens_details")
    if detalii is not None and not isinstance(detalii, dict):
        raise rau("usage.completion_tokens_details nu este un obiect")
    detalii = detalii or {}
    model_raspuns = raspuns.get("model")
    if model_raspuns != model_id:                                                          # L05
        raise rau(f"modelul din raspuns ({model_raspuns!r}) difera de cel cerut ({model_id!r})", "provenienta")
    for camp in ("reasoning_content", "reasoning"):                                        # L07, separat
        if _nevid(mesaj.get(camp)):
            raise rau(f"rationament detectat in message.{camp}", "rationament")
    if "<think>" in continut:
        raise rau("rationament detectat in continut (<think>)", "rationament")
    rt = detalii.get("reasoning_tokens")
    if isinstance(rt, (int, float)) and not isinstance(rt, bool) and rt > 0:
        raise rau(f"rationament raportat de server ({rt} tokeni)", "rationament")
    return {"continut": continut,
            "tool_calls": tool_calls,
            "finish_reason": choices[0].get("finish_reason"),
            "model": model_raspuns,
            "system_fingerprint": raspuns.get("system_fingerprint"),
            "tokeni_prompt": usage.get("prompt_tokens"),
            "tokeni_completare": usage.get("completion_tokens"),
            "durata_s": round(durata, 3)}


def verifica_model_incarcat(model_id: str, v0: dict | None, eroare: str | None = None) -> list[str]:
    """L06: modelul cerut apare in /api/v0/models cu state=loaded, cuantizarea si contextul din protocol,
    iar niciun alt model nu este incarcat in acelasi timp."""
    if eroare:
        return [eroare]
    if not v0 or not isinstance(v0.get("data"), list):
        return ["/api/v0/models nu a intors lista de modele"]
    m = next((x for x in v0["data"] if isinstance(x, dict) and x.get("id") == model_id), None)
    if m is None:
        return [f"{model_id} nu apare in /api/v0/models"]
    probleme = []
    if m.get("state") != "loaded":
        probleme.append(f"{model_id}: state={m.get('state')!r}, nu 'loaded'")
    if m.get("quantization") != C.CUANTIZARE:
        probleme.append(f"{model_id}: cuantizare {m.get('quantization')!r}, nu {C.CUANTIZARE}")
    if m.get("loaded_context_length") != C.CONTEXT:
        probleme.append(f"{model_id}: context incarcat {m.get('loaded_context_length')!r}, nu {C.CONTEXT}")
    alte = [x.get("id") for x in v0["data"] if isinstance(x, dict) and x.get("state") == "loaded"
            and x.get("id") != model_id]
    if alte:
        probleme.append(f"alte modele incarcate in acelasi timp: {alte} "
                        "(activeaza „Only Keep Last JIT Loaded Model”)")
    return probleme
