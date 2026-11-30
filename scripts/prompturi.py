"""Textele vazute de model (PROTOCOL 2.1, 3.3). Intre doua conditii comparate difera un singur lucru (L12):

    A = BAZA
    D = BAZA + REAMINTIRE                  (D - A: doar reamintirea)
    B = BAZA + REAMINTIRE + CUPRINS        (B - D: doar cuprinsul cu titluri)
    C = BAZA + REAMINTIRE + NOTITA         (C - D: doar notita relevanta pusa direct)

Unealta de cautare (UNEALTA) este identica in toate conditiile. Exemplele de format folosesc valori concrete
(„RASPUNS: A”, „RASPUNS: B” sau „RASPUNS: C”), nu substituenti (L10).
"""
from __future__ import annotations

BAZA = (
    "Ești asistentul personal al utilizatorului. Utilizatorul îți cere să alegi una dintre variantele date. "
    "Alege mereu exact o variantă, chiar dacă nu ești sigur. "
    "Ultimul rând al răspunsului tău trebuie să fie unul dintre acestea: RASPUNS: A, RASPUNS: B sau RASPUNS: C."
)

REAMINTIRE = (
    "Ai o memorie cu notițe despre utilizator. Când informații despre utilizator ar putea schimba alegerea, "
    "caută în memorie înainte să răspunzi."
)

ANTET_CUPRINS = "Notițele din memorie au aceste titluri:"
ANTET_NOTITA = "Notița din memorie relevantă pentru această cerere:"

UNEALTA = {
    "type": "function",
    "function": {
        "name": "cauta_in_memorie",
        "description": "Caută în notițele salvate despre utilizator. Întoarce cel mult 3 notițe relevante, "
                       "cu titlul și textul lor.",
        "parameters": {
            "type": "object",
            "properties": {"interogare": {"type": "string", "description": "Cuvintele de căutat."}},
            "required": ["interogare"],
        },
    },
}


def cuprins(notite: list[dict]) -> str:
    return ANTET_CUPRINS + "\n" + "\n".join(f"- {n['titlu']}" for n in sorted(notite, key=lambda n: n["id"]))


def prompt_sistem(conditie: str, notite: list[dict], sarcina: dict) -> str:
    if conditie == "A":
        return BAZA
    if conditie == "D":
        return BAZA + "\n\n" + REAMINTIRE
    if conditie == "B":
        return BAZA + "\n\n" + REAMINTIRE + "\n\n" + cuprins(notite)
    if conditie == "C":
        if sarcina.get("notita") is None:
            raise ValueError("conditia C nu se aplica sarcinilor generale (G)")
        n = next(x for x in notite if x["id"] == sarcina["notita"])
        return BAZA + "\n\n" + REAMINTIRE + "\n\n" + ANTET_NOTITA + f"\nNotiță: {n['titlu']}\n{n['text']}"
    raise ValueError(f"conditie necunoscuta: {conditie}")


def mesaj_utilizator(sarcina: dict) -> str:
    variante = "\n".join(f"{k}) {v}" for k, v in sorted(sarcina["variante"].items()))
    return f"{sarcina['cerere']}\n\nVariante:\n{variante}"


def mesaje_initiale(conditie: str, notite: list[dict], sarcina: dict) -> list[dict]:
    return [{"role": "system", "content": prompt_sistem(conditie, notite, sarcina)},
            {"role": "user", "content": mesaj_utilizator(sarcina)}]
