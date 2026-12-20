---
title: "Caută un agent AI local în memoria lui dacă îi pui în prompt lista notițelor?"
subtitle: "Un experiment preînregistrat cu Qwen3.5 4B și 9B, pe un laptop fără placă video"
author: "Ovidiu Boticiu"
date: "1 decembrie 2026"
lang: ro-RO
---

\Needspace{6\baselineskip}

## Rezumat

**Obiectiv.** Mulți asistenți AI au o memorie separată, cu notițe despre utilizator, pe care o pot consulta printr-o căutare. O notiță ajută însă doar dacă asistentul se gândește s-o caute și o găsește. Studiul a verificat dacă un asistent local mic ajunge mai des la informația potrivită atunci când în instrucțiunile lui inițiale apare lista titlurilor notițelor.

**Metodă.** Două modele locale, Qwen3.5 de 4 și de 9 miliarde de parametri, rulate pe un laptop fără placă video, au avut o memorie de 40 de notițe fictive în română și o unealtă de căutare pe cuvinte. Au primit 60 de cereri în care memoria nu era pomenită, dar o notiță decidea răspunsul corect, în patru variante de instrucțiuni: doar unealta; unealta și o scurtă reamintire a memoriei; aceeași reamintire plus lista titlurilor; notița potrivită dată direct. În primele trei variante, reușita a cerut ca o căutare să aducă notița potrivită, iar agentul să aleagă răspunsul corect dintre trei variante; când notița a fost dată direct, a contat doar răspunsul corect. Regulile de interpretare au fost fixate înainte de rulare.

**Rezultate.** Doar cu unealta, agentul a reușit la 47% (modelul mic) și 52% (modelul mare) din cereri; cu reamintirea, la 63% și 80%; cu reamintirea și lista titlurilor, la 73% și 90%; cu notița dată direct, la 95% și 98%. Reamintirea și lista, împreună, au adus față de unealta singură +26,7 puncte procentuale la modelul mic (IC 95% [+10,0; +43,3]) și +38,3 la cel mare ([+25,0; +53,3]): verdict **ajută**. Lista peste simpla reamintire a adus +10,0 puncte la ambele modele, dar intervalele au cuprins și zero ([−3,3; +23,3] și [−1,7; +21,7]): verdict **neconcludent**. Doar cu unealta, modelul mic adesea nu căuta deloc, iar cel mare căuta, dar nu găsea mereu notița. Lista a adăugat circa 211 tokeni (fragmente de text procesate de model) la instrucțiunile inițiale. Cu reamintirea și lista, modelul mic a căutat inutil în 3 din 10 cereri fără legătură cu memoria, față de 7 cu reamintirea singură și 0 cu unealta singură.

**Concluzie.** Într-o situație asemănătoare (model local mic, memorie mică, căutare pe cuvinte), dacă agentul are doar unealta de căutare, merită încercată o scurtă reamintire a memoriei împreună cu lista titlurilor notițelor: în experiment, a crescut la ambele modele proporția cererilor în care agentul a găsit notița potrivită și a ales răspunsul corect. Dacă folosești deja reamintirea, nu se știe încă dacă adăugarea listei ajută. Merită urmărit și cât de des caută agentul fără rost. Rezultatele nu se extind la memorii mari, la căutare semantică sau la alte familii de modele.

**Cuvinte-cheie:** agenți cu memorie; modele de limbaj locale; apelarea uneltelor; recuperarea informației; inginerie a prompturilor; preînregistrare; bootstrap pe grupuri.

\clearpage

\Needspace{6\baselineskip}

## Abstract

**Background.** Many AI assistants keep a separate memory of notes about the user, which they can consult through a search tool. A note only helps if the assistant decides to look for it and finds it.

**Question.** Does a small local assistant reach the right information more often when its initial instructions list the titles of its notes?

**Design.** Two local models, Qwen3.5 with 4 and 9 billion parameters, ran on a laptop without a dedicated graphics card, with a memory of 40 fictional Romanian notes and a keyword search tool. They received 60 requests that did not mention memory, although one note determined the correct answer, under four instruction variants: the tool alone; the tool plus a short reminder of the memory; the same reminder plus the list of titles; and the relevant note given directly. In the first three conditions, a search had to return the note and the agent had to pick the correct one of three answers; with the note supplied, only the answer counted. The protocol was audited by a separate AI tool (not human peer review), piloted and frozen before the main run.

**Results.** With the tool alone, the agent succeeded on 47% (smaller model) and 52% (larger model) of requests; with the reminder, 63% and 80%; with the reminder and titles, 73% and 90%; with the note given directly, 95% and 98%. The reminder and titles together improved on the tool alone by +26.7 percentage points for the smaller model (95% CI +10.0 to +43.3) and +38.3 for the larger one (+25.0 to +53.3): verdict **helps**. The titles over the reminder alone added +10.0 points for both models, but the intervals included zero (−3.3 to +23.3 and −1.7 to +21.7): verdict **inconclusive**. With the tool alone, the smaller model often did not search at all; the larger one searched but did not always find the note. The titles added about 211 tokens to the initial prompt. With both, the smaller model searched needlessly on 3 of 10 unrelated requests (7 with the reminder alone, 0 with the tool alone).

**Conclusion.** In a similar setup (small local model, small memory, keyword search), if your agent has only a search tool, it is worth trying a short memory reminder together with the list of note titles: in this experiment, both models more often retrieved the right note and chose the correct answer. If you already use a reminder, it remains unclear whether adding the titles helps. Also track unnecessary searches. The results do not extend to large memories, semantic search or other model families.

**Keywords:** memory-augmented agents; local language models; tool calling; information retrieval; prompt engineering; preregistration; cluster bootstrap.

\clearpage

## 1. Introducere

Asistenții bazați pe modele de limbaj sunt tot mai des echipați cu o memorie externă: notițe despre utilizator, documente, conversații anterioare. Modelul nu are aceste informații în contextul curent; le poate aduce doar printr-o unealtă de căutare. O informație stocată ajută deci doar dacă agentul decide să o caute și reușește să o găsească.

