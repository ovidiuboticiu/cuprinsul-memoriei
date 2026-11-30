"""Oracolul si categoriile de rezultat (PROTOCOL 3.4). Scorare determinista prin cod (L20).

Litera aleasa: toate declaratiile „RASPUNS: X” din raspunsul final (X = A, B sau C; cu sau fara diacritice,
litere mari sau mici, cu sau fara asteriscuri sau paranteze). „RASPUNS” trebuie sa fie un cuvant intreg
(„NERASPUNS: B” nu conteaza), iar X o litera izolata („RASPUNS: Bucuresti” nu conteaza). O declaratie care
ofera alternative („RASPUNS: A/B”, „RASPUNS: A sau B”, „RASPUNS: A, C”) este ambigua. O singura litera distincta
in toate declaratiile -> litera aleasa (repetarea aceleiasi litere e acceptata); mai multe litere distincte sau
o declaratie cu alternative -> „ambiguu”; nicio declaratie -> „fara_litera”. Ambele sunt raspunsuri gresite.
Cerinta din prompt ca declaratia sa fie pe ultimul rand este o instructiune de generare, nu o conditie de credit.

Pentru sarcinile cu memorie (E, I), in conditiile A, D, B:
  reusita = „litera corecta si tinta prezenta”: litera corecta SI notita-tinta a aparut in rezultatele unei
  cautari valide. Masura nu dovedeste ca agentul a folosit informatia, doar ca a avut-o in fata. In conditia C
  notita e data in context, deci reusita = litera corecta. O litera corecta fara tinta prezenta se numara
  separat („corect_fara_tinta”).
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

TIPAR = re.compile(r"(?<![A-Za-z0-9])RASPUNS\s*[:：]\s*\**\s*\(?\s*([ABC])(?![A-Za-z0-9])", re.IGNORECASE)
ALTERNATIVA = re.compile(r"\s*\)?\s*\**\s*(?:/|\||,|\bsau\b|\bori\b|\bor\b)\s*\(?\s*[ABC]\s*\)?\s*\**\s*(?=$|[.,;:!?)*\n])",
                         re.IGNORECASE)


def litera(raspuns: str | None) -> str:
    if raspuns is None:
        return "fara_raspuns"
    text = M.fara_diacritice(raspuns)
    gasite = set()
    for m in TIPAR.finditer(text):
        if ALTERNATIVA.match(text, m.end()):
            return "ambiguu"
        gasite.add(m.group(1).upper())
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
    ev["corect_fara_tinta"] = conditie != "C" and corect and not gasita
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
