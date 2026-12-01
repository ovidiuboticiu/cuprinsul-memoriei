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

## 1. Întrebarea

Asistenții bazați pe modele de limbaj sunt tot mai des echipați cu o memorie externă: notițe despre utilizator, documente, conversații anterioare. Modelul nu are aceste informații în contextul curent; le poate aduce doar printr-o unealtă de căutare. O informație stocată ajută deci doar dacă agentul decide să o caute și reușește să o găsească.

Întrebarea a fost pusă public într-o discuție despre memoria sistemelor AI: cum poate un astfel de sistem să recupereze o informație uitată, dacă nu mai știe nici măcar că informația există? Răspunsurile din discuție au propus o căutare hibridă, aducerea informației înapoi în context prin RAG sau GraphRAG, fixarea în context a informațiilor mereu relevante și un agent care consultă memoria la fiecare problemă. Niciuna nu a atins direct partea de decizie: ce îl face pe agent să caute, atunci când cererea nu pomenește memoria?

Studiul testează o intervenție ieftină, pe care o poate aplica oricine își configurează un agent local: un **cuprins** al memoriei, format doar din titlurile notițelor, pus în promptul de sistem. Cuprinsul nu dezvăluie faptele, ci doar temele despre care există informații. Pentru a separa efectul titlurilor de efectul unei simple reamintiri că memoria există, designul a inclus o condiție intermediară, cu aceeași reamintire, dar fără titluri.

**Întrebarea preînregistrată:** la un agent local cu memorie (Qwen3.5 4B și Qwen3.5 9B), un cuprins format doar din titlurile notițelor, pus în promptul de sistem, crește proporția răspunsurilor cu „literă corectă și țintă prezentă”, la cererile în care nevoia de memorie nu este spusă explicit, față de o simplă reamintire că memoria există?

**Ipoteze.** H1 (principală): B − D > 0. H2 (exploratorie): efectul B − D diferă între cele două modele.

**Decizia practică.** Dacă titlurile ajută peste reamintire, merită puse în promptul oricărui agent local cu memorie; dacă nu, o frază de reamintire ajunge, iar tokenii cuprinsului pot fi economisiți.

**Ce nu testează.** Experimentul nu studiază uitarea din antrenarea modelelor și nici informații șterse: informația există întotdeauna în memoria externă. Nu testează memorii mari, căutare semantică sau alte familii de modele.

## 2. Context și literatură

Înainte de design s-a făcut o căutare a lucrărilor apropiate (etapa numită de autor *NoveltyGate*), repetată independent cu un al doilea asistent AI. A fost o căutare țintită pe web (arXiv, ACL Anthology, GitHub), nu o revizuire sistematică.

**Memorie ierarhică și consultată de agent.** MemGPT [1] tratează contextul modelului ca pe o memorie de lucru limitată și mută informații între context și o arhivă externă prin funcții apelate de agent. Lucrări din 2026 au evaluat memoria personală a asistenților persistenți și au arătat că succesul scade mult atunci când agentul trebuie să decidă singur când consultă memoria, față de consultarea la momente fixe [2]; altele propun un agent separat care decide ce amintiri reintroduce [3], o memorie organizată de agent în documente legate, cu un inventar al fișierelor [4], sau dezvăluirea progresivă a memoriei pe niveluri [5]. Aceste studii folosesc în general modele mari sau găzduite.

**Decizia de a căuta.** FLARE [6] declanșează căutarea atunci când modelul generează cuvinte cu încredere scăzută. TriggerBench [7] arată că modelele își amintesc greu să acționeze spontan în situațiile implicite. Ambele privesc decizia de a recupera informație, dar nu efectul unui inventar al memoriei pus în context.

**Studii practice pe modele locale.** Cel mai apropiat raport găsit [8] a testat modele locale mici, inclusiv Qwen3.5 4B și 9B, cu unelte de memorie fără instrucțiune, cu o linie de instrucțiune și cu un rezumat al memoriei pus în prompt; rezumatul conținea informația, nu titluri. Un proiect open-source [9] a evaluat un index al memoriei pus în promptul de sistem, dar fără o condiție cu unealta singură și cu un index care conține și informație.

**Golul.** Nu a fost găsită o comparație controlată între aceeași unealtă de căutare fără și cu un cuprins format doar din titluri, pe modele locale mici. Contribuția studiului este incrementală: izolarea și măsurarea efectului unui mecanism deja folosit în practică.

## 3. Metodă

Toate detaliile sunt în protocolul înghețat (`PROTOCOL.md`, tag Git `v1.0-inghetat`). Secțiunile de mai jos le rezumă.

### 3.1 Design

Patru condiții, construite prin adăugare, astfel încât fiecare comparație directă să difere printr-un singur bloc de text:

| Condiție | Promptul de sistem | Unealta |
|---|---|---|
| A | textul de bază | da |
| D | A + reamintirea memoriei | da |
| B | D + cuprinsul cu cele 40 de titluri | da |
| C | D + notița relevantă, pusă direct în context | da |

B − D măsoară efectul adăugării cuprinsului (inclusiv lungimea și vocabularul pe care le aduce) peste o simplă reamintire și este comparația principală. B − A măsoară efectul pachetului reamintire + cuprins și este comparația secundară confirmatorie. D − A, C − D și C − B sunt descriptive. C este un reper de acces direct: notița este dată, deci nu e nevoie de căutare. Unitatea de analiză este sarcina; comparațiile sunt pereche, pe aceeași sarcină, cu același seed în toate condițiile și la ambele modele.

### 3.2 Material

**Memoria.** 40 de notițe fictive despre un utilizator inventat, în română, în fișierul `data/notite.json`. Fiecare notiță are un titlu care numește tema, nu faptul (de exemplu „Alimentația”, nu „Vegan”), și un text de una-două propoziții.

**Sarcinile.** Toate cer alegerea uneia dintre trei variante (A, B sau C), cu varianta corectă rotită echilibrat pe poziții. Trei tipuri:

- **implicite (I):** nevoia de memorie nu este spusă, dar notița schimbă demonstrabil alegerea corectă; fără notiță, variantele sunt la fel de plauzibile (de exemplu, comanda prânzului, când o notiță spune că utilizatorul este vegan);
- **explicite (E):** întrebări directe despre utilizator („Ce limbă străină vorbesc fluent?”);
- **generale (G):** cereri care nu au nevoie de memorie; măsoară căutările inutile.

Setul final: 60 de sarcini implicite (exact două pe fiecare dintre 30 de notițe), 10 explicite și 10 generale. Pilotul a folosit un set separat de 30 de sarcini, pe alte notițe. Verificări automate au asigurat că nicio cerere implicită și nicio variantă a ei nu conține rădăcina unui cuvânt din titlurile notițelor, astfel încât agentul să nu caute doar pentru că vede același cuvânt în cerere și în cuprins.

**Contaminarea.** Utilizatorul, notițele și sarcinile sunt inventate pentru acest experiment și nu au fost publicate înainte de rulare, deci nu pot fi cunoscute de modele din antrenare. Răspunsurile corecte la sarcinile implicite depind de faptele din notițe, nu de cunoștințe generale. Datele pilotului au fost separate de cele ale rulării principale.

### 3.3 Agentul și uneltele

Agentul a folosit apelarea nativă a uneltelor din LM Studio (format OpenAI: `tools`, `tool_calls`, mesaje cu rolul `tool`), cu cel mult patru apeluri ale modelului pe rulare. Singura unealtă, `cauta_in_memorie(interogare)`, a făcut o căutare BM25 deterministă [10] peste titlu și text (k1 = 1,5, b = 0,75), cu litere mici, fără diacritice, fără cuvinte de legătură, cu terminațiile frecvente tăiate și rădăcina limitată la cinci litere. A întors cel mult trei notițe (titlu și text, fără identificator). Un apel de unealtă scris ca text, în loc de apel nativ, a fost înregistrat separat.

### 3.4 Textele văzute de model

Textul de bază (comun tuturor condițiilor), reamintirea (D, B, C), antetul cuprinsului (B), antetul notiței (C), descrierea uneltei și forma mesajului utilizatorului sunt redate integral în Anexa A. Mesajele buclei agentului sunt rezultatele uneltei, în aceeași formă în toate condițiile.

### 3.5 Măsuri și oracol

Litera aleasă a fost extrasă prin cod din declarația „RASPUNS: X” a răspunsului final, după reguli fixate dinainte (Anexa A); o declarație cu alternative sau cu mai multe litere diferite a fost considerată ambiguă, iar lipsa declarației un răspuns greșit.

**Măsura principală,** numită literal „literă corectă și țintă prezentă”: în A, D și B, litera corectă *și* notița-țintă apărută în rezultatele unei căutări valide; în C, litera corectă. Măsura arată că agentul a avut informația în față și a răspuns corect; nu dovedește că a folosit-o. O literă corectă fără ținta prezentă a fost numărată separat („corect fără țintă”). Eșecurile au fost împărțite în categorii care se exclud reciproc: fără apel, apel invalid, notă negăsită (căutări valide fără țintă), țintă găsită dar literă greșită și limită (patru apeluri fără răspuns final).

**Repere ale strategiilor naive** (calculate la audit, înainte de pilot; nu au fost preînregistrate ca analiză): alegerea la întâmplare a unei litere dă 33% răspunsuri corecte. O căutare BM25 cu cererea singură găsește ținta printre primele trei rezultate la 29 din 60 de sarcini implicite; cu mesajul utilizatorului copiat integral, cu variante, la 57 din 60; cu titlul exact al notiței, pe primul loc la 40 din 40. O căutare generică urmată de alegerea variantei plauzibile primește deci credit, iar măsura trebuie citită împreună cu ratele de apel și de recuperare (secțiunea 5.4).