Întrebarea a fost pusă public într-o discuție despre memoria sistemelor AI: cum poate un astfel de sistem să recupereze o informație uitată, dacă nu mai știe nici măcar că informația există? Răspunsurile din discuție au propus o căutare hibridă, aducerea informației înapoi în context prin RAG sau GraphRAG, fixarea în context a informațiilor mereu relevante și un agent care consultă memoria la fiecare problemă. Niciuna nu a atins direct partea de decizie: ce îl face pe agent să caute, atunci când cererea nu pomenește memoria?

Studiul testează o intervenție ieftină, pe care o poate aplica oricine își configurează un agent local: un **cuprins** al memoriei, format doar din titlurile notițelor, pus în promptul de sistem. Cuprinsul nu dezvăluie faptele, ci doar temele despre care există informații. Pentru a separa efectul titlurilor de efectul unei simple reamintiri că memoria există, designul a inclus o condiție intermediară, cu aceeași reamintire, dar fără titluri.

## 2. Întrebarea

**Întrebarea preînregistrată:** la un agent local cu memorie (Qwen3.5 4B și Qwen3.5 9B), un cuprins format doar din titlurile notițelor, pus în promptul de sistem, crește proporția răspunsurilor cu „literă corectă și țintă prezentă”, la cererile în care nevoia de memorie nu este spusă explicit, față de o simplă reamintire că memoria există?

**Ipoteze.** H1 (principală): B − D > 0. H2 (exploratorie): efectul B − D diferă între cele două modele.

**Decizia practică.** Dacă titlurile ajută peste reamintire, merită luate în calcul în promptul unui agent local cu memorie asemănător; dacă practic nu ajută, o frază de reamintire ar putea fi suficientă, iar tokenii cuprinsului pot fi economisiți. Un rezultat neconcludent nu susține niciuna dintre cele două concluzii.

**Ce nu testează.** Experimentul nu studiază uitarea din antrenarea modelelor și nici informații șterse: informația există întotdeauna în memoria externă. Nu testează memorii mari, căutare semantică sau alte familii de modele.

## 3. Context și literatură

Înainte de design s-a făcut o căutare a lucrărilor apropiate (etapa numită de autor *NoveltyGate*), repetată independent cu un al doilea asistent AI. A fost o căutare țintită pe web (arXiv, ACL Anthology, GitHub), nu o revizuire sistematică.

**Memorie ierarhică și consultată de agent.** MemGPT [1] tratează contextul modelului ca pe o memorie de lucru limitată și mută informații între context și o arhivă externă prin funcții apelate de agent. Lucrări din 2026 au evaluat memoria personală a asistenților persistenți și au arătat că succesul scade mult atunci când agentul trebuie să decidă singur când consultă memoria, față de consultarea la momente fixe [2]; altele propun un agent separat care decide ce amintiri reintroduce [3], o memorie organizată de agent în documente legate, cu un inventar al fișierelor [4], sau dezvăluirea progresivă a memoriei pe niveluri [5]. Aceste studii folosesc în general modele mari sau găzduite.

**Decizia de a căuta.** FLARE [6] declanșează căutarea atunci când modelul generează cuvinte cu încredere scăzută. TriggerBench [7] arată că modelele își amintesc greu să acționeze spontan în situațiile implicite. Ambele privesc decizia de a recupera informație, dar nu efectul unui inventar al memoriei pus în context.

**Studii practice pe modele locale.** Cel mai apropiat raport găsit [8] a testat modele locale mici, inclusiv Qwen3.5 4B și 9B, cu unelte de memorie fără instrucțiune, cu o linie de instrucțiune și cu un rezumat al memoriei pus în prompt; rezumatul conținea informația, nu titluri. Un proiect open-source [9] a evaluat un index al memoriei pus în promptul de sistem, dar fără o condiție cu unealta singură și cu un index care conține și informație.

**Golul.** Nu a fost găsită o comparație controlată între aceeași unealtă de căutare fără și cu un cuprins format doar din titluri, pe modele locale mici. Contribuția studiului este incrementală: izolarea și măsurarea efectului unui mecanism deja folosit în practică.

## 4. Metodă

Toate detaliile sunt în protocolul înghețat (`PROTOCOL.md`, tag Git `v1.0-inghetat`). Secțiunile de mai jos le rezumă.

### 4.1 Design

Patru condiții, construite prin adăugare, astfel încât fiecare comparație directă să difere printr-un singur bloc de text:

| Condiție | Promptul de sistem | Unealta |
|---|---|---|
| A | textul de bază | da |
| D | A + reamintirea memoriei | da |
| B | D + cuprinsul cu cele 40 de titluri | da |
| C | D + notița relevantă, pusă direct în context | da |

B − D măsoară efectul adăugării cuprinsului (inclusiv lungimea și vocabularul pe care le aduce) peste o simplă reamintire și este comparația principală. B − A măsoară efectul pachetului reamintire + cuprins și este comparația secundară confirmatorie. D − A, C − D și C − B sunt descriptive. C este un reper de acces direct: notița este dată, deci nu e nevoie de căutare. Unitatea de analiză este sarcina; comparațiile sunt pereche, pe aceeași sarcină, cu același seed în toate condițiile și la ambele modele.

### 4.2 Material

**Memoria.** 40 de notițe fictive despre un utilizator inventat, în română, în fișierul `data/notite.json`. Fiecare notiță are un titlu care numește tema, nu faptul (de exemplu „Alimentația”, nu „Vegan”), și un text de una-două propoziții.

**Sarcinile.** Toate cer alegerea uneia dintre trei variante (A, B sau C), cu varianta corectă rotită echilibrat pe poziții. Trei tipuri:

