"""Memoria agentului si unealta de cautare (PROTOCOL 2.3).

Cautare BM25 determinista peste cele 40 de notite (titlu + text), fara modele de embedding:
- normalizare: litere mici, fara diacritice (inclusiv s/t cu virgula sau cu sedila), doar [a-z0-9];
- cuvintele de legatura din lista STOP se elimina;
- radacina bruta: la cuvintele de peste 4 litere se taie cea mai lunga terminatie din SUFIXE (daca raman cel
  putin 3 litere), apoi se pastreaza primele 5 litere („orasul” -> „oras”, „masinii” -> „masin”);
- BM25 cu k1 = 1,5 si b = 0,75; se intorc cel mult K = 3 notite cu scor > 0;
- ordinea: scorul brut descrescator; la scor exact egal decide ID-ul notitei (N01 inaintea N02). Calculul
  este acelasi la fiecare rulare (aceleasi operatii, in aceeasi ordine), deci rezultatul e mereu acelasi.
"""
from __future__ import annotations

import math
import re
import unicodedata

K = 3
K1 = 1.5
B = 0.75
LUNGIME_RADACINA = 5
SUFIXE = sorted(["urilor", "ilor", "elor", "ului", "ule", "ul", "ii", "ei", "uri", "le", "a", "e", "i", "u"],
                key=len, reverse=True)

STOP = set("""
a ai al ale am are as asa ca care ce cel cea cei cele cu da de din doar dupa e este eu fara fi i ii il in la le
lui mai mea meu mele mei mi ne nu o pe pentru prin sa se si sau sunt te tu un una unde unei unui va vreau
ul cum cat cand cine ma imi iti ii isi lor noi voi el ea ei ele acest aceasta acel acea despre utilizator utilizatorul
""".split())


def fara_diacritice(s: str) -> str:
    s = s.replace("ş", "ș").replace("ţ", "ț").replace("Ş", "Ș").replace("Ţ", "Ț")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def radacina(w: str) -> str:
    if len(w) > 4:
        for suf in SUFIXE:
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                w = w[: -len(suf)]
                break
    return w[:LUNGIME_RADACINA]


def tokeni(text: str) -> list[str]:
    cuvinte = re.findall(r"[a-z0-9]+", fara_diacritice(text).lower())
    return [radacina(w) for w in cuvinte if w not in STOP]


class Memorie:
    def __init__(self, notite: list[dict]):
        self.notite = sorted(notite, key=lambda n: n["id"])
        self.doc = [tokeni(n["titlu"] + " " + n["text"]) for n in self.notite]
        self.avgdl = sum(len(d) for d in self.doc) / len(self.doc)
        df: dict[str, int] = {}
        for d in self.doc:
            for t in set(d):
                df[t] = df.get(t, 0) + 1
        n = len(self.doc)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scoruri(self, interogare: str) -> list[tuple[float, str]]:
        q = tokeni(interogare)
        out = []
        for nota, d in zip(self.notite, self.doc):
            s = 0.0
            for t in q:
                tf = d.count(t)
                if tf:
                    s += self.idf[t] * tf * (K1 + 1) / (tf + K1 * (1 - B + B * len(d) / self.avgdl))
            out.append((s, nota["id"]))
        return out

    def cauta(self, interogare: str) -> list[dict]:
        sc = [(s, i) for s, i in self.scoruri(interogare) if s > 0]
        sc.sort(key=lambda x: (-x[0], x[1]))        # scorul brut (float, calcul determinist), apoi ID-ul
        pe_id = {n["id"]: n for n in self.notite}
        return [pe_id[i] for _, i in sc[:K]]

    @staticmethod
    def formateaza(rezultate: list[dict]) -> str:
        """Textul intors modelului ca rezultat al uneltei (fara id-uri: modelul vede doar titlu si text)."""
        if not rezultate:
            return "Niciun rezultat în memorie pentru această căutare."
        return "\n\n".join(f"Notiță: {n['titlu']}\n{n['text']}" for n in rezultate)