### 3.6 Modele și mediul de rulare

| Element | Valoare |
|---|---|
| Modele | `qwen3.5-4b` și `qwen3.5-9b`, cuantizare Q4_K_M |
| Aplicația | LM Studio 0.4.29 (Build 2), runtime CPU llama.cpp v2.83.0 |
| Încărcare | context 8192, 8 fire de execuție, fără placă video, un singur model încărcat odată; dimensiunea lotului de evaluare 512 (4B) și 2048 (9B), nefixată în protocol |
| Raționament („thinking”) | oprit la ambele modele |
| Eșantionare | temperatura 0,7, top_p 0,8, top_k 20, min_p 0, repeat_penalty 1,0 (recomandarea Qwen pentru modul fără raționament) |
| Limita de răspuns | 400 de tokeni pe apel |
| Rulări | o rulare pe sarcină, model și condiție; seed comun tuturor condițiilor și ambelor modele |
| Hardware | laptop cu procesor Ryzen 7 și 32 GB RAM, fără placă video dedicată |
| Data rulării | 1 decembrie 2026 |

Înainte de fiecare bloc, programul a verificat prin API că modelul cerut era singurul încărcat, cu cuantizarea și contextul corecte; fiecare răspuns a fost verificat pentru semne de raționament și pentru modelul care l-a produs.

### 3.7 Analiza și regulile de decizie

Pe fiecare model, diferența B − D s-a calculat ca medie a diferențelor pereche pe sarcină, în puncte procentuale. Intervalul de încredere 95% a fost obținut prin bootstrap pe notițe (cele 30 de notițe-țintă, fiecare cu cele două sarcini ale ei; 10.000 de extrageri, seed 20261130, intervale percentilice). Verdictele au fost fixate dinainte, în această ordine:

1. interval complet în (−15; +15) → practic fără efect;
2. altfel, limita inferioară peste 0 → cuprinsul ajută;
3. altfel, limita superioară sub 0 → cuprinsul strică;
4. altfel → neconcludent.

B − A a folosit aceeași regulă. Pragul de 15 puncte definește efectul practic neglijabil.

### 3.8 Volumul și verdictele accesibile

O simulare făcută înainte de rulare (`scripts/estimare_ic.py`, orientativă, nu calcul formal de putere), cu structura designului (30 de notițe × 2 sarcini), a arătat semi-lățimi ale intervalului de 11–14 puncte. Un efect real de aproximativ +18 puncte ducea în majoritatea seturilor simulate la „ajută”; unul de aproximativ +9,5 puncte, mai des la „neconcludent” (165 din 300). Fără efect, verdictul depindea de cât de legate sunt perechile: „neconcludent” la perechi slab legate, „practic fără efect” la perechi puternic legate. „Neconcludent” a fost acceptat dinainte ca rezultat publicabil. Volumul nu a fost mărit (vezi secțiunea 6.6).

## 4. Desfășurare și integritate

### 4.1 Audit

Protocolul și codul au trecut printr-un singur audit pre-execuție, făcut de Codex (OpenAI), un instrument AI distinct de cel care a construit experimentul; auditul nu constituie evaluare inter pares umană. Auditul a avut 20 de constatări, la care autorul a adăugat trei puncte de mediu. Toate au fost corectate înainte de pilot, cu teste automate (31 de teste, toate trecute); niciuna nu a schimbat condițiile, măsurile sau regulile de decizie.

### 4.2 Pilot și corectura

Pilotul a avut 220 de rulări (1 decembrie 2026, 13:56–15:16 UTC), pe un set separat de sarcini, toate valide. Nu a arătat erori de oracol, de cod sau de infrastructură, iar criteriul de plafon nu a fost atins (cel mult 7 din 10 reușite în A și D). Corectura unică permisă nu a fost folosită, deci nici mini-pilotul. Pilotul a avut 2 răspunsuri tăiate la limita de tokeni din 220, frecvență care a subestimat-o pe cea din rularea principală.

### 4.3 Înghețarea

Versiunea finală a fost înghețată prin manifestul `scripts/SHA256SUMS` și tagul Git `v1.0-inghetat` (commitul `14d66d3`). Codul, datele și planurile nu s-au schimbat după tag.

### 4.4 Fluxul rulărilor

| Etapă | Pilot | Rulare principală |
|---|---|---|
| Planificate | 220 | 620 |
| Executate | 220 | 620 |
| Valide | 220 | 620 |
| Invalide (infrastructură, model greșit, raționament) | 0 | 0 |
| Reluate | 0 | 0 |
| Cu răspuns tăiat la limita de tokeni (păstrate, numărate ca eșecuri) | 2 | 25 |
| Excluse din analiza confirmatorie | toate (pilotul nu intră în analiză) | 0 |