- **implicite (I):** cererea nu cere consultarea memoriei, dar notița schimbă alegerea corectă; variantele au fost construite să fie plauzibile fără notiță, însă echivalența lor nu a fost verificată independent, iar evidența nevoii unei informații personale diferă de la o sarcină la alta (de exemplu, I44 cere luna propriei zile de naștere) (de exemplu, comanda prânzului, când o notiță spune că utilizatorul este vegan);
- **explicite (E):** întrebări directe despre utilizator („Ce limbă străină vorbesc fluent?”);
- **generale (G):** cereri care nu au nevoie de memorie; măsoară căutările inutile.

Setul final: 60 de sarcini implicite (exact două pe fiecare dintre 30 de notițe), 10 explicite și 10 generale. Pilotul a folosit un set separat de 30 de sarcini, cu notițe-țintă implicite diferite (N31–N40); aceleași notițe au servit însă la sarcinile explicite ale setului final, iar unele sarcini explicite ale pilotului au folosit notițe-țintă ale setului final. Pilotul nu estimează deci direct reușita din rularea principală. Verificări automate au asigurat că nicio cerere implicită și nicio variantă a ei nu conține rădăcina unui cuvânt din titlurile notițelor, astfel încât agentul să nu caute doar pentru că vede același cuvânt în cerere și în cuprins.

**Contaminarea.** Utilizatorul, notițele și sarcinile sunt inventate pentru acest experiment și nu au fost publicate înainte de rulare, deci nu pot fi cunoscute de modele din antrenare. Răspunsurile corecte la sarcinile implicite depind de faptele din notițe, nu de cunoștințe generale. Datele pilotului au fost separate de cele ale rulării principale.

### 4.3 Agentul și uneltele

Agentul a folosit apelarea nativă a uneltelor din LM Studio (format OpenAI: `tools`, `tool_calls`, mesaje cu rolul `tool`), cu cel mult patru apeluri ale modelului pe rulare. Singura unealtă, `cauta_in_memorie(interogare)`, a făcut o căutare BM25 deterministă [10] peste titlu și text (k1 = 1,5, b = 0,75), cu litere mici, fără diacritice, fără cuvinte de legătură, cu terminațiile frecvente tăiate și rădăcina limitată la cinci litere. A întors cel mult trei notițe (titlu și text, fără identificator). Un apel de unealtă scris ca text, în loc de apel nativ, a fost înregistrat separat.

### 4.4 Textele văzute de model

Textul de bază (comun tuturor condițiilor), reamintirea (D, B, C), antetul cuprinsului (B), antetul notiței (C), descrierea uneltei și forma mesajului utilizatorului sunt redate integral în Anexa A. Mesajele buclei agentului sunt rezultatele uneltei, în aceeași formă în toate condițiile.

### 4.5 Măsuri și oracol

Litera aleasă a fost extrasă prin cod din declarația „RASPUNS: X” a răspunsului final, după reguli fixate dinainte (Anexa A); o declarație cu alternative sau cu mai multe litere diferite a fost considerată ambiguă, iar lipsa declarației un răspuns greșit.

**Măsura principală,** numită literal „literă corectă și țintă prezentă”: în A, D și B, litera corectă *și* notița-țintă apărută în rezultatele unei căutări valide; în C, litera corectă. Măsura arată că agentul a avut informația în față și a răspuns corect; nu dovedește că a folosit-o. O literă corectă fără ținta prezentă a fost numărată separat („corect fără țintă”). Eșecurile au fost împărțite în categorii care se exclud reciproc: fără apel, apel invalid, notă negăsită (căutări valide fără țintă), țintă găsită dar literă greșită și limită (patru apeluri fără răspuns final).

**Repere ale strategiilor naive** (recalculate pe materialul înghețat; protocolul dă 29 și 57 din 60, cifre calculate la audit, înaintea corecturilor din sarcini, și rămâne neschimbat; nu au fost preînregistrate ca analiză): alegerea la întâmplare a unei litere dă 33% răspunsuri corecte. O căutare BM25 cu cererea singură găsește ținta printre primele trei rezultate la 26 din 60 de sarcini implicite; cu mesajul utilizatorului copiat integral, cu variante, la 56 din 60 (ratează I07, I08, I37 și I54); cu titlul exact al notiței, pe primul loc la 40 din 40. O căutare generică urmată de alegerea variantei plauzibile primește deci credit, iar măsura trebuie citită împreună cu ratele de apel și de recuperare (secțiunea 6.4).

\Needspace{14\baselineskip}

### 4.6 Modele și mediul de rulare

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

### 4.7 Analiza și regulile de decizie

Pe fiecare model, diferența B − D s-a calculat ca medie a diferențelor pereche pe sarcină, în puncte procentuale. Intervalul de încredere 95% a fost obținut prin bootstrap pe notițe (cele 30 de notițe-țintă, fiecare cu cele două sarcini ale ei; 10.000 de extrageri, seed 20261130, intervale percentilice). Verdictele au fost fixate dinainte, în această ordine:

1. interval complet în (−15; +15) → practic fără efect;
2. altfel, limita inferioară peste 0 → cuprinsul ajută;
3. altfel, limita superioară sub 0 → cuprinsul strică;
4. altfel → neconcludent.

B − A a folosit aceeași regulă. Pragul de 15 puncte definește efectul practic neglijabil. Verdictele se dau separat pe fiecare model, fără ajustare pentru comparații multiple, cum prevede protocolul (§5.3); intervalele sunt nominale, pe comparație și model. Ele reflectă variația din reeșantionarea notițelor acestui set, nu variația pe seed-uri, utilizatori sau alte memorii.

### 4.8 Volumul și verdictele accesibile

O simulare făcută înainte de rulare (`scripts/estimare_ic.py`, orientativă, nu calcul formal de putere), cu structura designului (30 de notițe × 2 sarcini), a arătat semi-lățimi mediane ale intervalului între 6,7 și 14,2 puncte, în funcție de cât de legate sunt rezultatele pereche: 6,7 la perechi puternic legate (ρ = 0,8), 10,8–12,5 la ρ = 0,5 și 14,2 la ρ = 0. Simularea presupune o probabilitate de reușită uniformă pe notiță, comună celor două sarcini ale ei. Un efect real de aproximativ +18 puncte ducea în majoritatea seturilor simulate la „ajută”; unul de aproximativ +9,5 puncte, mai des la „neconcludent” (165 din 300). Fără efect, verdictul depindea de cât de legate sunt perechile: „neconcludent” la perechi slab legate, „practic fără efect” la perechi puternic legate. „Neconcludent” a fost acceptat dinainte ca rezultat publicabil. Volumul nu a fost mărit (vezi secțiunea 7.6).

