"""Teste: memoria, sarcinile, unealta si textele vazute de model (L10, L12, L13)."""
from __future__ import annotations

import re
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun as C  # noqa: E402
import construieste_date as CD  # noqa: E402
import memorie as M  # noqa: E402
import plan  # noqa: E402
import prompturi as P  # noqa: E402


class TestDate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notite = C.incarca_notite()
        cls.final = C.incarca_sarcini("principal")
        cls.pilot = C.incarca_sarcini("pilot")
        cls.mem = M.Memorie(cls.notite)

    def test_fisierele_corespund_sursei(self):
        d = CD.construieste()
        self.assertEqual(d["notite"], self.notite)
        self.assertEqual(d["final"], list(self.final.values()))
        self.assertEqual(d["pilot"], list(self.pilot.values()))

    def test_volum(self):
        self.assertEqual(len(self.notite), 40)
        self.assertEqual(Counter(s["tip"] for s in self.final.values()), {"I": 60, "E": 10, "G": 10})
        self.assertEqual(Counter(s["tip"] for s in self.pilot.values()), {"I": 10, "E": 10, "G": 10})

    def test_cel_mult_doua_implicite_pe_notita_si_30_de_notite(self):
        c = Counter(s["notita"] for s in self.final.values() if s["tip"] == "I")
        self.assertEqual(len(c), 30)
        self.assertTrue(all(v == 2 for v in c.values()))

    def test_seturi_disjuncte_L13(self):
        cereri_final = {s["cerere"] for s in self.final.values()}
        self.assertFalse(cereri_final & {s["cerere"] for s in self.pilot.values()})
        self.assertFalse(set(self.final) & set(self.pilot))

    def test_variante_si_echilibru(self):
        for set_ in (self.final, self.pilot):
            for s in set_.values():
                self.assertEqual(sorted(s["variante"]), ["A", "B", "C"])
                self.assertEqual(len(set(s["variante"].values())), 3)
                self.assertIn(s["corect"], "ABC")
                self.assertEqual(s["notita"] is None, s["tip"] == "G")
            for tip in "EIG":
                c = Counter(s["corect"] for s in set_.values() if s["tip"] == tip)
                self.assertLessEqual(max(c.values()) - min(c.values()), 1, (tip, c))

    def test_cautarile_plauzibile_gasesc_notita(self):
        for n in self.notite:
            for q in n["interogari_test"]:
                self.assertIn(n["id"], [x["id"] for x in self.mem.cauta(q)], (n["id"], q))

    def test_cererile_implicite_nu_repeta_cuvinte_din_titluri(self):
        titluri = {n["id"]: set(M.tokeni(n["titlu"])) for n in self.notite}
        for set_ in (self.final, self.pilot):
            for s in set_.values():
                if s["tip"] != "I":
                    continue
                cuv = set(M.tokeni(s["cerere"] + " " + " ".join(s["variante"].values())))
                for nid, t in titluri.items():
                    self.assertFalse(cuv & t, (s["id"], nid, cuv & t))

    def test_cautare_determinista_si_formatata_fara_id(self):
        r1 = [x["id"] for x in self.mem.cauta("mașina electrică")]
        r2 = [x["id"] for x in self.mem.cauta("masina electrica")]
        self.assertEqual(r1, r2)
        self.assertLessEqual(len(r1), M.K)
        self.assertNotIn("N0", M.Memorie.formateaza(self.mem.cauta("masina")))
        self.assertEqual(self.mem.cauta("xyzqw"), [])
        self.assertIn("Niciun rezultat", M.Memorie.formateaza([]))

    def test_sedila_si_virgula(self):
        self.assertEqual(M.tokeni("şah ţară"), M.tokeni("șah țară"))

    def test_conditiile_difera_printr_un_singur_lucru_L12(self):
        s = self.final["I01"]
        a, d, b, c = (P.prompt_sistem(x, self.notite, s) for x in "ADBC")
        self.assertEqual(d, a + "\n\n" + P.REAMINTIRE)
        self.assertEqual(b, d + "\n\n" + P.cuprins(self.notite))
        self.assertTrue(c.startswith(d + "\n\n" + P.ANTET_NOTITA))
        self.assertIn(self.notite[0]["text"], c)
        with self.assertRaises(ValueError):
            P.prompt_sistem("C", self.notite, self.final["G01"])

    def test_cuprinsul_contine_doar_titlurile(self):
        cup = P.cuprins(self.notite)
        self.assertEqual(cup.count("\n- "), 40)
        for n in self.notite:
            self.assertIn(f"- {n['titlu']}", cup)
            self.assertNotIn(n["text"], cup)

    def test_exemplele_de_format_sunt_concrete_L10(self):
        exemple = re.findall(r"RASPUNS: (\S+?)[,.\s]", P.BAZA + " ")
        self.assertEqual(sorted(exemple), ["A", "B", "C"])
        for text in (P.BAZA, P.REAMINTIRE, P.ANTET_CUPRINS, P.ANTET_NOTITA, P.UNEALTA["function"]["description"]):
            self.assertNotRegex(text, r"<[^>]+>|\[[^\]]*\]|\bLn\b|\.\.\.|…")

    def test_mesajul_utilizatorului(self):
        m = P.mesaj_utilizator(self.final["I01"])
        self.assertTrue(m.startswith(self.final["I01"]["cerere"]))
        self.assertIn("\nA) ", m)
        self.assertIn("\nC) ", m)
        self.assertNotIn("memorie", m.lower())

    def test_seeduri_L18(self):
        planuri = {f: C.citeste_json(C.cale_plan(f)) for f in ("pilot", "minipilot", "principal")}
        self.assertEqual(planuri, plan.construieste_toate())
        self.assertEqual(plan.verifica_seeduri(planuri), [])
        stricat = plan.construieste_toate()
        stricat["pilot"]["blocuri"][0]["rulari"][0]["seed"] = plan.seeduri_anterioare()[0]
        self.assertTrue(plan.verifica_seeduri(stricat))

    def test_planuri_complete(self):
        p = C.citeste_json(C.cale_plan("principal"))
        self.assertEqual([b["model"] for b in p["blocuri"]], ["4B", "9B"])
        for b in p["blocuri"]:
            self.assertEqual(len(b["rulari"]), 70 * 4 + 10 * 3)
            self.assertEqual(len({r["id"] for r in b["rulari"]}), len(b["rulari"]))


if __name__ == "__main__":
    unittest.main()
