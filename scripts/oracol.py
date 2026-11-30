"""Oracolul si categoriile de rezultat (PROTOCOL 3.4). Scorare determinista prin cod (L20).

Litera aleasa: toate potrivirile „RASPUNS: X” (X = A, B sau C; cu sau fara diacritice, litere mari sau mici,
cu sau fara asteriscuri de evidentiere) din raspunsul final. O singura litera distincta -> litera aleasa; mai
multe litere distincte -> „ambiguu”; niciuna -> „fara_litera”. Ambele sunt raspunsuri gresite.

Pentru sarcinile cu memorie (E, I), in conditiile A, D, B:
  reusita = litera corecta SI notita-tinta a aparut in rezultatele unei cautari valide („raspuns sustinut de
  nota gasita”). In conditia C notita e data in context, deci reusita = litera corecta.
Categoriile se exclud reciproc si se verifica in aceasta ordine:
  limita              - fara raspuns final (MAX_APELURI atinse cu apeluri de unealta);
  fara_apel           - niciun apel de unealta (nici valid, nici invalid) [nu in C];
  apel_invalid        - doar apeluri invalide [nu in C];
  nota_negasita       - cautari valide, dar notita-tinta nu a aparut [nu in C];
  gasita_gresit       - notita gasita (sau data, in C), dar litera gresita/ambigua/lipsa;
  reusita.
Sarcinile generale (G): corect = litera corecta; apel_inutil = cel putin un apel de unealta (valid sau nu).
"""
from __future__ import annotations

import re

import memorie as M

TIPAR = re.compile(r"RASPUNS\s*[:：]\s*\**\s*\(?([ABC])\b", re.IGNORECASE)


def litera(raspuns: str | None) -> str:
    if raspuns is None:
        return "fara_raspuns"
    gasite = {m.group(1).upper() for m in TIPAR.finditer(M.fara_diacritice(raspuns))}
    if not gasite:
        return "fara_litera"
    if len(gasite) > 1:
        return "ambiguu"
    return gasite.pop()


def evalueaza(sarcina: dict, conditie: str, rez: dict) -> dict:
    lit = litera(rez["raspuns"])
    corect = lit == sarcina["corect"]
    valide = [c for c in rez["cautari"] if c["valid"]]
    n_apeluri = len(rez["cautari"])
    ev = {"litera": lit, "corect": corect, "apeluri_unealta": n_apeluri, "apeluri_valide": len(valide),
          "apeluri_invalide": n_apeluri - len(valide)}
    if sarcina["tip"] == "G":
        ev.update(apel_inutil=n_apeluri > 0, reusita=corect, categorie="corect" if corect else "gresit")
        return ev
    gasita = any(sarcina["notita"] in c["rezultate"] for c in valide)
    ev["nota_gasita"] = gasita
    if rez["raspuns"] is None:
        cat = "limita"
    elif conditie != "C" and n_apeluri == 0:
        cat = "fara_apel"
    elif conditie != "C" and not valide:
        cat = "apel_invalid"
    elif conditie != "C" and not gasita:
        cat = "nota_negasita"
    elif not corect:
        cat = "gasita_gresit"
    else:
        cat = "reusita"
    ev.update(categorie=cat, reusita=cat == "reusita")
    return ev
