"""Teste: fluxul complet cu un model simulat, intr-o copie temporara a repo-ului (L09, L11, L15-L18).

Acopera: pilotul cu sesiuni intrerupte si reluate, erorile de infrastructura si reluarea lor, rezervarea unica,
ultima linie incompleta (in jurnalul rularilor si in cel al sesiunilor), raportul si reperul pilotului, o
corectura de text dupa pilot (pilotul ramane verificabil), mini-pilotul comparat cu reperul, inghetarea,
refuzul rularii principale fara pilot incheiat, fara inghetare, cu fisiere schimbate sau cu alt mediu declarat,
rularea principala, analiza unica, refacerea iesirilor fara recalcul si refuzul analizei sub alta rezervare.
"""
from __future__ import annotations

import contextlib
import io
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
    if cale == "/api/v0/models":          # un singur model incarcat odata
        modele = modele[:1] if get_json.incarcat == "4B" else modele[1:]
    return {"data": modele}, None


get_json.incarcat = "4B"


class ApelCuIncarcare:
    """Simuleaza incarcarea JIT: modelul cerut devine singurul model incarcat."""

    def __init__(self, model):
        self.model = model

    @property
    def n(self):
        return self.model.n

    def __call__(self, messages, model_id, seed, tools):
        get_json.incarcat = "4B" if model_id == C.MODELE["4B"] else "9B"
        return self.model(messages, model_id, seed, tools)


def sesiune(faza, model=None, max_rulari=None, intrare=lambda _: ""):
    with contextlib.redirect_stdout(io.StringIO()):
        return ruleaza.ruleaza_sesiune(faza, max_rulari, apel=ApelCuIncarcare(model or ModelSimulat()),
                                       get_json=get_json, intrare=intrare)


