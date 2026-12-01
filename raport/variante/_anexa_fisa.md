## Anexa C. Fișa de reproducere

| Element | Valoare |
|---|---|
| Tipul sistemului | agent cu o singură unealtă de căutare în memorie, apelare nativă a uneltelor, cel mult 4 apeluri ale modelului pe rulare |
| Modele | `qwen3.5-4b`, `qwen3.5-9b`, Q4_K_M; raționament oprit |
| Mediu | LM Studio 0.4.29 (Build 2), llama.cpp v2.83.0 (CPU), context 8192, 8 fire, fără GPU; lot de evaluare 512 (4B) și 2048 (9B) |
| Eșantionare | temperatura 0,7, top_p 0,8, top_k 20, min_p 0, repeat_penalty 1,0; max. 400 de tokeni pe apel |
| Prompturi | `scripts/prompturi.py`; textele integral în Anexa A |
| Regăsire | BM25 determinist (k1 = 1,5, b = 0,75), normalizare românească, primele 3 rezultate; `scripts/memorie.py`; corpus `data/notite.json` |
| Sarcini | `data/sarcini.json` (80), `data/sarcini_pilot.json` (30) |
| Oracol | extragerea literei din „RASPUNS: X” și verificarea țintei; `scripts/oracol.py`; reguli în Anexa A |
| Agregare | medii pereche pe sarcină; bootstrap pe notițe, 10.000 de extrageri, seed 20261130; `scripts/analiza.py` |
| Aleatoriu | o rulare pe sarcină, model și condiție; seed comun tuturor condițiilor și modelelor (`data/plan_principal.json`) |
| Jurnale | `data/rulari_pilot.jsonl`, `data/rulari_principal.jsonl` (fiecare apel, interogare, rezultat al uneltei și răspuns), `data/sesiuni.jsonl` |
| Versiunea înghețată | tag `v1.0-inghetat`, commitul `14d66d3`, manifest `scripts/SHA256SUMS` |
| Durata | pilot ≈ 1 h 20 min (220 de rulări); principal ≈ 4 h 17 min (620 de rulări) |
| Hardware | laptop Ryzen 7, 32 GB RAM, fără placă video dedicată |
