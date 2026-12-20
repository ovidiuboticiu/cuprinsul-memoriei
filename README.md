# Cuprinsul memoriei

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25463890.svg)](https://doi.org/10.5281/zenodo.25463890)

**Summary (English, AI-assisted translation; the Romanian text is authoritative).** *Does a small local AI agent search its memory more if its prompt lists the stored notes?* This preregistered experiment compared four conditions on Qwen3.5 4B and 9B (LM Studio, CPU only), with a BM25 memory-search tool over 40 fictional Romanian notes: the tool alone (A); plus a generic memory reminder (D); plus a table of contents of the 40 note titles (B); and the relevant note given directly (C). On 60 requests whose need for memory was implicit, the primary comparison B − D was +10.0 percentage points for both models and **inconclusive** (95% CI −3.3 to +23.3 and −1.7 to +21.7). The secondary comparison B − A was +26.7 and +38.3 points, **clearly positive** for both models. With the reminder and titles, the smaller model searched unnecessarily on 3 of 10 general requests (0 with the tool alone, 7 with the reminder alone); the titles added about 211 prompt tokens over the reminder alone. All materials are in Romanian. Independent research assisted by AI; without human peer review. Report: [raport/raport_cuprinsul_memoriei.pdf](raport/raport_cuprinsul_memoriei.pdf).

**Caută un agent AI local în memoria lui dacă îi pui în prompt lista notițelor?**

Când informația nu e deja în context, un agent cu memorie externă o folosește doar dacă decide s-o caute și o găsește. Experimentul a testat, pe modele locale mici (Qwen3.5 4B și 9B, rulate pe procesor în LM Studio), dacă un cuprins scurt (doar titlurile celor 40 de notițe din memorie), pus în promptul de sistem, îl ajută pe agent să ajungă la informația potrivită când cererea nu pomenește memoria.

Experimentul nu studiază uitarea din antrenare: informația există mereu în memoria externă, iar întrebarea este dacă agentul ajunge la ea.

**Stare:** experiment încheiat (decembrie 2026). Protocolul a fost înghețat înainte de rularea principală, prin tagul Git `v1.0-inghetat` și manifestul `scripts/SHA256SUMS`; antetul lui a rămas cel din momentul înghețării. Raportul final: [raport/raport_cuprinsul_memoriei.pdf](raport/raport_cuprinsul_memoriei.pdf).

## Rezultatele pe scurt

Patru condiții, construite prin adăugare: **A** — doar unealta de căutare; **D** — A plus o scurtă reamintire a memoriei și de când trebuie consultată; **B** — D plus lista celor 40 de titluri; **C** — D plus notița relevantă, dată direct (reper). Măsura preînregistrată: „literă corectă și notița-țintă prezentă în rezultatele căutării”, la 60 de cereri implicite.

| Model | A | D | B | C |
|---|---|---|---|---|
| Qwen3.5 4B | 28/60 (47%) | 38/60 (63%) | 44/60 (73%) | 57/60 (95%) |
| Qwen3.5 9B | 31/60 (52%) | 48/60 (80%) | 54/60 (90%) | 59/60 (98%) |

- **Comparația principală, B − D** (titlurile peste reamintire): +10,0 puncte procentuale la ambele modele, IC 95% [−3,3; +23,3] la 4B și [−1,7; +21,7] la 9B. Verdict preînregistrat: **neconcludent**.
- **Comparația secundară, B − A** (reamintirea și titlurile peste unealta singură): +26,7 puncte la 4B, IC 95% [+10,0; +43,3], și +38,3 la 9B, IC 95% [+25,0; +53,3]. Verdict: **ajută**, la ambele modele.
- **Costul:** la 10 cereri care nu aveau nevoie de memorie, rulările cu căutări inutile au fost, în A, D și B, 0, 7 și 3 la 4B și 1, 4 și 1 la 9B. Lista titlurilor a adăugat în medie circa 211 tokeni la fiecare cerere.

Rezultatele privesc două modele din aceeași familie, o memorie mică și curată, o căutare pe cuvinte (BM25) și sarcini construite. Limitele și explicațiile alternative sunt în raport.

## Structura

- `PROTOCOL.md` – întrebarea, designul, regulile de decizie, procesul și limitele, în forma înghețată;
- `scripts/` – codul (Python, doar biblioteca standard), testele automate și manifestul `SHA256SUMS`;
- `data/` – memoria fictivă, sarcinile, planurile și jurnalele complete ale pilotului și ale rulării principale (fiecare apel, interogare, rezultat al uneltei și răspuns);
- `rezultate/` – raportul pilotului și analiza principală (`rezultate.json`, `rezumat.md`, `raspunsuri.md` cu toate răspunsurile);
- `raport/` – raportul final (PDF), sursa lui Markdown, fișierele de construire și auditul pre-execuție integral (`audit/audit_preexecutie.md`).

## Cum se rulează

### Windows (PowerShell)

Ai nevoie de Python 3.10+ și, pentru rulările cu modelul, de LM Studio cu serverul local pornit (port 1234). Nu sunt necesare biblioteci externe. Toate comenzile se dau din rădăcina repo-ului. Comenzile complete, cu ordinea pașilor, sunt în secțiunea 12 a [protocolului](PROTOCOL.md).

```powershell
# Testele automate (fără LM Studio)
python -m unittest discover -s scripts -p "test_*.py"

# Simularea făcută înainte de rulare (lățimea intervalelor)
python scripts\estimare_ic.py

# Rulările cu modelul și analiza (vezi protocolul, secțiunea 12)
python scripts\ruleaza.py --faza principal
python scripts\analiza.py
```

Atenție la PowerShell: un click în fereastră (QuickEdit) pune rularea pe pauză până apeși o tastă. O sesiune se oprește în siguranță cu Ctrl+C; rularea în curs se reface la sesiunea următoare, cu același seed.

### Linux și macOS

Scripturile folosesc doar biblioteca standard Python, deci merg la fel, cu `python3` și căi cu `/`. Testele, verificarea versiunii înghețate și refacerea analizei au fost verificate pe Linux; pe macOS nu au fost încercate.

```bash
# Testele automate (fără LM Studio)
python3 -m unittest discover -s scripts -p "test_*.py"

# Verificarea versiunii înghețate (Linux; pe macOS: shasum -a 256 -c scripts/SHA256SUMS)
sha256sum -c scripts/SHA256SUMS

# Simularea făcută înainte de rulare
python3 scripts/estimare_ic.py
```

Rularea cu modelul folosește aceleași comenzi ca în protocol, cu `python3` și `/` (de exemplu `python3 scripts/ruleaza.py --faza pilot`). LM Studio există și pentru Linux și macOS. La pornirea fiecărei sesiuni, scriptul cere versiunea LM Studio, runtime-ul, numărul de fire, GPU offload, contextul și starea opțiunii „Enable Thinking”, iar valorile se consemnează în jurnalul sesiunilor. Mediul fixat în protocol este cel al rulării originale (Windows, runtime CPU llama.cpp v2.83.0, 8 fire, fără GPU): pilotul pornește și cu alt mediu, cu un avertisment, dar faza principală se oprește dacă mediul declarat diferă. O replicare pe alt sistem se face deci într-o copie a repo-ului, cu lista `MEDIU_PROTOCOL` din `scripts/ruleaza.py` adaptată, cu un protocol și un manifest noi și cu diferențele de mediu raportate. Rularea principală și analiza verifică singure manifestul SHA-256 și refuză să pornească dacă vreun fișier înghețat s-a schimbat.

### Reproducere și replicare

- **Analiza se reproduce exact.** Din datele brute publicate, analiza dă aceleași cifre și aceleași intervale (bootstrap cu seed fix), pe orice sistem. Ea refuză să ruleze a doua oară peste rezultatele publicate; pentru o verificare independentă, într-o copie a repo-ului se șterg `rezultate.json`, `rezumat.md` și `raspunsuri.md` din `rezultate/principal/`, apoi se rulează `python3 scripts/analiza.py`. Pe Linux, analiza a refăcut cele trei fișiere identice octet cu octet.
- **Rulările cu modelul nu se reproduc identic.** Pe alt sistem de operare, alt runtime llama.cpp sau alt procesor, mici diferențe numerice pot schimba textul generat, chiar cu aceleași seed-uri. O rulare nouă este deci o **replicare** a experimentului într-un mediu diferit, nu o reproducere identică, iar diferențele de mediu se raportează.

## Procesul

Protocol și cod → audit pre-execuție unic (Codex, pe commitul `a622422`; textul integral în `raport/audit/audit_preexecutie.md`) → corecturi → pilot (220 de rulări, fără corectură) → înghețare → rulare principală (620 de rulări valide, 1 decembrie 2026) → analiză rulată o singură dată → citirea manuală a tuturor răspunsurilor de către autor → raport → evaluare independentă a experimentului și a raportului (ChatGPT, cu acces la repo) → o singură revizie a raportului.

## Notă despre trimiterile din protocol, cod și audit

Protocolul înghețat, codul și auditul de dinaintea rulării conțin trimiteri formate din litera L și un număr de două cifre. Sunt numerele unor reguli dintr-un catalog de lecții pe care autorul îl ține din experimentele anterioare, aplicate aici la proiectarea experimentului (de exemplu: verificarea modelului încărcat, jurnalul care nu se poate rescrie, analiza rulată o singură dată). Ele nu se mai pot scoate din protocol și din cod fără a schimba versiunea înghețată, verificată prin amprentele SHA-256, iar auditul e publicat în forma lui originală. Pentru înțelegerea experimentului nu e nevoie de catalog: fiecare regulă e descrisă în text acolo unde e aplicată.

## Licențe

Raportul, protocolul, documentația, memoria fictivă, sarcinile și datele sunt publicate sub **CC BY 4.0**, iar codul Python din `scripts/` sub **MIT**. Detaliile sunt în [LICENSES.md](LICENSES.md). Pentru citare: [CITATION.cff](CITATION.cff).

**Citare:** Boticiu, O. (2026). *Caută un agent AI local în memoria lui dacă îi pui în prompt lista notițelor? Un experiment preînregistrat cu Qwen3.5 4B și 9B, pe un laptop fără placă video* (v1.0-raport-final) [Raport tehnic]. Zenodo. https://doi.org/10.5281/zenodo.25463890

## Autor și mod de lucru

Ovidiu Boticiu, România. Cercetare independentă, asistată de AI: întrebarea, designul, deciziile, rularea și interpretarea aparțin autorului. Claude (Anthropic) a construit protocolul, codul, analizele și raportul, la cererea și sub controlul autorului. Auditul de dinaintea rulării a fost făcut de Codex (OpenAI), iar evaluarea independentă a raportului de ChatGPT (OpenAI), instrumente AI distincte; acestea nu sunt o evaluare inter pares umană.
