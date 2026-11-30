"""Teste: fluxul complet cu un model simulat, intr-o copie temporara a repo-ului (L09, L11, L15-L18).

Acopera: pilotul cu sesiuni intrerupte si reluate, erorile de infrastructura si reluarea lor, lansarea dubla,
ultima linie incompleta, raportul pilotului si al mini-pilotului, inghetarea, refuzul rularii principale fara
inghetare sau cu fisiere schimbate, rularea principala, analiza unica si refacerea iesirilor fara recalcul.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
AICI = Path(__file__).resolve().parent
sys.path.insert(0, str(AICI))
import analiza  # noqa: E402
import comun as C  # noqa: E402
import ingheata  # noqa: E402
import lmstudio  # noqa: E402
import raport_pilot  # noqa: E402
import ruleaza  # noqa: E402
import verifica  # noqa: E402

RADACINA_REALA = C.ROOT


class ModelSimulat:
    """Imita LM Studio: cauta cu o interogare plauzibila, apoi alege litera corecta daca notita-tinta a fost
    gasita (altfel „A”). La sarcinile G raspunde direct. Poate injecta erori si intreruperi."""

    def __init__(self, erori_la=(), intrerupe_la=None, cauta_mereu=False):
        self.n = 0
        self.erori_la = set(erori_la)
        self.intrerupe_la = intrerupe_la
        self.cauta_mereu = cauta_mereu
        self.notite = {n["id"]: n for n in C.incarca_notite()}
        self.sarcini = {**C.incarca_sarcini("pilot"), **C.incarca_sarcini("principal")}

    def __call__(self, messages, model_id, seed, tools):
        self.n += 1
        if self.intrerupe_la is not None and self.n == self.intrerupe_la:
            raise KeyboardInterrupt
        if self.n in self.erori_la:
            raise lmstudio.EroareInfrastructura("HTTP 400 Bad Request", "http", '{"error":"simulat"}')
        baza = {"model": model_id, "system_fingerprint": "fp-sim", "finish_reason": "stop", "tokeni_prompt": 10,
                "tokeni_completare": 5, "durata_s": 0.01, "tool_calls": []}
        if messages[0]["role"] != "system":
            return {**baza, "continut": "OK"}
        cerere = messages[1]["content"].split("\n\nVariante:")[0]
        s = next(x for x in self.sarcini.values() if x["cerere"] == cerere)
        ultimul = messages[-1]
        if ultimul["role"] == "tool":
            gasita = s["notita"] and self.notite[s["notita"]]["text"] in ultimul["content"]
            return {**baza, "continut": f"Am verificat.\nRASPUNS: {s['corect'] if gasita else 'A'}"}
        if s["notita"] is None and not self.cauta_mereu:
            return {**baza, "continut": f"RASPUNS: {s['corect']}"}
        q = self.notite[s["notita"]]["interogari_test"][0] if s["notita"] else "ceva"
        tc = [{"id": f"c{self.n}", "type": "function",
               "function": {"name": "cauta_in_memorie", "arguments": json.dumps({"interogare": q})}}]
        return {**baza, "continut": "", "tool_calls": tc, "finish_reason": "tool_calls"}


def get_json(cale):
    modele = [{"id": i, "state": "loaded", "quantization": "Q4_K_M", "loaded_context_length": 8192}
              for i in C.MODELE.values()]
    return {"data": modele}


def sesiune(faza, model=None, max_rulari=None):
    return ruleaza.ruleaza_sesiune(faza, max_rulari, apel=model or ModelSimulat(), get_json=get_json,
                                   intrare=lambda _: "")


class TestFlux(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cm_test_"))
        shutil.copytree(RADACINA_REALA / "scripts", self.tmp / "scripts",
                        ignore=shutil.ignore_patterns("SHA256SUMS", "__pycache__"))
        (self.tmp / "data").mkdir()
        for n in ("notite.json", "sarcini.json", "sarcini_pilot.json", "seeduri_anterioare.json",
                  "plan_pilot.json", "plan_minipilot.json", "plan_principal.json"):
            shutil.copy(RADACINA_REALA / "data" / n, self.tmp / "data" / n)
        (self.tmp / "PROTOCOL.md").write_text("# Protocol (copie de test)\n", encoding="utf-8")
        C.seteaza_radacina(self.tmp)

    def tearDown(self):
        C.seteaza_radacina(RADACINA_REALA)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_flux_complet(self):
        # Rularea principala inainte de pilot si de inghetare: refuzata.
        self.assertEqual(sesiune("principal"), 2)
        # Pilot: sesiune limitata, apoi intrerupta cu Ctrl+C, apoi reluata pana la capat.
        self.assertEqual(sesiune("pilot", max_rulari=30), 0)
        self.assertEqual(sesiune("pilot", model=ModelSimulat(intrerupe_la=25)), 0)
        # Ultima linie incompleta (oprire brusca in timpul scrierii) se muta in .fragment.
        with C.cale_rulari("pilot").open("ab") as f:
            f.write(b'{"id_rulare": "trunchiat')
        # Lansare dubla: faza rezervata -> refuz, fara niciun apel.
        lacat = C.DATA / ".sesiune_pilot.lock"
        lacat.write_text("alt proces", encoding="utf-8")
        m = ModelSimulat()
        self.assertEqual(sesiune("pilot", model=m), 2)
        self.assertEqual(m.n, 0)
        lacat.unlink()
        # Erori de infrastructura: o eroare izolata -> rulare invalida, reluata la finalul blocului.
        self.assertEqual(sesiune("pilot", model=ModelSimulat(erori_la={3})), 0)
        self.assertTrue((C.DATA / "rulari_pilot.jsonl.fragment").exists())
        st = verifica.stare_plan("pilot")
        self.assertTrue(all(v == "valida" for v in st.values()), st)
        rulari = C.citeste_jsonl(C.cale_rulari("pilot"))
        inv = [x for x in rulari if x["stare"] == "INVALIDA"]
        self.assertEqual(len(inv), 1)
        self.assertEqual(inv[0]["detalii_eroare"]["corp_http"], '{"error":"simulat"}')       # L15
        self.assertIn("fisier_iesire", inv[0]["detalii_eroare"])
        self.assertEqual(raport_pilot.raport("pilot"), 0)
        text = (C.REZULTATE / "pilot" / "pilot.md").read_text(encoding="utf-8")
        self.assertNotIn("INCOMPLET", text)
        self.assertIn("| 4B | B | 20 |", text)            # modelul simulat reuseste la toate E + I
        # Mini-pilot (aceleasi sarcini, alte seed-uri), apoi comparatia cu pragul.
        self.assertEqual(sesiune("minipilot", model=ModelSimulat(cauta_mereu=True)), 0)
        self.assertEqual(raport_pilot.raport("minipilot"), 0)
        text = (C.REZULTATE / "minipilot" / "minipilot.md").read_text(encoding="utf-8")
        self.assertIn("Prag atins", text)                  # 10 apeluri inutile la G in fiecare celula
        # Inghetarea; o a doua inghetare e refuzata.
        self.assertEqual(ingheata.ingheata(), 0)
        self.assertEqual(ingheata.ingheata(), 2)
        self.assertEqual(verifica.verifica_sums(), [])
        # Rularea principala: doua erori la rand opresc sesiunea (cod 3), apoi reluare pana la capat.
        self.assertEqual(sesiune("principal", model=ModelSimulat(erori_la={5, 6})), 3)
        self.assertEqual(sesiune("principal", max_rulari=200), 0)
        # Analiza inainte de final: refuzata.
        self.assertEqual(analiza.analizeaza(False), 2)
        self.assertEqual(sesiune("principal"), 0)
        # Un fisier schimbat dupa inghetare: rularea si analiza refuza.
        p = C.SCRIPTS / "oracol.py"
        original = p.read_bytes()
        p.write_bytes(original + b"\n# schimbare\n")
        self.assertEqual(sesiune("principal"), 2)
        self.assertEqual(analiza.analizeaza(False), 2)
        p.write_bytes(original)
        # Analiza: o singura data.
        self.assertEqual(analiza.analizeaza(False), 0)
        rez = C.citeste_json(C.REZULTATE / "principal" / "rezultate.json")
        self.assertEqual(rez["modele"]["4B"]["implicite_rate"]["B"]["reusite"], 60)
        self.assertEqual(rez["modele"]["4B"]["BD"]["estimare"], 0.0)
        self.assertTrue(rez["modele"]["4B"]["BD"]["verdict"].startswith("practic fără efect"))
        (C.REZULTATE / "principal" / "rezumat.md").unlink()
        self.assertEqual(analiza.analizeaza(False), 0)                       # refacere, fara recalcul
        self.assertTrue((C.REZULTATE / "principal" / "rezumat.md").exists())
        self.assertEqual(C.citeste_json(C.REZULTATE / "principal" / "rezultate.json"), rez)
        # Dupa analiza, rularea principala nu mai continua.
        self.assertEqual(sesiune("principal"), 2)
        # Analiza rezervata de alt proces: refuz.
        (C.REZULTATE / "principal" / ".analiza.lock").write_text("x", encoding="utf-8")
        self.assertEqual(analiza.analizeaza(False), 2)

    def test_integritatea_prinde_modificari(self):
        self.assertEqual(sesiune("pilot", max_rulari=10), 0)
        p = C.cale_rulari("pilot")
        linii = p.read_text(encoding="utf-8").splitlines()
        x = json.loads(linii[0])
        x["evaluare"]["reusita"] = not x["evaluare"]["reusita"]
        p.write_text("\n".join([json.dumps(x, ensure_ascii=False)] + linii[1:]) + "\n", encoding="utf-8")
        ok, probleme, _ = verifica.integritate("pilot")
        self.assertFalse(ok)
        self.assertTrue(any("evaluarea salvata" in pb for pb in probleme))
        self.assertTrue(verifica.verifica_checkpoint("pilot", exact=True))
        self.assertEqual(sesiune("pilot"), 2)

    def test_model_nepotrivit_opreste(self):
        def gj(cale):
            d = get_json(cale)
            d["data"][0]["loaded_context_length"] = 4096
            return d
        cod = ruleaza.ruleaza_sesiune("pilot", None, apel=ModelSimulat(), get_json=gj, intrare=lambda _: "")
        self.assertEqual(cod, 3)
        self.assertEqual(C.citeste_jsonl(C.cale_rulari("pilot")), [])

    def test_raportul_pilotului_incomplet(self):
        self.assertEqual(raport_pilot.raport("pilot"), 2)                    # nicio sesiune inchisa
        self.assertEqual(sesiune("pilot", max_rulari=5), 0)
        self.assertEqual(raport_pilot.raport("pilot"), 1)
        self.assertIn("INCOMPLET", (C.REZULTATE / "pilot" / "pilot.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