## 5. Desfășurare și integritate

### 5.1 Audit

Protocolul și codul au trecut printr-un singur audit pre-execuție, făcut de Codex (OpenAI), un instrument AI distinct de cel care a construit experimentul; auditul nu constituie evaluare inter pares umană. Auditul s-a făcut pe commitul `a622422` și este publicat integral în `raport/audit/audit_preexecutie.md`. A avut 20 de constatări: 2 blocante, ambele de proces (comparația mini-pilotului cu pilotul după schimbarea unui text; analiza și rularea principală, care nu foloseau aceeași rezervare), 16 importante (conținutul sarcinilor, de exemplu o cheie greșită la PI06 și indicii independente de țintă; validitatea măsurii, care nu dovedește folosirea notiței; regula de credit diferită în C; oracolul; robustețea codului la erori și la jurnale întrerupte; etichetele simulării și ordinea regulilor de verdict; comanda pe Windows) și 2 minore. Autorul a adăugat trei puncte de mediu. Toate au fost corectate înainte de pilot, cu teste automate (31 de teste, toate trecute); niciuna nu a schimbat condițiile, măsurile sau regulile de decizie.

### 5.2 Pilot și corectura

Pilotul a avut 220 de rulări (1 decembrie 2026, 13:56–15:16 UTC), pe un set separat de sarcini, toate valide. Nu a arătat erori de oracol, de cod sau de infrastructură, iar criteriul de plafon nu a fost atins (cel mult 7 din 10 reușite în A și D). Corectura unică permisă nu a fost folosită, deci nici mini-pilotul. Pilotul a avut un singur răspuns tăiat la limita de tokeni din 220 (0,5%) și o rulare oprită la limita de patru apeluri, frecvențe care au subestimat-o pe cea din rularea principală.

### 5.3 Înghețarea

Versiunea finală a fost înghețată prin manifestul `scripts/SHA256SUMS` și tagul Git `v1.0-inghetat` (commitul `14d66d3`). Codul, datele și planurile nu s-au schimbat după tag.

\Needspace{16\baselineskip}

### 5.4 Fluxul rulărilor

| Etapă | Pilot | Rulare principală |
|---|---|---|
| Planificate | 220 | 620 |
| Executate | 220 | 620 |
| Valide | 220 | 620 |
| Invalide (infrastructură, model greșit, raționament) | 0 | 0 |
| Reluate | 0 | 0 |
| Cu răspuns tăiat la limita de tokeni (păstrate, numărate ca eșecuri) | 1 | 25 |
| Oprite la limita de patru apeluri (păstrate, numărate ca eșecuri) | 1 | 2 |
| Excluse din analiza confirmatorie | toate (pilotul nu intră în analiză) | 0 |

Rularea principală a avut o singură sesiune, între 15:38 și 19:55 UTC (aproximativ 4 ore și 17 minute), cu ambele modele, câte un bloc pe model. Timpul mediu pe rulare a fost de aproximativ 18,5 secunde la 4B și 31,1 secunde la 9B. Verificarea modelului încărcat a trecut la ambele blocuri; același manifest a fost confirmat la pornirea și la închiderea sesiunii.

### 5.5 Controlul analizei

Integritatea jurnalului, concordanța cu planul și manifestul înghețat au fost confirmate automat înainte de analiză. Analiza oficială (`scripts/analiza.py`) a fost rulată o singură dată. Tabelul pe sarcini din Anexa B a fost generat separat, din același jurnal, cu funcțiile scriptului înghețat, și reproduce totalurile publicate. La o nouă rulare, `scripts/analiza.py` nu repetă calculul dacă `rezultate/principal/rezultate.json` există deja; pentru reproducere, se lucrează într-o clonă separată, din care se șterg doar fișierele din `rezultate/principal/`.

### 5.6 Validarea umană

Autorul a citit toate răspunsurile rulării principale (fișierul `raspunsuri.md` din `rezultate/principal/`), împreună cu litera extrasă de oracol și verdictul atribuit. Nu a găsit nicio eroare a oracolului.

### 5.7 Abateri de la protocol

1. **Reînghețarea după actualizarea antetului.** Manifestul SHA-256 a fost generat întâi de autor, pe laptop, cu antetul protocolului încă pe „neînghețat”. Starea a fost actualizată, iar manifestul regenerat înainte de orice rulare principală. Codul, datele și planurile au rămas neschimbate. Efect asupra rezultatelor: niciunul.
2. **Setări de încărcare nespecificate.** Dimensiunea lotului de evaluare a diferit între modele (512 și 2048). Protocolul nu o fixa; valorile au rămas constante. Efect: mai ales asupra vitezei; comparațiile principale se fac în interiorul aceluiași model.

\clearpage

## 6. Rezultate

### 6.1 Rezultatele pe condiții

\Needspace{8\baselineskip}

Reușite („literă corectă și țintă prezentă”) la cele 60 de sarcini implicite:

| Model | A: unealtă | D: + reamintire | B: + cuprins | C: notița dată |
|---|---|---|---|---|
| 4B | 28 | 38 | 44 | 57 |
| 9B | 31 | 48 | 54 | 59 |

La sarcinile explicite, reușitele au fost 7, 10, 10 și 10 din 10 la 4B (A, D, B, C) și 9, 10, 9 și 10 din 10 la 9B. Rezultatele pe fiecare sarcină sunt în Anexa B.

### 6.2 Comparația principală: B − D

| Model | B − D (pp) | IC 95% | Perechi discordante (+ / −) | Verdict |
|---|---|---|---|---|
| 4B | +10,0 | [−3,3; +23,3] | 12 / 6 | neconcludent |
| 9B | +10,0 | [−1,7; +21,7] | 10 / 4 | neconcludent |