def tacut(f, *a):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a)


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
        # Ultimele linii incomplete (oprire brusca) in ambele jurnale se muta in .fragment.
        with C.cale_rulari("pilot").open("ab") as f:
            f.write(b'{"id_rulare": "trunchiat')
        with C.cale_sesiuni().open("ab") as f:
            f.write(b'{"tip": "pornire", "sesi')
        # Rezervare unica: alt proces activ -> refuz, fara niciun apel.
        lacat = C.DATA / ".rezervare.lock"
        lacat.write_text("alt proces", encoding="utf-8")
        m = ModelSimulat()
        self.assertEqual(sesiune("pilot", model=m), 2)
        self.assertEqual(m.n, 0)
        self.assertEqual(tacut(analiza.analizeaza, False), 2)
        self.assertEqual(tacut(raport_pilot.raport, "pilot"), 2)
        lacat.unlink()
        # Erori de infrastructura: o eroare izolata -> rulare invalida, reluata la finalul blocului.
        self.assertEqual(sesiune("pilot", model=ModelSimulat(erori_la={3})), 0)
        self.assertTrue((C.DATA / "rulari_pilot.jsonl.fragment").exists())
        self.assertTrue((C.DATA / "sesiuni.jsonl.fragment").exists())
        st = verifica.stare_plan("pilot")
        self.assertTrue(all(v == "valida" for v in st.values()), st)
        rulari = C.citeste_jsonl(C.cale_rulari("pilot"))
        inv = [x for x in rulari if x["stare"] == "INVALIDA"]
        self.assertEqual(len(inv), 1)
        self.assertEqual(inv[0]["detalii_eroare"]["corp_http"], '{"error":"simulat"}')       # L15
        self.assertIn("fisier_iesire", inv[0]["detalii_eroare"])
        # Dovada verificarii modelului dupa incalzire, pe fiecare bloc.
        blocuri = [s for s in verifica.sesiuni("pilot") if s.get("tip") == "bloc"]
        self.assertTrue(blocuri and all(b["api_v0_models_dupa_incalzire"] for b in blocuri if b["acceptat"]))
        self.assertEqual(tacut(raport_pilot.raport, "pilot"), 0)
        text = (C.REZULTATE / "pilot" / "pilot.md").read_text(encoding="utf-8")
        self.assertNotIn("INCOMPLET", text)
        self.assertIn("| 4B | B | 10/10 | 10 |", text)        # implicite: valide/planificate, apoi reusite
        self.assertIn("Criteriul de plafon este atins", text)
        self.assertTrue((C.REZULTATE / "pilot" / "reper.json").exists())
        # Corectura unica a unui text vazut de model: pilotul ramane verificabil (constatarea 1 a auditului).
        p = C.SCRIPTS / "prompturi.py"
        p.write_text(p.read_text(encoding="utf-8").replace("caută în memorie înainte să răspunzi",
                                                           "caută mai întâi în memorie"), encoding="utf-8")
        ok, probleme, _ = verifica.integritate("pilot")
        self.assertTrue(ok, probleme)
        # Mini-pilot cu textul nou, comparat cu reperul pilotului.
        self.assertEqual(sesiune("minipilot", model=ModelSimulat(cauta_mereu=True)), 0)
        self.assertEqual(tacut(raport_pilot.raport, "minipilot"), 0)
        text = (C.REZULTATE / "minipilot" / "minipilot.md").read_text(encoding="utf-8")
        self.assertNotIn("neevaluabil", text)
        self.assertIn("Prag atins", text)                  # 10 apeluri inutile la G in fiecare celula
        # Inghetarea; o a doua inghetare e refuzata.
        self.assertEqual(tacut(ingheata.ingheata), 0)
        self.assertEqual(tacut(ingheata.ingheata), 2)
        self.assertEqual(verifica.verifica_sums(), [])
        # Un mediu declarat diferit de protocol: rularea principala refuza.
        self.assertEqual(sesiune("principal", intrare=lambda q: "4" if q.startswith("CPU Threads") else ""), 2)
        # Rularea principala: doua erori la rand opresc sesiunea (cod 3), apoi reluare pana la capat.
        self.assertEqual(sesiune("principal", model=ModelSimulat(erori_la={5, 6})), 3)
        self.assertEqual(sesiune("principal", max_rulari=200), 0)
        # Analiza inainte de final: refuzata.
        self.assertEqual(tacut(analiza.analizeaza, False), 2)
        self.assertEqual(sesiune("principal"), 0)
        # Un fisier schimbat dupa inghetare: rularea si analiza refuza.
        p = C.SCRIPTS / "oracol.py"
        original = p.read_bytes()
        p.write_bytes(original + b"\n# schimbare\n")
        self.assertEqual(sesiune("principal"), 2)
        self.assertEqual(tacut(analiza.analizeaza, False), 2)
        p.write_bytes(original)
        # Analiza: o singura data; JSON strict (fara NaN).
        self.assertEqual(tacut(analiza.analizeaza, False), 0)
        text_json = (C.REZULTATE / "principal" / "rezultate.json").read_text(encoding="utf-8")
        self.assertNotIn("NaN", text_json)
        rez = json.loads(text_json)
        m4 = rez["modele"]["4B"]
        self.assertEqual(m4["implicite_rate"]["B"], {"reusite": 60, "valide": 60, "rata": 100.0})
        self.assertEqual(m4["BD"]["estimare"], 0.0)
        self.assertTrue(m4["BD"]["ic_degenerat"])
        self.assertEqual((m4["BD"]["n_notite"], m4["BD"]["discordante_plus"]), (30, 0))
        self.assertTrue(m4["BD"]["verdict"].startswith("practic fără efect"))
        self.assertEqual(rez["H2_exploratoriu"]["sarcini_comune"], 60)
        self.assertEqual(rez["infrastructura"]["pozitii_incheiate"], 620)
        (C.REZULTATE / "principal" / "rezumat.md").unlink()
        self.assertEqual(tacut(analiza.analizeaza, False), 0)                 # refacere, fara recalcul
        self.assertTrue((C.REZULTATE / "principal" / "rezumat.md").exists())
        self.assertEqual(json.loads((C.REZULTATE / "principal" / "rezultate.json").read_text(encoding="utf-8")), rez)
        # Dupa analiza, rularea principala nu mai continua.
        self.assertEqual(sesiune("principal"), 2)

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

    def test_integritatea_verifica_cautarile_si_raspunsul(self):
        self.assertEqual(sesiune("pilot", max_rulari=30), 0)
        rulari = C.citeste_jsonl(C.cale_rulari("pilot"))
        k = next(i for i, x in enumerate(rulari) if x["rezultat"]["cautari"])
        rau = json.loads(json.dumps(rulari[k]))
        rau["rezultat"]["cautari"][0]["rezultate"] = ["N99"]
        self.assertTrue(any("rezultatele cautarii" in p for p in verifica._transcriere(1, rau["rezultat"],
                                                                                        __import__("memorie").Memorie(C.incarca_notite()))))
        rau = json.loads(json.dumps(rulari[k]))
        rau["rezultat"]["raspuns"] = "RASPUNS: C"
        self.assertTrue(any("raspunsul final" in p for p in verifica._transcriere(1, rau["rezultat"], None)))
        rau = json.loads(json.dumps(rulari[k]))
        rau["rezultat"]["apeluri"] = []
        self.assertTrue(verifica._transcriere(1, rau["rezultat"], None))

    def test_model_nepotrivit_opreste_si_lasa_dovada(self):
        def gj(cale):
            d, e = get_json(cale)
            d["data"][0]["loaded_context_length"] = 4096
            return d, e
        with contextlib.redirect_stdout(io.StringIO()):
            cod = ruleaza.ruleaza_sesiune("pilot", None, apel=ApelCuIncarcare(ModelSimulat()), get_json=gj,
                                          intrare=lambda _: "")
        self.assertEqual(cod, 3)
        self.assertEqual(C.citeste_jsonl(C.cale_rulari("pilot")), [])
        bloc = [s for s in verifica.sesiuni("pilot") if s.get("tip") == "bloc"][0]
        self.assertFalse(bloc["acceptat"])
        self.assertIsNotNone(bloc["api_v0_models_dupa_incalzire"])

    def test_server_inaccesibil(self):
        with contextlib.redirect_stdout(io.StringIO()):
            cod = ruleaza.ruleaza_sesiune("pilot", None, apel=ApelCuIncarcare(ModelSimulat()),
                                          get_json=lambda c: (None, f"{c}: server inaccesibil"),
                                          intrare=lambda _: "")
        self.assertEqual(cod, 3)
        bloc = [s for s in verifica.sesiuni("pilot") if s.get("tip") == "bloc"][0]
        self.assertIn("server inaccesibil", bloc["probleme"][0])

    def test_raportul_pilotului_incomplet(self):
        self.assertEqual(tacut(raport_pilot.raport, "pilot"), 2)              # nicio sesiune inchisa
        self.assertEqual(sesiune("pilot", max_rulari=5), 0)
        self.assertEqual(tacut(raport_pilot.raport, "pilot"), 1)
        self.assertIn("INCOMPLET", (C.REZULTATE / "pilot" / "pilot.md").read_text(encoding="utf-8"))
        self.assertFalse((C.REZULTATE / "pilot" / "reper.json").exists())


if __name__ == "__main__":
    unittest.main()