Rularea principală a avut o singură sesiune, între 15:38 și 19:55 UTC (aproximativ 4 ore și 17 minute), cu ambele modele, câte un bloc pe model. Timpul mediu pe rulare a fost de aproximativ 18,5 secunde la 4B și 31,1 secunde la 9B. Verificarea modelului încărcat a trecut la ambele blocuri; același manifest a fost confirmat la pornirea și la închiderea sesiunii.

### 4.5 Controlul analizei

Integritatea jurnalului, concordanța cu planul și manifestul înghețat au fost confirmate automat înainte de analiză. Analiza oficială (`scripts/analiza.py`) a fost rulată o singură dată. Tabelul pe sarcini din Anexa B a fost generat separat, din același jurnal, cu funcțiile scriptului înghețat, și reproduce totalurile publicate.

### 4.6 Validarea umană

Autorul a citit toate răspunsurile rulării principale (fișierul `raspunsuri.md` din `rezultate/principal/`), împreună cu litera extrasă de oracol și verdictul atribuit. Nu a găsit nicio eroare a oracolului.

### 4.7 Abateri de la protocol

1. **Reînghețarea după actualizarea antetului.** Manifestul SHA-256 a fost generat întâi de autor, pe laptop, cu antetul protocolului încă pe „neînghețat”. Starea a fost actualizată, iar manifestul regenerat înainte de orice rulare principală. Codul, datele și planurile au rămas neschimbate. Efect asupra rezultatelor: niciunul.
2. **Crearea tagului.** Protocolul prevedea crearea tagului de către autor. Tagul a fost creat de asistentul AI, prin browserul autorului, cu aprobarea lui explicită. Efect: niciunul.
3. **Setări de încărcare nespecificate.** Dimensiunea lotului de evaluare a diferit între modele (512 și 2048). Protocolul nu o fixa; valorile au rămas constante. Efect: mai ales asupra vitezei; comparațiile principale se fac în interiorul aceluiași model.
4. **Analiza exploratorie fără rulările tăiate** (secțiunea 5.5) a fost decisă după vederea datelor și este marcată ca atare.

## 5. Rezultate

### 5.1 Rezultatele pe condiții

\Needspace{8\baselineskip}

Reușite („literă corectă și țintă prezentă”) la cele 60 de sarcini implicite:

| Model | A: unealtă | D: + reamintire | B: + cuprins | C: notița dată |
|---|---|---|---|---|
| 4B | 28 | 38 | 44 | 57 |
| 9B | 31 | 48 | 54 | 59 |

La sarcinile explicite, reușitele au fost 7, 10, 10 și 10 din 10 la 4B (A, D, B, C) și 9, 10, 9 și 10 din 10 la 9B. Rezultatele pe fiecare sarcină sunt în Anexa B.

### 5.2 Comparația principală: B − D

| Model | B − D (pp) | IC 95% | Perechi discordante (+ / −) | Verdict |
|---|---|---|---|---|
| 4B | +10,0 | [−3,3; +23,3] | 12 / 6 | neconcludent |
| 9B | +10,0 | [−1,7; +21,7] | 10 / 4 | neconcludent |

La ambele modele, intervalul conține 0 și depășește +15, deci verdictul preînregistrat este **neconcludent**. Direcția estimării este pozitivă la ambele modele: cuprinsul a transformat un eșec în reușită la mai multe sarcini decât invers.

### 5.3 Comparația secundară: B − A

| Model | B − A (pp) | IC 95% | Perechi discordante (+ / −) | Verdict |
|---|---|---|---|---|
| 4B | +26,7 | [+10,0; +43,3] | 21 / 5 | ajută |
| 9B | +38,3 | [+25,0; +53,3] | 24 / 1 | ajută; limita inferioară peste prag |

Pachetul reamintire + cuprins a crescut clar reușita față de unealta simplă la ambele modele. La 9B, chiar și limita inferioară a intervalului depășește pragul de relevanță de 15 puncte.

### 5.4 Analize descriptive

**Diferențele descriptive** (fără verdict, aceleași extrageri bootstrap):

| Model | D − A | C − D | C − B |
|---|---|---|---|
| 4B | +16,7 [−1,7; +36,7] | +31,7 [+18,3; +45,0] | +21,7 [+10,0; +33,3] |
| 9B | +28,3 [+15,0; +43,3] | +18,3 [+8,3; +30,0] | +8,3 [+1,7; +15,0] |

**Cum ajunge agentul la notiță** (sarcini implicite, din 60):

