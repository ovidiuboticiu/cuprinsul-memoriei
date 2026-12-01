---
title: "Ajută un agent AI local să-și consulte memoria dacă vede doar titlurile notițelor?"
subtitle: "Un experiment preînregistrat cu agenți Qwen3.5 (4B și 9B), memorie externă și un cuprins în promptul de sistem"
author: "Ovidiu Boticiu"
date: "1 decembrie 2026"
lang: ro-RO
---

\Needspace{6\baselineskip}

## Rezumat

**Obiectiv.** Un agent cu memorie externă ajunge la o informație doar dacă decide să o caute. Întrebarea a pornit de la o discuție publică: cum poate un sistem AI să recupereze o informație pe care o are stocată, dacă nu mai „știe” nici măcar că ea există? Studiul testează o soluție simplă: un cuprins format doar din titlurile notițelor, pus în promptul de sistem.

**Metodă.** Un agent local, rulat pe procesor în LM Studio cu modelele Qwen3.5 4B și Qwen3.5 9B, a primit o unealtă de căutare deterministă (BM25) într-o memorie de 40 de notițe fictive despre un utilizator inventat, în limba română. S-au comparat patru condiții, construite prin adăugare: A, doar unealta; D, unealta și o frază generică de reamintire a memoriei; B, D plus cuprinsul cu cele 40 de titluri; C, D plus notița relevantă pusă direct în context (reper de acces direct). Setul final a avut 80 de sarcini cu trei variante de răspuns, dintre care 60 implicite (nevoia de memorie nu este spusă, dar notița decide alegerea corectă). Măsura principală a fost „literă corectă și țintă prezentă” la sarcinile implicite, iar comparația principală, diferența B − D, cu interval de încredere bootstrap pe notițe și prag de relevanță de 15 puncte procentuale. Protocolul a fost auditat o dată, pilotat și înghețat înainte de rularea principală (620 de rulări, toate valide).

**Rezultate.** Comparația principală, B − D, a ieșit **neconcludentă** la ambele modele: +10,0 puncte procentuale la 4B (IC 95%: −3,3 până la +23,3) și +10,0 la 9B (IC 95%: −1,7 până la +21,7). Comparația secundară, B − A (reamintire și cuprins împreună, față de unealta simplă), a arătat un câștig clar la ambele modele: +26,7 puncte la 4B (IC 95%: +10,0 până la +43,3) și +38,3 la 9B (IC 95%: +25,0 până la +53,3). Descriptiv, modelul 4B a lăsat fără nicio căutare 19 din 60 de cereri implicite în condiția A (4 în B), iar modelul 9B a căutat aproape mereu, dar nu a găsit notița la 22 de cereri în A (5 în B). Față de reamintirea singură, cuprinsul nu a crescut căutările inutile la cererile fără nevoie de memorie.

**Concluzie.** Pe aceste modele mici, o unealtă de memorie singură a fost insuficientă: agentul a ajuns la notița potrivită și a răspuns corect la aproximativ jumătate din cererile implicite. Pachetul format din reamintire și cuprins a crescut clar această proporție. Contribuția proprie a titlurilor, peste simpla reamintire, a fost estimată la aproximativ +10 puncte la ambele modele, dar experimentul nu a putut stabili dacă este reală. Rezultatele privesc o memorie mică și curată, o căutare pe cuvinte și sarcini construite ca notița să decidă clar alegerea.

**Cuvinte-cheie:** agenți cu memorie; modele de limbaj locale; apelarea uneltelor; recuperarea informației; inginerie a prompturilor; preînregistrare; bootstrap pe grupuri.

\clearpage

\Needspace{6\baselineskip}

## Abstract

**Background.** An agent with external memory can only use a stored fact if it decides to look for it; one simple remedy is a table of contents of note titles in the system prompt.

**Question.** Does adding such a table of contents to a generic memory reminder help small local agents use the right note when the need for memory is unstated?

**Design.** Two models, Qwen3.5 4B and Qwen3.5 9B (LM Studio, CPU only), drove the same agent with native tool calling and a deterministic BM25 search tool over 40 fictional Romanian notes. Four nested conditions were compared: the tool alone (A); A plus a generic reminder (D); D plus the 40 titles (B); and D plus the relevant note placed directly in context (C, a direct-access benchmark). The final set had 80 three-option tasks: 60 implicit (the need for memory is not stated, but the note determines the correct option), 10 explicit and 10 general tasks that need no memory. The primary measure was “correct letter with the target note present in the search results” on implicit tasks; the primary comparison was B − D, with a cluster bootstrap over the 30 target notes and a symmetric 15-percentage-point relevance threshold. The protocol was audited once by a separate AI tool (not human peer review), piloted without correction (pilot data excluded), and frozen by a Git tag and SHA-256 hashes before the main run.

**Results.** All 620 main runs were valid. The primary comparison B − D was **inconclusive** for both models: +10.0 percentage points (pp) for 4B (95% CI −3.3 to +23.3) and +10.0 pp for 9B (95% CI −1.7 to +21.7). The secondary comparison B − A showed that the reminder and the titles together **help** both models: +26.7 pp for 4B (95% CI +10.0 to +43.3) and +38.3 pp for 9B (95% CI +25.0 to +53.3). Descriptively, in condition A the 4B agent made no search at all on 19 of 60 implicit requests, while the 9B agent almost always searched but missed the target note on 22. Unnecessary searches on 10 general tasks (A/D/B) were 0/7/3 for 4B and 1/4/1 for 9B. Twenty-five runs (4%) were cut off at the 400-token limit; excluding them (a post hoc exploratory analysis) left both verdicts unchanged.

**Conclusion.** With the memory tool alone, these small agents reached the right note and answered correctly on about half of the implicit requests; a reminder together with the titles raised this clearly, with few extra unnecessary searches. The titles' own contribution over the reminder alone (about +10 points for both models) could not be established. The results concern a small, clean memory and keyword search.

**Keywords:** memory-augmented agents; local language models; tool calling; information retrieval; prompt engineering; preregistration; cluster bootstrap.

\clearpage