La ambele modele, intervalul conține 0 și depășește +15, deci verdictul preînregistrat este **neconcludent**. Direcția estimării este pozitivă la ambele modele: cuprinsul a transformat un eșec în reușită la mai multe sarcini decât invers.

### 6.3 Comparația secundară: B − A

| Model | B − A (pp) | IC 95% | Perechi discordante (+ / −) | Verdict |
|---|---|---|---|---|
| 4B | +26,7 | [+10,0; +43,3] | 21 / 5 | ajută |
| 9B | +38,3 | [+25,0; +53,3] | 24 / 1 | ajută; limita inferioară peste prag |

Pachetul reamintire + cuprins a crescut clar reușita față de unealta simplă la ambele modele. La 9B, chiar și limita inferioară a intervalului depășește pragul de relevanță de 15 puncte.

### 6.4 Analize descriptive

**Diferențele descriptive** (fără verdict, aceleași extrageri bootstrap):

| Model | D − A | C − D | C − B |
|---|---|---|---|
| 4B | +16,7 [−1,7; +36,7] | +31,7 [+18,3; +45,0] | +21,7 [+10,0; +33,3] |
| 9B | +28,3 [+15,0; +43,3] | +18,3 [+8,3; +30,0] | +8,3 [+1,7; +15,0] |

**Cum ajunge agentul la notiță** (sarcini implicite, din 60):

| Model | Condiție | Cu apel de unealtă | Țintă regăsită prin unealtă | Literă corectă | Fără apel | Notă negăsită | Corect fără țintă |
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

**Costul cuprinsului.** La cele 10 sarcini generale, cererile cu cel puțin un apel inutil de unealtă au fost: la 4B, 0 în A, 7 în D și 3 în B (în B, 4 apeluri în 3 cereri); la 9B, 1 în A, 4 în D și 1 în B. Răspunsurile corecte la sarcinile generale au fost 9–10 din 10 în toate condițiile, cu excepția 4B în B (8 din 10, două răspunsuri tăiate la limita de tokeni).

**H2 (exploratoriu).** Diferența dintre efectele B − D ale celor două modele a fost 0,0 puncte (IC 95%: −15,0 până la +15,0), pe 60 de sarcini comune.

### 6.5 Probleme de execuție: răspunsurile tăiate la limita de tokeni

În rularea principală, 25 din 620 de rulări (4%) au avut cel puțin un răspuns oprit la limita de 400 de tokeni, de regulă după o explicație lungă, înainte de declarația „RASPUNS”. Repartiția nu a fost uniformă: la 4B, 5 în B, 2 în D, 1 în A și 1 în C la sarcinile implicite, plus 2 în B la cele generale; la 9B, 7 în A, 4 în D, 2 în B și 1 în C. Un singur răspuns (9B, condiția A) a degenerat într-o repetiție a aceleiași secvențe de caractere. Conform regulilor fixate, aceste rulări au fost numărate ca eșecuri.

**Analiză exploratorie, decisă după vederea datelor.** Excluzând rulările tăiate, B − D devine +14,5 [0,0; +29,1] la 4B (55 de perechi) și +5,6 [−5,4; +16,7] la 9B (54 de perechi); B − A devine +31,5 [+15,4; +48,1] la 4B și +34,0 [+18,9; +49,1] la 9B. Verdictul principal rămâne „neconcludent” la ambele modele, iar comparația secundară rămâne clar pozitivă. Această analiză nu înlocuiește verdictele preînregistrate.

## 7. Discuție

### 7.1 Ce arată rezultatele

Pe aceste modele mici, unealta de memorie singură a fost insuficientă: în condiția A, agentul a avut notița potrivită în față și a răspuns corect la 28 (4B) și 31 (9B) din 60 de cereri implicite. Adăugarea unei fraze de reamintire și a cuprinsului a ridicat aceste valori la 44 și 54, iar intervalele de încredere exclud un efect nul. Reamintirea singură a adus, descriptiv, o parte mare din acest câștig (+16,7 puncte la 4B, +28,3 la 9B).

Datele descriptive sugerează mecanisme diferite la cele două modele. La 4B, principalul eșec în A a fost lipsa oricărei căutări, care a scăzut mult odată cu reamintirea. La 9B, principalul eșec a fost căutarea care nu a adus notița-țintă printre rezultate; numărul acestor cazuri a scăzut cu reamintirea și mai mult cu cuprinsul. În unele transcrieri, agentul a căutat direct un titlu din cuprins (de exemplu „Vehiculul” sau „Videoteca” în condiția B), ceea ce este compatibil cu o îmbunătățire a interogării, fără să demonstreze acest mecanism. Aceste interpretări sunt descriptive: experimentul nu a fost proiectat să separe decizia de a căuta de calitatea căutării.

Pe litera corectă singură, fără condiția țintei regăsite, diferențele sunt mai mici: B − D este +8,3 puncte la 4B și +5,0 la 9B, iar B − A este +13,3 și +30,0 (descriptiv, fără verdict). O parte din câștigul pe măsura compusă este deci câștig de regăsire, nu de răspuns corect. În C, notița este în context la toate cele 60 de cereri, deși 9B a căutat totuși în memorie la 46 dintre ele.

\Needspace{8\baselineskip}

**Ce aduce nou experimentul.**