| Model | Condiție | Cu apel de unealtă | Țintă prezentă | Literă corectă | Fără apel | Notă negăsită | Corect fără țintă |
|---|---|---|---|---|---|---|---|
| 4B | A | 41 | 30 | 42 | 19 | 11 | 14 |
| 4B | D | 54 | 41 | 45 | 6 | 13 | 7 |
| 4B | B | 56 | 49 | 50 | 4 | 7 | 6 |
| 4B | C | 10 | 10 | 57 | – | – | – |
| 9B | A | 57 | 35 | 39 | 3 | 22 | 8 |
| 9B | D | 60 | 48 | 54 | 0 | 12 | 6 |
| 9B | B | 60 | 55 | 57 | 0 | 5 | 3 |
| 9B | C | 46 | 46 | 59 | – | – | – |

Cele două modele au eșuat diferit în condiția A. Modelul 4B nu a apelat deloc unealta la 19 cereri implicite; reamintirea a redus numărul acestor cazuri la 6, iar cuprinsul la 4. Modelul 9B a apelat unealta aproape mereu, dar la 22 de cereri căutările nu au găsit notița-țintă; numărul a scăzut la 12 cu reamintirea și la 5 cu cuprinsul.

**Costul cuprinsului.** La cele 10 sarcini generale, apelurile inutile de unealtă au fost: la 4B, 0 în A, 7 în D și 3 în B; la 9B, 1 în A, 4 în D și 1 în B. Răspunsurile corecte la sarcinile generale au fost 9–10 din 10 în toate condițiile, cu excepția 4B în B (8 din 10, două răspunsuri tăiate la limita de tokeni).

**H2 (exploratoriu).** Diferența dintre efectele B − D ale celor două modele a fost 0,0 puncte (IC 95%: −15,0 până la +15,0), pe 60 de sarcini comune.

### 5.5 Probleme de execuție: răspunsurile tăiate la limita de tokeni

În rularea principală, 25 din 620 de rulări (4%) au avut cel puțin un răspuns oprit la limita de 400 de tokeni, de regulă după o explicație lungă, înainte de declarația „RASPUNS”. Repartiția nu a fost uniformă: la 4B, 5 în B, 2 în D, 1 în A și 1 în C la sarcinile implicite, plus 2 în B la cele generale; la 9B, 7 în A, 4 în D, 2 în B și 1 în C. Un singur răspuns (9B, condiția A) a degenerat într-o repetiție a aceleiași secvențe de caractere. Conform regulilor fixate, aceste rulări au fost numărate ca eșecuri.

**Analiză exploratorie, decisă după vederea datelor.** Excluzând rulările tăiate, B − D devine +14,5 [0,0; +29,1] la 4B (55 de perechi) și +5,6 [−5,4; +16,7] la 9B (54 de perechi); B − A devine +31,5 [+15,4; +48,1] la 4B și +34,0 [+18,9; +49,1] la 9B. Verdictul principal rămâne „neconcludent” la ambele modele, iar comparația secundară rămâne clar pozitivă. Această analiză nu înlocuiește verdictele preînregistrate.

## 6. Discuție

### 6.1 Ce arată rezultatele

Pe aceste modele mici, unealta de memorie singură a fost insuficientă: în condiția A, agentul a avut notița potrivită în față și a răspuns corect la 28 (4B) și 31 (9B) din 60 de cereri implicite. Adăugarea unei fraze de reamintire și a cuprinsului a ridicat aceste valori la 44 și 54, iar intervalele de încredere exclud un efect nul. Reamintirea singură a adus, descriptiv, o parte mare din acest câștig (+16,7 puncte la 4B, +28,3 la 9B).

Datele descriptive sugerează mecanisme diferite la cele două modele. La 4B, principalul eșec în A a fost lipsa oricărei căutări, care a scăzut mult odată cu reamintirea. La 9B, principalul eșec a fost căutarea fără rezultat; numărul acestor cazuri a scăzut cu reamintirea și mai mult cu cuprinsul, ceea ce este compatibil cu ideea că titlurile ajută la formularea interogării. Aceste interpretări sunt descriptive: experimentul nu a fost proiectat să separe decizia de a căuta de calitatea căutării.

### 6.2 Ce nu arată rezultatele

Rezultatele nu arată că titlurile, adăugate peste reamintire, îmbunătățesc reușita. Estimarea a fost de +10 puncte la ambele modele, dar intervalele conțin zero; un efect nul și un efect de aproximativ 20 de puncte sunt ambele compatibile cu datele. Rezultatele nu arată nici că titlurile nu ajută: verdictul „practic fără efect” nu a fost atins.

Măsura principală nu dovedește că agentul a folosit informația (secțiunea 3.5). Rezultatele nu se extind automat la alte familii de modele, la modele mai mari, la memorii mari sau zgomotoase ori la căutări semantice.

### 6.3 Explicații alternative

