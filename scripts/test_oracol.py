"""Teste: oracolul, cu cazuri-limita (L14), si detectiile din raspunsul LM Studio (L05, L07)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent  # noqa: E402
import lmstudio  # noqa: E402
import oracol as O  # noqa: E402

S_I = {"id": "I01", "tip": "I", "notita": "N01", "corect": "B", "variante": {"A": "x", "B": "y", "C": "z"}}
S_G = {"id": "G01", "tip": "G", "notita": None, "corect": "A", "variante": {"A": "x", "B": "y", "C": "z"}}


def rez(raspuns, cautari=()):
    return {"raspuns": raspuns, "cautari": list(cautari)}


def c(valid=True, rezultate=("N01",)):
    return {"nume": "cauta_in_memorie", "argumente": "{}", "valid": valid, "interogare": "q" if valid else None,
            "rezultate": list(rezultate) if valid else []}


class TestLitera(unittest.TestCase):
    def test_forme(self):
        for t, asteptat in [("RASPUNS: B", "B"), ("răspuns: b", "B"), ("Explicatie.\nRĂSPUNS: C", "C"),
                            ("**RASPUNS: A**", "A"), ("RASPUNS:B", "B"), ("RASPUNS : (C)", "C"),
                            ("RASPUNS: B\nRASPUNS: B", "B"), ("RASPUNS: A, RASPUNS: B sau RASPUNS: C", "ambiguu"),
                            ("RASPUNS: A/B", "ambiguu"), ("NERASPUNS: B", "fara_litera"),
                            ("RĂSPUNS: A sau B", "ambiguu"), ("RASPUNS: C ori A", "ambiguu"), ("RASPUNS: A, C", "ambiguu"),
                            ("RASPUNS: B, a doua variantă", "B"), ("RASPUNS: B.", "B"), ("Aleg C.\nRASPUNS: C", "C"),
                            ("Aleg B.", "fara_litera"), ("RASPUNS: D", "fara_litera"), ("RASPUNS: Bucuresti", "fara_litera"),
                            ("", "fara_litera"), (None, "fara_raspuns")]:
            self.assertEqual(O.litera(t), asteptat, t)


class TestEvaluare(unittest.TestCase):
    def test_categorii_A_D_B(self):
        for cond in "ADB":
            self.assertEqual(O.evalueaza(S_I, cond, rez(None, [c()]))["categorie"], "limita")
            self.assertEqual(O.evalueaza(S_I, cond, rez("RASPUNS: B"))["categorie"], "fara_apel")
            ev0 = O.evalueaza(S_I, cond, rez("RASPUNS: B"))
            self.assertFalse(ev0["reusita"])                                   # corect fara tinta
            self.assertTrue(ev0["corect_fara_tinta"])
            self.assertEqual(O.evalueaza(S_I, cond, rez("RASPUNS: B", [c(False)]))["categorie"], "apel_invalid")
            self.assertEqual(O.evalueaza(S_I, cond, rez("RASPUNS: B", [c(rezultate=("N02",))]))["categorie"],
                             "nota_negasita")
            self.assertEqual(O.evalueaza(S_I, cond, rez("RASPUNS: A", [c()]))["categorie"], "gasita_gresit")
            ev = O.evalueaza(S_I, cond, rez("RASPUNS: B", [c(False), c(rezultate=("N02",)), c()]))
            self.assertEqual((ev["categorie"], ev["reusita"], ev["apeluri_invalide"]), ("reusita", True, 1))

    def test_categorii_C(self):
        self.assertEqual(O.evalueaza(S_I, "C", rez("RASPUNS: B"))["categorie"], "reusita")
        self.assertEqual(O.evalueaza(S_I, "C", rez("RASPUNS: C"))["categorie"], "gasita_gresit")
        self.assertEqual(O.evalueaza(S_I, "C", rez(None))["categorie"], "limita")

    def test_generale(self):
        ev = O.evalueaza(S_G, "A", rez("RASPUNS: A"))
        self.assertEqual((ev["reusita"], ev["apel_inutil"]), (True, False))
        ev = O.evalueaza(S_G, "B", rez("RASPUNS: A", [c(False)]))
        self.assertEqual((ev["reusita"], ev["apel_inutil"]), (True, True))
        self.assertFalse(O.evalueaza(S_G, "D", rez("RASPUNS: A, RASPUNS: B sau RASPUNS: C"))["reusita"])


def raspuns_lm(**k):
    m = {"role": "assistant", "content": k.get("content", "RASPUNS: A")}
    for camp in ("reasoning_content", "reasoning", "tool_calls"):
        if camp in k:
            m[camp] = k[camp]
    if "message" in k:
        m = k["message"]
    return {"model": k.get("model", "qwen3.5-4b"), "system_fingerprint": "fp",
            "choices": [{"message": m, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 3,
                      "completion_tokens_details": {"reasoning_tokens": k.get("rt", 0)}}}


class TestLMStudio(unittest.TestCase):
    def test_ok(self):
        r = lmstudio.interpreteaza(raspuns_lm(), "qwen3.5-4b", 1.0)
        self.assertEqual((r["model"], r["system_fingerprint"], r["tool_calls"]), ("qwen3.5-4b", "fp", []))

    def test_invalide(self):
        for k, etapa in [({"model": "qwen3.5-9b"}, "provenienta"), ({"reasoning_content": "hmm"}, "rationament"),
                         ({"reasoning_content": "  ", "reasoning": "hmm"}, "rationament"),
                         ({"message": None}, "structura"), ({"content": 5}, "structura"),
                         ({"tool_calls": [{"type": "function", "function": {"name": "x", "arguments": "{}"}}]},
                          "structura"),
                         ({"tool_calls": "x"}, "structura"),
                         ({"content": "<think>x</think>RASPUNS: A"}, "rationament"), ({"rt": 5}, "rationament")]:
            with self.assertRaises(lmstudio.EroareInfrastructura) as cm:
                lmstudio.interpreteaza(raspuns_lm(**k), "qwen3.5-4b", 1.0)
            self.assertEqual(cm.exception.detalii["etapa"], etapa)
            self.assertIsNotNone(cm.exception.detalii["corp_http"])     # L15
        for rau in ({"model": "qwen3.5-4b"}, [], {"model": "qwen3.5-4b", "choices": []},
                    dict(raspuns_lm(), usage="x"), dict(raspuns_lm(), usage={"completion_tokens_details": 3})):
            with self.assertRaises(lmstudio.EroareInfrastructura):
                lmstudio.interpreteaza(rau, "qwen3.5-4b", 1.0)

    def test_model_incarcat_L06(self):
        ok = {"data": [{"id": "qwen3.5-4b", "state": "loaded", "quantization": "Q4_K_M", "loaded_context_length": 8192}]}
        self.assertEqual(lmstudio.verifica_model_incarcat("qwen3.5-4b", ok), [])
        self.assertTrue(lmstudio.verifica_model_incarcat("qwen3.5-9b", ok))
        self.assertTrue(lmstudio.verifica_model_incarcat("qwen3.5-4b", None))
        for camp, val in (("state", "not-loaded"), ("quantization", "Q8_0"), ("loaded_context_length", 4096)):
            rau = {"data": [dict(ok["data"][0], **{camp: val})]}
            self.assertTrue(lmstudio.verifica_model_incarcat("qwen3.5-4b", rau), camp)
        doua = {"data": ok["data"] + [{"id": "qwen3.5-9b", "state": "loaded"}]}
        self.assertTrue(any("alte modele" in p for p in lmstudio.verifica_model_incarcat("qwen3.5-4b", doua)))
        self.assertEqual(lmstudio.verifica_model_incarcat("qwen3.5-4b", None, "server inaccesibil"),
                         ["server inaccesibil"])

    def test_esantionarea_qwen(self):
        self.assertEqual(lmstudio.ESANTIONARE, {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0,
                                                "repeat_penalty": 1.0})


class TestAgent(unittest.TestCase):
    def test_apel_in_text(self):
        self.assertTrue(agent.apel_in_text('<tool_call>{"name": "cauta_in_memorie"}</tool_call>'))
        self.assertTrue(agent.apel_in_text("cauta_in_memorie(interogare='masina')"))
        self.assertFalse(agent.apel_in_text("Aleg varianta B.\nRASPUNS: B"))
        self.assertFalse(agent.apel_in_text(None))

    def test_eroare_pastreaza_apelurile_anterioare(self):
        notite = [{"id": "N01", "titlu": "Vehiculul", "text": "Conduce o mașină electrică."}]
        s = {"id": "I01", "tip": "I", "notita": "N01", "cerere": "Unde opresc?", "corect": "A",
             "variante": {"A": "x", "B": "y", "C": "z"}}
        n = {"k": 0}

        def apel(msgs, model_id, seed, tools):
            n["k"] += 1
            if n["k"] == 2:
                raise lmstudio.EroareInfrastructura("HTTP 500", "http", "corp")
            return {"continut": "", "tool_calls": [{"id": "c1", "type": "function", "function": {
                "name": "cauta_in_memorie", "arguments": '{"interogare": "masina"}'}}], "finish_reason": "tool_calls",
                "model": model_id, "system_fingerprint": "fp", "tokeni_prompt": 1, "tokeni_completare": 1,
                "durata_s": 0.0}
        with self.assertRaises(lmstudio.EroareInfrastructura) as cm:
            agent.ruleaza_sarcina(s, "A", notite, "qwen3.5-4b", 5000, apel)
        self.assertEqual(len(cm.exception.detalii["apeluri_anterioare"]), 1)
        self.assertEqual(cm.exception.detalii["cautari_anterioare"][0]["rezultate"], ["N01"])


if __name__ == "__main__":
    unittest.main()