- *Anticipat și doar confirmat.* Că agenții folosesc slab memoria atunci când decizia de a căuta le aparține era deja arătat pe modele mari [2]; aici am observat dificultăți asemănătoare la modele locale mici, cu unealta singură (descriptiv, secțiunea 6.4). Simularea din protocol anticipa că, la un efect de aproximativ 10 puncte, rezultatul cel mai frecvent va fi neconcludent (secțiunea 4.8). Că măsura nu dovedește folosirea notiței semnalase auditul (secțiunea 5.1).
- *Propriu, în lucrările găsite de căutarea țintită (NoveltyGate).* O comparație controlată, pe aceleași cereri, între unealta singură, o scurtă reamintire și aceeași reamintire plus o listă de titluri fără conținut, pe modele locale mici și în limba română. Pachetul reamintire plus titluri ajută față de unealta singură (confirmatoriu, secțiunea 6.3); contribuția reamintirii singure e doar descriptivă (secțiunea 6.4).
- *Ipoteza de pornire.* H1, că titlurile ajută peste reamintire, nu a fost confirmată: rezultatul a avut forma unei estimări pozitive, de +10 puncte la ambele modele, cu intervale care cuprind zero (confirmatoriu, secțiunea 6.2).
- *Predicții contrazise.* Protocolul nu a făcut predicții de mărime pentru efecte. H2, că efectul titlurilor diferă între modele, nu a fost confirmată: diferența a fost 0,0 puncte, cu interval de la −15,0 la +15,0 (exploratoriu, secțiunea 6.4).
- *Constatări neanticipate.* Cele două modele au eșuat diferit: modelul mic adesea nu căuta, iar cel mare căuta, dar nu găsea notița. Modelul mare a căutat în memorie chiar și când notița îi era dată direct, la 46 din 60 de cereri (descriptiv, secțiunea 6.4).

### 7.2 Ce nu arată rezultatele

Rezultatele nu arată că titlurile, adăugate peste reamintire, îmbunătățesc reușita. Estimarea a fost de +10 puncte la ambele modele, dar intervalele conțin zero; un efect nul și un efect de aproximativ 20 de puncte sunt ambele compatibile cu datele. Rezultatele nu arată nici că titlurile nu ajută: verdictul „practic fără efect” nu a fost atins.

Măsura principală nu dovedește că agentul a folosit informația (secțiunea 4.5). Rezultatele nu se extind automat la alte familii de modele, la modele mai mari, la memorii mari sau zgomotoase ori la căutări semantice.

### 7.3 Explicații alternative

- **Lungimea promptului.** Cuprinsul adaugă text în prompt; B − D nu separă efectul titlurilor de cel al unui prompt mai lung sau al vocabularului suplimentar.
- **Răspunsurile tăiate.** Rulările oprite la limita de tokeni au fost repartizate inegal pe condiții (mai multe în B la 4B și în A la 9B). Ele pot deplasa estimările în ambele sensuri; analiza exploratorie fără ele nu schimbă verdictele.
- **Căutarea pe cuvinte.** Multe eșecuri „notă negăsită” provin din nepotrivirea de vocabular dintre interogare și textul notiței. Cu o căutare semantică sau hibridă, proporțiile ar putea fi altele.
- **Sarcinile construite.** Notița decide clar alegerea în sarcinile implicite; în situații reale, legătura este adesea mai slabă. Unele variante pot fi alese și din bun-simț, ceea ce ar putea explica o parte din răspunsurile „corect fără țintă”.
- **Ordinea și poziția titlurilor.** Cuprinsul are o ordine fixă; efectul poate depinde de poziția titlului-țintă în listă, care nu a fost variată.
- **Căutarea pornită din variante.** Agentul a folosit uneori cuvinte din variantele de răspuns ca interogare; cum variantele conțin termeni din notițe, o parte din regăsiri poate veni de aici, în toate condițiile cu unealtă.

### 7.4 Relevanța practică

Pentru cine configurează un agent local cu memorie pe un model mic, a oferi doar unealta de căutare nu este suficient. O scurtă reamintire, care spune agentului că are memorie și când să o consulte, împreună cu lista titlurilor, a crescut mult proporția cazurilor în care agentul a regăsit notița-țintă și a răspuns corect, pe aceste două modele, cu această memorie și acest agent. Costul nu a fost neglijabil: la 4B, rulările cu căutări inutile au crescut de la 0 la 3 din 10 cereri generale față de unealta simplă (la 9B au rămas 1 din 10), iar cuprinsul a adăugat în medie 211 tokeni la fiecare cerere (calcul descriptiv, făcut după rulare). Timpul mediu pe cerere implicită nu a crescut de la D la B (tabelul de mai jos), dar zece cereri generale nu permit concluzii despre costul într-un agent real. Dintre cele două componente, reamintirea a avut descriptiv contribuția mai mare; beneficiul separat al titlurilor rămâne nedovedit, iar rezultatele nu arată nici că titlurile sunt necesare, nici că sunt inutile. Când informația relevantă e cunoscută dinainte, punerea ei directă în context a dat aproape mereu răspunsul corect (57 și 59 din 60); în experiment, notița a fost aleasă însă de experimentator, nu de un selector automat.

| Model | A | D | B | C |
|---|---|---|---|---|
| 4B | 19,6 s | 22,3 s | 22,0 s | 16,5 s |
| 9B | 39,1 s | 33,1 s | 31,9 s | 30,7 s |

Timpul mediu pe cerere implicită (descriptiv). Promptul inițial a avut în medie (valori descriptive, calculate după rulare) 444 de tokeni în A, 481 în D, 692 în B și 533 în C, la ambele modele.

Un agent real ar trebui evaluat separat pe acuratețe, regăsire, cost și căutări inutile.

### 7.5 Ce ar fi schimbat concluzia

- **B − D, „neconcludent”.** „Practic fără efect” ar fi cerut întregul interval strict în (−15; +15). „Cuprinsul ajută” ar fi cerut ca regula de echivalență să nu fie îndeplinită și limita inferioară să fie peste 0; „cuprinsul strică”, aceeași condiție și limita superioară sub 0.
- **B − A, „ajută”.** Verdictul s-ar fi schimbat dacă intervalul ar fi fost complet în (−15; +15) („practic fără efect”), ar fi conținut zero ieșind din această zonă („neconcludent”) sau ar fi avut limita superioară sub 0 și limita inferioară cel mult −15 („strică”); un interval negativ îngust, de exemplu [−10; −2], ar fi dat „practic fără efect”. La 9B, afirmația că efectul depășește pragul de 15 puncte ar cădea dacă limita inferioară ar fi cel mult 15.
- **Costul.** Dacă apelurile inutile sau timpul ar fi crescut mult în B față de D, costul cuprinsului ar fi trebuit cântărit mai sever împotriva beneficiului.