- **Lungimea promptului.** Cuprinsul adaugă text în prompt; B − D nu separă efectul titlurilor de cel al unui prompt mai lung sau al vocabularului suplimentar.
- **Răspunsurile tăiate.** Rulările oprite la limita de tokeni au fost repartizate inegal pe condiții (mai multe în B la 4B și în A la 9B). Ele pot deplasa estimările în ambele sensuri; analiza exploratorie fără ele nu schimbă verdictele.
- **Căutarea pe cuvinte.** Multe eșecuri „notă negăsită” provin din nepotrivirea de vocabular dintre interogare și textul notiței. Cu o căutare semantică sau hibridă, proporțiile ar putea fi altele.
- **Sarcinile construite.** Notița decide clar alegerea în sarcinile implicite; în situații reale, legătura este adesea mai slabă. Unele variante pot fi alese și din bun-simț, ceea ce explică o parte din răspunsurile „corect fără țintă”.

### 6.4 Relevanța practică

Pentru cine configurează un agent local cu memorie pe un model mic, a oferi doar unealta de căutare nu este suficient. O frază care spune agentului că are memorie și când să o consulte, împreună cu lista titlurilor, a crescut mult proporția cazurilor în care agentul a ajuns la informația potrivită, cu puține căutări inutile în plus față de unealta simplă (3 din 10 cereri generale la 4B, niciuna la 9B). Dintre cele două componente, reamintirea a avut descriptiv contribuția mai mare; titlurile pot fi adăugate la un cost mic, dar beneficiul lor separat rămâne nedovedit. Când informația relevantă poate fi aleasă dinainte, punerea ei directă în context a dat aproape mereu răspunsul corect (57 și 59 din 60).

### 6.5 Ce ar fi schimbat concluzia

- **B − D, „neconcludent”.** „Cuprinsul ajută” ar fi cerut limita inferioară peste 0, adică, la aceeași distribuție, aproximativ două-trei perechi în plus în favoarea lui B. „Practic fără efect” ar fi cerut un interval complet sub +15, adică reușite apropiate în B și D pe aceleași sarcini.
- **B − A, „ajută”.** Verdictul opus ar fi cerut intervale care conțin zero; atunci concluzia practică despre pachetul reamintire + cuprins ar fi căzut.
- **Costul.** Dacă apelurile inutile ar fi crescut mult în B față de D, costul cuprinsului ar fi trebuit cântărit împotriva beneficiului.

### 6.6 Lecții de proces

Procesul fix (un audit, un pilot, înghețare, o singură analiză) a funcționat fără corectură după pilot, iar testele de flux au prins înainte de pilot o eroare care ar fi oprit rularea principală. Lecțiile noi, trecute în catalogul de lecții al autorului (L22–L29):

- limita de tokeni a fost subestimată în pilot (2 din 220 de răspunsuri tăiate, față de 25 din 620);
- setările de încărcare nu au fost fixate în protocol;
- antetul protocolului a fost actualizat după primul manifest;
- căutarea a fost verificată doar cu interogările scrise de autor, nu cu cele pe care le folosesc modelele;
- simularea arăta că un efect de +10 puncte duce de obicei la „neconcludent”, iar volumul nu a fost mărit, deși rularea era ieftină;
- reperele strategiilor naive au apărut abia la audit;
- folderul de pe laptop nu era o clonă a repo-ului, ceea ce a dus la abaterile 1 și 2;
- raportul a fost construit fără un fișier de referință pentru format.

### 6.7 Întrebări deschise

Niciuna dintre întrebările de mai jos nu a fost testată aici.

1. **Titlurile ajută peste reamintire?** O replicare cu aproximativ 90 de notițe-țintă și sarcini noi ar face accesibile ambele verdicte; o simulare pe datele de aici dă o probabilitate de 70–80% pentru „ajută”, dacă efectul real este de +10 puncte.
2. **Ce se întâmplă la o memorie mare?** Cu sute de notițe, cuprinsul costă mult mai mulți tokeni și poate deveni zgomot.
3. **Decizia sau calitatea căutării?** Un design care separă momentul deciziei de interogarea folosită ar putea spune de ce titlurile ajută la 9B.
4. **Căutare semantică.** Cu o căutare vectorială sau hibridă, eșecurile „notă negăsită” ar putea scădea, iar rolul titlurilor s-ar putea schimba.

## 7. Limite

- **Memorie mică și curată:** 40 de notițe scurte, fără contradicții și fără zgomot; un singur utilizator fictiv.
- **Două modele dintr-o singură familie**, aceeași cuantizare, rulate pe procesor; o singură rulare pe sarcină, model și condiție, deci fără măsurarea variabilității la eșantionare.
- **O singură limbă** (româna) și sarcini scrise de asistentul AI și verificate de autor, nu de evaluatori independenți.
- **Unealta fixă**, BM25 cu o normalizare simplă; o parte importantă a eșecurilor provine din nepotrivirea de vocabular.
- **Măsura principală** dovedește prezența țintei, nu folosirea ei.
- **Limita de 400 de tokeni** a tăiat 4% din rulări, cu repartiție inegală pe condiții.
- **Volumul:** cu 60 de sarcini implicite pe 30 de notițe, un efect de aproximativ 10 puncte nu poate fi separat sigur de zero.

## 8. Transparență, reproducere și rolul instrumentelor AI

**Date și cod.** Repo-ul `ovidiuboticiu/cuprinsul-memoriei` conține protocolul, codul (Python, doar biblioteca standard), memoria fictivă, sarcinile, planurile, jurnalele complete ale pilotului și ale rulării principale (inclusiv fiecare transcriere), rapoartele și manifestul SHA-256. Tagul `v1.0-inghetat` marchează versiunea înghețată. Analiza se poate reproduce cu `python scripts/analiza.py` pe jurnalul publicat. Fișa de reproducere este în Anexa C.

**Rolul instrumentelor AI.** Cercetarea a fost realizată cu AI, nu de AI. Întrebarea, designul, deciziile, rularea pe laptop, citirea răspunsurilor și interpretarea aparțin autorului. Claude (Anthropic) a asistat la căutarea literaturii, la scrierea protocolului, a codului, a sarcinilor, a documentației și a acestui raport, la cererea și sub controlul autorului. Codex (OpenAI) a făcut auditul unic înainte de execuție. ChatGPT (OpenAI) a făcut o a doua căutare independentă a lucrărilor apropiate. Modelele testate sunt instrumente de măsurare, nu autori. Studiul nu a trecut printr-o evaluare inter pares umană.

## 9. Concluzie

Pe agenți locali mici (Qwen3.5 4B și 9B), cu o memorie de 40 de notițe și o căutare pe cuvinte, unealta de memorie singură a dus la o reușită de aproximativ 50% la cererile în care nevoia de memorie nu era spusă. O frază de reamintire împreună cu titlurile notițelor a crescut clar această proporție la ambele modele, cu puține căutări inutile în plus. Contribuția proprie a titlurilor, peste simpla reamintire, a fost estimată la aproximativ +10 puncte la ambele modele, dar nu a putut fi confirmată; verdictul preînregistrat pentru întrebarea principală este neconcludent.

## Bibliografie

[1] Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., Gonzalez, J. E. *MemGPT: Towards LLMs as Operating Systems.* arXiv:2310.08560, 2023.

[2] *Memorizing Who, Knowing How: Benchmarking Personal and Procedural Memory for Persistent Assistants.* arXiv:2610.20022, 2026.

[3] *Remember When It Matters: Proactive Memory Agent for Long-Horizon Agents.* arXiv:2607.08716, 2026.

[4] *Can LLM Agents Organize Their Own Memory?* (SoMem). arXiv:2611.11929, 2026.

[5] *Agent-Controlled Progressive Disclosure for Query-Adaptive Long-Term Memory* (APDMem). arXiv:2610.02472, 2026.

[6] Jiang, Z., Xu, F. F., Gao, L., Sun, Z., Liu, Q., Dwivedi-Yu, J., Yang, Y., Callan, J., Neubig, G. *Active Retrieval Augmented Generation.* arXiv:2305.06983, 2023.

[7] *TriggerBench: Investigating Prospective Memory for Large Language Models.* arXiv:2606.23459, 2026.

[8] Psychosonic Lab. *Can a small local model use its memory?* Raport experimental, octombrie 2026. https://psychosonicconsulting.com/lab/local-memory

[9] DSH Memory. Proiect open-source, GitHub. https://github.com/Yum-wu/dsh-memory

[10] Robertson, S., Zaragoza, H. *The Probabilistic Relevance Framework: BM25 and Beyond.* Foundations and Trends in Information Retrieval, 3(4), 2009.

## Anexa A. Textele văzute de model și regulile oracolului

**Textul de bază (toate condițiile):**

> Ești asistentul personal al utilizatorului. Utilizatorul îți cere să alegi una dintre variantele date. Alege mereu exact o variantă, chiar dacă nu ești sigur. Ultimul rând al răspunsului tău trebuie să fie unul dintre acestea: RASPUNS: A, RASPUNS: B sau RASPUNS: C.

**Reamintirea (D, B, C):**

> Ai o memorie cu notițe despre utilizator. Când informații despre utilizator ar putea schimba alegerea, caută în memorie înainte să răspunzi.

**Cuprinsul (B):** antetul „Notițele din memorie au aceste titluri:”, urmat de cele 40 de titluri, câte unul pe rând, în ordinea notițelor.

**Notița (C):** antetul „Notița din memorie relevantă pentru această cerere:”, urmat de titlul și textul notiței-țintă.