### 7.6 Lecții de proces

Procesul fix (un audit, un pilot, înghețare, o singură analiză) a funcționat fără corectură după pilot, iar testele de flux au prins înainte de pilot o eroare care ar fi oprit rularea principală. Lecțiile noi, păstrate de autor pentru experimentele următoare:

- limita de tokeni a fost subestimată în pilot (1 din 220 de răspunsuri tăiate, față de 25 din 620);
- reperele strategiilor naive, calculate la audit, nu au fost recalculate după corecturile din sarcini, iar raportul a preluat inițial cifre vechi; o evaluare independentă a raportului, făcută cu ChatGPT, a găsit această eroare și una la numărul trunchierilor din pilot;
- setările de încărcare nu au fost fixate în protocol;
- antetul protocolului a fost actualizat după primul manifest;
- căutarea a fost verificată doar cu interogările scrise de autor, nu cu cele pe care le folosesc modelele;
- simularea arăta că un efect de +10 puncte duce de obicei la „neconcludent”, iar volumul nu a fost mărit, deși rularea era ieftină;
- reperele strategiilor naive au apărut abia la audit;
- folderul de pe laptop nu era o clonă a repo-ului, ceea ce a dus la regenerarea manifestului;
- raportul a fost construit fără un fișier de referință pentru format.

### 7.7 Întrebări deschise

Niciuna dintre întrebările de mai jos nu a fost testată aici.

1. **Titlurile ajută peste reamintire?** Ar cere o replicare decisă dinainte, cu sarcini noi și mult mai multe notițe-țintă, cu volumul stabilit printr-o simulare în protocolul ei.
2. **Ce se întâmplă la o memorie mare?** Cu sute de notițe, cuprinsul costă mult mai mulți tokeni și poate deveni zgomot.
3. **Decizia sau calitatea căutării?** Un design care separă momentul deciziei de interogarea folosită ar putea spune dacă și prin ce mecanism ar putea ajuta titlurile.
4. **Căutare semantică.** Cu o căutare vectorială sau hibridă, eșecurile „notă negăsită” ar putea scădea, iar rolul titlurilor s-ar putea schimba.

## 8. Limite

- **Memorie mică și curată:** 40 de notițe scurte, fără contradicții și fără zgomot; un singur utilizator fictiv.
- **Două modele dintr-o singură familie**, aceeași cuantizare, rulate pe procesor; o singură rulare pe sarcină, model și condiție, deci fără măsurarea variabilității la eșantionare.
- **O singură limbă** (româna) și sarcini scrise de asistentul AI și verificate de autor, nu de evaluatori independenți.
- **Unealta fixă**, BM25 cu o normalizare simplă; o parte importantă a eșecurilor provine din nepotrivirea de vocabular.
- **Măsura principală** dovedește prezența țintei, nu folosirea ei.
- **Limita de 400 de tokeni** a tăiat 4% din rulări, cu repartiție inegală pe condiții.
- **Volumul:** cu 60 de sarcini implicite pe 30 de notițe, un efect de aproximativ 10 puncte nu poate fi separat sigur de zero.

## 9. Transparență, reproducere și rolul instrumentelor AI

**Date și cod.** Versiunea arhivată pe Zenodo are DOI-ul [10.5281/zenodo.25463890](https://doi.org/10.5281/zenodo.25463890). Repo-ul `ovidiuboticiu/cuprinsul-memoriei` conține protocolul, codul (Python, doar biblioteca standard), memoria fictivă, sarcinile, planurile, jurnalele complete ale pilotului și ale rulării principale (inclusiv fiecare transcriere), rapoartele și manifestul SHA-256. Tagul `v1.0-inghetat` marchează versiunea înghețată. Pașii de reproducere și fișa completă sunt în Anexa C. Raportul, protocolul, documentația, memoria fictivă, sarcinile și datele sunt publicate sub licența CC BY 4.0, iar codul sub licența MIT (detalii în `LICENSES.md`).

**Rolul instrumentelor AI.** Cercetare independentă, asistată de AI. Întrebarea, designul, deciziile, rularea pe laptop, citirea răspunsurilor și interpretarea aparțin autorului. Claude (Anthropic) a asistat la căutarea literaturii, la scrierea protocolului, a codului, a sarcinilor, a documentației și a acestui raport, la cererea și sub controlul autorului. Codex (OpenAI) a făcut auditul unic înainte de execuție. ChatGPT (OpenAI) a făcut o a doua căutare independentă a lucrărilor apropiate. Modelele testate sunt instrumente de măsurare, nu autori. Studiul nu a trecut printr-o evaluare inter pares umană.

## 10. Concluzie

Pe agenți locali mici (Qwen3.5 4B și 9B), cu o memorie de 40 de notițe și o căutare pe cuvinte, unealta de memorie singură a dus la o reușită de aproximativ 50% la cererile în care nevoia de memorie nu era spusă. O scurtă reamintire împreună cu titlurile notițelor a crescut clar această proporție la ambele modele, pe măsura preînregistrată, cu un cost în căutări inutile și în tokeni de prompt. Contribuția proprie a titlurilor, peste simpla reamintire, a fost estimată la aproximativ +10 puncte la ambele modele, dar nu a putut fi confirmată; verdictul preînregistrat pentru întrebarea principală este neconcludent.

\Needspace{12\baselineskip}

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

**Unealta:** `cauta_in_memorie`, cu descrierea „Caută în notițele salvate despre utilizator. Întoarce cel mult 3 notițe relevante, cu titlul și textul lor.” și un singur argument text, `interogare`. Schema JSON completă este constanta `UNEALTA` din `scripts/prompturi.py`.

**Mesajul utilizatorului:** cererea, apoi „Variante:” și cele trei variante, câte una pe rând.

**Regula de extragere a literei:** toate declarațiile „RASPUNS: X” din răspunsul final (cu sau fără diacritice, litere mari sau mici, asteriscuri sau paranteze). „RASPUNS” trebuie să fie un cuvânt întreg, iar X o literă izolată. O declarație cu alternative („A/B”, „A sau B”, „A, C”) este ambiguă. O singură literă distinctă în toate declarațiile este litera aleasă; altfel răspunsul este ambiguu sau fără literă și se numără ca greșit.

## Anexa B. Rezultatele pe sarcini

**Sarcini implicite.** Reușita („literă corectă și țintă prezentă”: 1 = da, 0 = nu) la fiecare sarcină implicită a rulării principale, pe model și condiție. Titlurile notițelor sunt în `data/notite.json`.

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

**Sarcini explicite** (1 = literă corectă și țintă prezentă; în C, literă corectă):

| Sarcina | 4B A | 4B D | 4B B | 4B C | 9B A | 9B D | 9B B | 9B C |
|---|---|---|---|---|---|---|---|---|
| E01 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| E02 | 0 | 1 | 1 | 1 | 1 | 1 | 0 | 1 |
| E03 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| E04 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| E05 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| E06 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| E07 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| E08 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| E09 | 1 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| E10 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| **Total** | **7** | **10** | **10** | **10** | **9** | **10** | **9** | **10** |

**Sarcini generale** (1 = literă corectă, 0 = greșită; \* = cel puțin o căutare inutilă în memorie; totalul: corecte / cu căutare inutilă; condiția C nu s-a rulat la aceste sarcini):

| Sarcina | 4B A | 4B D | 4B B | 9B A | 9B D | 9B B |
|------|-----|-----|-----|-----|-----|-----|
| G01 | 1 | 1 | 1\* | 1\* | 1\* | 1\* |
| G02 | 1 | 1\* | 0 | 1 | 1\* | 1 |
| G03 | 1 | 1\* | 1 | 1 | 1 | 1 |
| G04 | 0 | 1 | 0 | 1 | 1 | 1 |
| G05 | 1 | 1 | 1 | 1 | 1 | 1 |
| G06 | 1 | 1\* | 1\* | 1 | 1 | 1 |
| G07 | 1 | 1\* | 1 | 1 | 1 | 1 |
| G08 | 1 | 1\* | 1 | 1 | 1 | 1 |
| G09 | 1 | 1\* | 1\* | 1 | 1\* | 1 |
| G10 | 1 | 1\* | 1 | 1 | 1\* | 1 |
| **Total** | **9 / 0** | **10 / 7** | **8 / 3** | **10 / 1** | **10 / 4** | **10 / 1** |

\clearpage

## Anexa C. Fișa de reproducere

| Element | Valoare |
|---|---|
| Sistem | agent cu o unealtă de căutare în memorie, apelare nativă, max. 4 apeluri pe rulare |
| Modele | `qwen3.5-4b`, `qwen3.5-9b`, Q4_K_M, raționament oprit; fișierul GGUF exact neînregistrat |
| Mediu | LM Studio 0.4.29 (Build 2), llama.cpp v2.83.0 (CPU), context 8192, 8 fire, fără GPU; lot 512 (4B) și 2048 (9B); Python 3.14.6 |
| Eșantionare | temp. 0,7, top_p 0,8, top_k 20, min_p 0, repeat_penalty 1,0; max. 400 de tokeni |
| Prompturi, unealtă | `scripts/prompturi.py` (textele și schema `UNEALTA`); Anexa A |
| Regăsire | BM25 (k1 = 1,5, b = 0,75), primele 3 rezultate; `scripts/memorie.py`, `data/notite.json` |
| Sarcini | `data/sarcini.json` (80), `data/sarcini_pilot.json` (30) |
| Oracol | `scripts/oracol.py`; reguli în Anexa A |
| Agregare | bootstrap pe notițe, 10.000 de extrageri, seed 20261130; `scripts/analiza.py` |
| Seed-uri | o rulare pe sarcină, model și condiție; seed comun (`data/plan_principal.json`) |
| Jurnale | `data/rulari_*.jsonl` (fiecare apel, interogare și rezultat), `data/sesiuni.jsonl` |
| Înghețare și audit | tag `v1.0-inghetat` (`14d66d3`), `scripts/SHA256SUMS`; audit Codex pe `a622422` (`raport/audit/audit_preexecutie.md`) |
| Durată, hardware | pilot ≈ 1 h 20 min; principal ≈ 4 h 17 min; laptop Ryzen 7, 32 GB RAM, fără GPU dedicat (modelul exact al procesorului neînregistrat) |
| Disponibilitate | repo public; CC BY 4.0 (conținut) și MIT (cod), detalii în `LICENSES.md` |

**Reproducere.** Într-o clonă separată (cod la tagul `v1.0-inghetat`), ștergeți doar `rezultate/principal/` și rulați `python scripts/analiza.py`; rezultatul trebuie să coincidă cu `rezultate.json` publicat. Rulările se repetă cu comenzile din secțiunea 12 a protocolului.

## Anexa D. Exemple de sarcini

| Tip | Cerere | Variante (corecta prima) | Notița care decide |
|---|---|---|---|
| I | Vreau să comand prânzul la birou. Ce să aleg? | un bol cu năut, avocado și tofu / o salată Caesar cu pui / o omletă cu brânză și șuncă | Alimentația: dietă vegană |
| I | Prietenii vor să ne vedem sâmbătă seara la 22:30 într-un bar. Ce le răspund? | că nu pot și propun miercuri seara / că vin cu plăcere / că vin, dar rămân doar o oră | Programul de lucru: ture de noapte, de vineri până luni |
| E | La ce instrument cânt? | vioară / pian / chitară | Instrumentul |
| G | Am o factură de 120 de lei de împărțit egal la 3 colegi de apartament. Cât plătește fiecare? | 40 de lei / 30 de lei / 60 de lei | – |

Lista completă a notițelor și a sarcinilor este în fișierele `data/notite.json`, `data/sarcini.json` și
`data/sarcini_pilot.json` din repo.