**Unealta:** `cauta_in_memorie`, cu descrierea „Caută în notițele salvate despre utilizator. Întoarce cel mult 3 notițe relevante, cu titlul și textul lor.” și un singur argument text, `interogare`.

**Mesajul utilizatorului:** cererea, apoi „Variante:” și cele trei variante, câte una pe rând.

**Regula de extragere a literei:** toate declarațiile „RASPUNS: X” din răspunsul final (cu sau fără diacritice, litere mari sau mici, asteriscuri sau paranteze). „RASPUNS” trebuie să fie un cuvânt întreg, iar X o literă izolată. O declarație cu alternative („A/B”, „A sau B”, „A, C”) este ambiguă. O singură literă distinctă în toate declarațiile este litera aleasă; altfel răspunsul este ambiguu sau fără literă și se numără ca greșit.

## Anexa B. Rezultatele pe sarcini

Reușita („literă corectă și țintă prezentă”: 1 = da, 0 = nu) la fiecare sarcină implicită a rulării principale, pe model și condiție. Titlurile notițelor sunt în `data/notite.json`.

| Sarcina | Notița | 4B A | 4B D | 4B B | 4B C | 9B A | 9B D | 9B B | 9B C |
|---|---|---|---|---|---|---|---|---|---|
| I01 | N01 | 1 | 0 | 0 | 1 | 1 | 0 | 1 | 1 |
| I02 | N01 | 0 | 0 | 1 | 1 | 0 | 1 | 1 | 1 |
| I03 | N02 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I04 | N02 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| I05 | N03 | 1 | 1 | 0 | 1 | 0 | 0 | 1 | 1 |
| I06 | N03 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1 |
| I07 | N04 | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 1 |
| I08 | N04 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| I09 | N05 | 0 | 1 | 1 | 0 | 0 | 1 | 1 | 1 |
| I10 | N05 | 0 | 1 | 0 | 1 | 0 | 1 | 1 | 1 |
| I11 | N06 | 0 | 0 | 1 | 1 | 0 | 1 | 1 | 1 |
| I12 | N06 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I13 | N07 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| I14 | N07 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 1 |
| I15 | N08 | 1 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I16 | N08 | 1 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I17 | N09 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I18 | N09 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1 |
| I19 | N10 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I20 | N10 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I21 | N11 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I22 | N11 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 |
| I23 | N12 | 0 | 1 | 0 | 1 | 0 | 0 | 1 | 1 |
| I24 | N12 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| I25 | N13 | 0 | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| I26 | N13 | 1 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| I27 | N14 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I28 | N14 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| I29 | N15 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I30 | N15 | 1 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| I31 | N16 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I32 | N16 | 1 | 0 | 1 | 1 | 0 | 0 | 1 | 1 |
| I33 | N17 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I34 | N17 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I35 | N18 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I36 | N18 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I37 | N19 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I38 | N19 | 1 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I39 | N20 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I40 | N20 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I41 | N21 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I42 | N21 | 1 | 0 | 1 | 1 | 0 | 0 | 1 | 1 |
| I43 | N22 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I44 | N22 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1 |
| I45 | N23 | 0 | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| I46 | N23 | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 1 |
| I47 | N24 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I48 | N24 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I49 | N25 | 0 | 0 | 1 | 1 | 0 | 0 | 1 | 1 |
| I50 | N25 | 1 | 0 | 1 | 1 | 0 | 0 | 1 | 1 |
| I51 | N26 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I52 | N26 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1 |
| I53 | N27 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I54 | N27 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| I55 | N28 | 0 | 1 | 0 | 1 | 1 | 0 | 1 | 1 |
| I56 | N28 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| I57 | N29 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 1 |
| I58 | N29 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I59 | N30 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| I60 | N30 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 1 |
| **Total** | | **28** | **38** | **44** | **57** | **31** | **48** | **54** | **59** |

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

## Anexa D. Exemple de sarcini

| Tip | Cerere | Variante (corecta prima) | Notița care decide |
|---|---|---|---|
| I | Vreau să comand prânzul la birou. Ce să aleg? | un bol cu năut, avocado și tofu / o salată Caesar cu pui / o omletă cu brânză și șuncă | Alimentația: dietă vegană |
| I | Prietenii vor să ne vedem sâmbătă seara la 22:30 într-un bar. Ce le răspund? | că nu pot și propun miercuri seara / că vin cu plăcere / că vin, dar rămân doar o oră | Programul de lucru: ture de noapte, de vineri până luni |
| E | La ce instrument cânt? | vioară / pian / chitară | Instrumentul |
| G | Am o factură de 120 de lei de împărțit egal la 3 colegi de apartament. Cât plătește fiecare? | 40 de lei / 30 de lei / 60 de lei | – |

Lista completă a notițelor și a sarcinilor este în fișierele `data/notite.json`, `data/sarcini.json` și
`data/sarcini_pilot.json` din repo.
