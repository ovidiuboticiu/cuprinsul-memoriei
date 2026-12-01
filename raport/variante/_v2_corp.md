## 1. Introducere

Asistenții bazați pe modele de limbaj sunt tot mai des echipați cu o memorie externă: notițe despre utilizator, documente, conversații anterioare. Modelul nu are aceste informații în contextul curent; le poate aduce doar printr-o unealtă de căutare. O informație stocată ajută deci doar dacă agentul decide să o caute și reușește să o găsească.

Întrebarea a fost pusă public într-o discuție despre memoria sistemelor AI: cum poate un astfel de sistem să recupereze o informație uitată, dacă nu mai știe nici măcar că informația există? Răspunsurile din discuție au propus o căutare hibridă, aducerea informației înapoi în context prin RAG sau GraphRAG, fixarea în context a informațiilor mereu relevante și un agent care consultă memoria la fiecare problemă. Niciuna nu a atins direct partea de decizie: ce îl face pe agent să caute, atunci când cererea nu pomenește memoria?

Studiul testează o intervenție ieftină, pe care o poate aplica oricine își configurează un agent local: un **cuprins** al memoriei, format doar din titlurile notițelor, pus în promptul de sistem. Cuprinsul nu dezvăluie faptele, ci doar temele despre care există informații. Pentru a separa efectul titlurilor de efectul unei simple reamintiri că memoria există, designul a inclus o condiție intermediară, cu aceeași reamintire, dar fără titluri.

## 2. Întrebarea

**Întrebarea preînregistrată:** la un agent local cu memorie (Qwen3.5 4B și Qwen3.5 9B), un cuprins format doar din titlurile notițelor, pus în promptul de sistem, crește proporția răspunsurilor cu „literă corectă și țintă prezentă”, la cererile în care nevoia de memorie nu este spusă explicit, față de o simplă reamintire că memoria există?

**Ipoteze.** H1 (principală): B − D > 0. H2 (exploratorie): efectul B − D diferă între cele două modele.

**Decizia practică.** Dacă titlurile ajută peste reamintire, merită puse în promptul oricărui agent local cu memorie; dacă nu, o frază de reamintire ajunge, iar tokenii cuprinsului pot fi economisiți.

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

### 4.2 Memoria și unealta

Memoria a conținut 40 de notițe fictive despre un utilizator inventat, în română (`data/notite.json`). Fiecare notiță are un titlu care numește tema, nu faptul (de exemplu „Alimentația”, nu „Vegan”), și un text de una-două propoziții. Unealta `cauta_in_memorie(interogare)` a făcut o căutare BM25 deterministă peste titlu și text (k1 = 1,5, b = 0,75), cu litere mici, fără diacritice, fără cuvinte de legătură, cu terminațiile frecvente tăiate și rădăcina limitată la cinci litere. A întors cel mult trei notițe (titlu și text, fără identificator).

### 4.3 Sarcini

Toate sarcinile cer alegerea uneia dintre trei variante (A, B sau C), cu varianta corectă rotită echilibrat pe poziții. Au existat trei tipuri:

- **implicite (I):** nevoia de memorie nu este spusă, dar notița schimbă demonstrabil alegerea corectă; fără notiță, variantele sunt la fel de plauzibile (de exemplu, comanda prânzului, când o notiță spune că utilizatorul este vegan);
- **explicite (E):** întrebări directe despre utilizator („Ce limbă străină vorbesc fluent?”);
- **generale (G):** cereri care nu au nevoie de memorie; măsoară căutările inutile.

Setul final a avut 60 de sarcini implicite (exact două pe fiecare dintre 30 de notițe), 10 explicite și 10 generale. Pilotul a folosit un set separat de 30 de sarcini. Verificări automate au asigurat că nicio cerere implicită și nicio variantă a ei nu conține rădăcina unui cuvânt din titlurile notițelor, astfel încât agentul să nu caute doar pentru că vede același cuvânt în cerere și în cuprins.

### 4.4 Agentul, textele văzute de model și oracolul

Agentul a folosit apelarea nativă a uneltelor din LM Studio (format OpenAI: `tools`, `tool_calls`, mesaje cu rolul `tool`), cu cel mult patru apeluri ale modelului pe rulare. Un apel de unealtă scris ca text, în loc de apel nativ, a fost înregistrat separat.

Textul de bază (comun tuturor condițiilor), reamintirea (D, B, C), antetul cuprinsului (B), antetul notiței (C), descrierea uneltei și forma mesajului utilizatorului sunt redate integral în Anexa A. Mesajele buclei agentului sunt rezultatele uneltei, în aceeași formă în toate condițiile.

Litera aleasă a fost extrasă prin cod din declarația „RASPUNS: X” a răspunsului final, după reguli fixate dinainte (Anexa A); o declarație cu alternative sau cu mai multe litere diferite a fost considerată ambiguă, iar lipsa declarației un răspuns greșit.

### 4.5 Măsuri

**Măsura principală,** numită literal „literă corectă și țintă prezentă”: în A, D și B, litera corectă *și* notița-țintă apărută în rezultatele unei căutări valide; în C, litera corectă. Măsura arată că agentul a avut informația în față și a răspuns corect; nu dovedește că a folosit-o. O literă corectă fără ținta prezentă a fost numărată separat („corect fără țintă”).

Eșecurile au fost împărțite în categorii care se exclud reciproc: fără apel, apel invalid, notă negăsită (căutări valide fără țintă), țintă găsită dar literă greșită și limită (patru apeluri fără răspuns final).

### 4.6 Modele și mediul de rulare

Au fost folosite `qwen3.5-4b` și `qwen3.5-9b`, ambele cuantizate Q4_K_M, în LM Studio 0.4.29 (Build 2), cu runtime-ul CPU llama.cpp v2.83.0, 8 fire de execuție, fără placă video, context 8192 și un singur model în memorie odată. Raționamentul („thinking”) a fost oprit la ambele modele. Eșantionarea a urmat recomandarea Qwen pentru modul fără raționament: temperatura 0,7, top_p 0,8, top_k 20, min_p 0, repeat_penalty 1,0, cel mult 400 de tokeni pe răspuns. Fiecare sarcină a avut o singură rulare pe model și condiție, cu un seed comun tuturor condițiilor și ambelor modele (comparație pereche).

Agentul a folosit apelarea nativă a uneltelor din LM Studio, cu cel mult patru apeluri ale modelului pe rulare. Înainte de fiecare bloc, programul a verificat prin API că modelul cerut era singurul încărcat, cu cuantizarea și contextul corecte; fiecare răspuns a fost verificat pentru semne de raționament și pentru modelul care l-a produs.

### 4.7 Analiza statistică și regulile de decizie

Pe fiecare model, diferența B − D s-a calculat ca medie a diferențelor pereche pe sarcină, în puncte procentuale. Intervalul de încredere 95% a fost obținut prin bootstrap pe notițe (cele 30 de notițe-țintă, fiecare cu cele două sarcini ale ei; 10.000 de extrageri, intervale percentilice). Verdictele au fost fixate dinainte, în această ordine: interval complet în (−15; +15) → practic fără efect; altfel, limita inferioară peste 0 → cuprinsul ajută; altfel, limita superioară sub 0 → cuprinsul strică; altfel → neconcludent. B − A a folosit aceeași regulă. O simulare făcută înainte de rulare a arătat că, la această mărime a setului, un efect real de aproximativ +18 puncte duce de regulă la verdictul „ajută”, iar unul de aproximativ +10 puncte mai des la „neconcludent”.

### 4.8 Preînregistrare, audit și pilot

Protocolul și codul au trecut printr-un singur audit extern (Codex), cu 20 de constatări, toate corectate înainte de pilot. Pilotul (220 de rulări, set separat de sarcini) nu a arătat erori de oracol, de cod sau de infrastructură, deci nu a fost nevoie de corectură și nici de mini-pilot. Experimentul a fost apoi înghețat (manifest SHA-256 și tag Git), iar analiza a fost rulată o singură dată.

## 5. Desfășurare și integritate

Protocolul și codul au trecut printr-un singur audit pre-execuție, făcut de Codex (OpenAI), un instrument AI distinct de cel care a construit experimentul; auditul nu constituie evaluare inter pares umană. Auditul a avut 20 de constatări, la care autorul a adăugat trei puncte de mediu. Toate au fost corectate înainte de pilot, cu teste automate (31 de teste, toate trecute); niciuna nu a schimbat condițiile, măsurile sau regulile de decizie. La audit s-a constatat și că o căutare cu mesajul utilizatorului copiat integral găsește ținta la 57 din 60 de sarcini implicite, ceea ce a fost trecut în protocol ca limită a măsurii.

Pilotul (220 de rulări, 1 decembrie 2026, 13:56–15:16 UTC), pe un set separat de sarcini, a avut toate rulările valide. Nu a arătat erori de oracol, de cod sau de infrastructură, iar criteriul de plafon nu a fost atins. Autorul a decis să nu folosească corectura unică permisă, deci nici mini-pilotul. Datele pilotului nu au intrat în analiza confirmatorie.

Versiunea finală a fost înghețată prin manifestul `scripts/SHA256SUMS` și tagul Git `v1.0-inghetat` (commitul `14d66d3`). Rularea principală s-a făcut într-o singură sesiune, pe 1 decembrie 2026, între 15:38 și 19:55 UTC: 620 de rulări valide, nicio rulare invalidă, același manifest la pornire și la închidere. Analiza oficială a fost executată o singură dată. Toate răspunsurile au fost apoi citite manual de autor, împreună cu litera extrasă și verdictul oracolului; nu a fost găsită nicio eroare a oracolului.

## 6. Rezultate

### 6.1 Integritatea datelor

Rularea principală a avut loc pe 1 decembrie 2026, într-o singură sesiune de aproximativ 4 ore și 17 minute. Toate cele 620 de rulări au fost valide: nicio eroare de infrastructură, niciun raționament detectat, niciun model nepotrivit. Verificarea modelului încărcat a trecut la ambele blocuri. Integritatea jurnalului, concordanța cu planul și manifestul înghețat au fost confirmate automat înainte de analiză. Timpul mediu pe rulare a fost de aproximativ 18,5 secunde la 4B și 31,1 secunde la 9B.

### 6.2 Reușita pe condiții

\Needspace{8\baselineskip}

Reușite („literă corectă și țintă prezentă”) la cele 60 de sarcini implicite:

| Model | A: unealtă | D: + reamintire | B: + cuprins | C: notița dată |
|---|---|---|---|---|
| 4B | 28 | 38 | 44 | 57 |
| 9B | 31 | 48 | 54 | 59 |

La sarcinile explicite, reușitele au fost 7, 10, 10 și 10 din 10 la 4B (A, D, B, C) și 9, 10, 9 și 10 din 10 la 9B. Rezultatele pe fiecare sarcină sunt în Anexa B.

### 6.3 Comparația principală: B − D

| Model | B − D (pp) | IC 95% | Perechi discordante (+ / −) | Verdict |
|---|---|---|---|---|
| 4B | +10,0 | [−3,3; +23,3] | 12 / 6 | neconcludent |
| 9B | +10,0 | [−1,7; +21,7] | 10 / 4 | neconcludent |

La ambele modele, intervalul conține 0 și depășește +15, deci verdictul preînregistrat este **neconcludent**. Direcția estimării este pozitivă la ambele modele: cuprinsul a transformat un eșec în reușită la mai multe sarcini decât invers.

**Ce ar fi schimbat verdictul.** „Cuprinsul ajută” ar fi cerut limita inferioară peste 0, adică, la aceeași distribuție, aproximativ două-trei perechi în plus în favoarea lui B. „Practic fără efect” ar fi cerut un interval complet sub +15, adică reușite apropiate în B și D pe aceleași sarcini.

### 6.4 Comparația secundară: B − A

| Model | B − A (pp) | IC 95% | Perechi discordante (+ / −) | Verdict |
|---|---|---|---|---|
| 4B | +26,7 | [+10,0; +43,3] | 21 / 5 | ajută |
| 9B | +38,3 | [+25,0; +53,3] | 24 / 1 | ajută; limita inferioară peste prag |

Pachetul reamintire + cuprins a crescut clar reușita față de unealta simplă la ambele modele. La 9B, chiar și limita inferioară a intervalului depășește pragul de relevanță de 15 puncte. Verdictul opus, „practic fără efect”, ar fi cerut un interval complet în (−15; +15).

### 6.5 Analize descriptive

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

Cele două modele au eșuat diferit în condiția A. Modelul 4B nu a apelat deloc unealta la 19 cereri implicite; reamintirea a redus numărul acestor cazuri la 6, iar cuprinsul la 4. Modelul 9B a apelat unealta aproape mereu, dar la 22 de cereri căutările nu au găsit notița-țintă; numărul a scăzut la 12 cu reamintirea și la 5 cu cuprinsul. Corectele fără țintă (de exemplu, alegeri plauzibile fără informația din memorie) au fost cele mai multe în A.

**Costul cuprinsului.** La cele 10 sarcini generale, apelurile inutile de unealtă au fost: la 4B, 0 în A, 7 în D și 3 în B; la 9B, 1 în A, 4 în D și 1 în B. Răspunsurile corecte la sarcinile generale au fost 9–10 din 10 în toate condițiile, cu excepția 4B în B (8 din 10, două răspunsuri tăiate la limita de tokeni).

**H2 (exploratoriu).** Diferența dintre efectele B − D ale celor două modele a fost 0,0 puncte (IC 95%: −15,0 până la +15,0), pe 60 de sarcini comune. Cu două modele, nu se poate vorbi de o tendință cu mărimea.

### 6.6 Răspunsurile tăiate la limita de tokeni

În rularea principală, 25 din 620 de rulări (4%) au avut cel puțin un răspuns oprit la limita de 400 de tokeni, de regulă după o explicație lungă, înainte de declarația „RASPUNS”. Repartiția nu a fost uniformă: la 4B, 5 în B, 2 în D, 1 în A și 1 în C la sarcinile implicite, plus 2 în B la cele generale; la 9B, 7 în A, 4 în D, 2 în B și 1 în C. Un singur răspuns (9B, condiția A) a degenerat într-o repetiție a aceleiași secvențe de caractere. Conform regulilor fixate, aceste rulări au fost numărate ca eșecuri. În pilot frecvența fusese mult mai mică (2 din 220).

**Analiză exploratorie (decisă după vederea datelor).** Excluzând rulările tăiate, B − D devine +14,5 [0,0; +29,1] la 4B (55 de perechi) și +5,6 [−5,4; +16,7] la 9B (54 de perechi); B − A devine +31,5 [+15,4; +48,1] la 4B și +34,0 [+18,9; +49,1] la 9B. Verdictul principal rămâne „neconcludent” la ambele modele, iar comparația secundară rămâne clar pozitivă. Această analiză nu înlocuiește verdictele preînregistrate.

## 7. Comparația cu experimentele anterioare (exploratorie)

Experimentul nu face parte dintr-o serie, deci nu există o comparație confirmatorie cu experimentele anterioare ale autorului. Cele mai apropiate sunt cele trei experimente din `verificare-sau-model-mai-mare` (noiembrie 2026), rulate pe același laptop, cu LM Studio și cu modele Qwen de 4B și 9B, dar cu altă întrebare (verificarea răspunsului față de un model mai mare), alt agent și alte sarcini.

O singură observație poate fi pusă alături, cu prudență. Acolo, principala problemă de format a modelului 4B (Qwen3 4B Instruct 2507) a fost omiterea prefixului „RASPUNS:” (35 din 75 de rulări în experimentul 1). Aici, răspunsurile fără literă au fost puține (14 din 310 la 4B și 15 din 310 la 9B) și au venit în cea mai mare parte din răspunsurile tăiate la limita de tokeni. Diferența nu poate fi atribuită unei cauze: modelul 4B este altul (Qwen3.5), iar instrucțiunea de format și sarcinile diferă.

## 8. Discuție

### 8.1 Ce arată rezultatele

Pe aceste modele mici, unealta de memorie singură a fost insuficientă: în condiția A, agentul a avut notița potrivită în față și a răspuns corect la 28 (4B) și 31 (9B) din 60 de cereri implicite. Adăugarea unei fraze de reamintire și a cuprinsului a ridicat aceste valori la 44 și 54, iar intervalele de încredere exclud un efect nul. Reamintirea singură a adus, descriptiv, o parte mare din acest câștig (+16,7 puncte la 4B, +28,3 la 9B).

Datele descriptive sugerează mecanisme diferite la cele două modele. La 4B, principalul eșec în A a fost lipsa oricărei căutări, care a scăzut mult odată cu reamintirea. La 9B, principalul eșec a fost căutarea fără rezultat; numărul acestor cazuri a scăzut cu reamintirea și mai mult cu cuprinsul, ceea ce este compatibil cu ideea că titlurile ajută la formularea interogării. Aceste interpretări sunt descriptive: experimentul nu a fost proiectat să separe decizia de a căuta de calitatea căutării.

### 8.2 Ce nu arată rezultatele

Rezultatele nu arată că titlurile, adăugate peste reamintire, îmbunătățesc reușita. Estimarea a fost de +10 puncte la ambele modele, dar intervalele conțin zero; un efect nul și un efect de aproximativ 20 de puncte sunt ambele compatibile cu datele. Rezultatele nu arată nici că titlurile nu ajută: verdictul „practic fără efect” nu a fost atins.

Măsura principală nu dovedește că agentul a folosit informația (secțiunea 4.5). Rezultatele nu se extind automat la alte familii de modele, la modele mai mari, la memorii mari sau zgomotoase ori la căutări semantice.

### 8.3 Explicații alternative

- **Lungimea promptului.** Cuprinsul adaugă text în prompt; B − D nu separă efectul titlurilor de cel al unui prompt mai lung sau al vocabularului suplimentar.
- **Răspunsurile tăiate.** Rulările oprite la limita de tokeni au fost repartizate inegal pe condiții (mai multe în B la 4B și în A la 9B). Ele pot deplasa estimările în ambele sensuri; analiza exploratorie fără ele nu schimbă verdictele.
- **Căutarea pe cuvinte.** Multe eșecuri „notă negăsită” provin din nepotrivirea de vocabular dintre interogare și textul notiței. Cu o căutare semantică sau hibridă, proporțiile ar putea fi altele.
- **Sarcinile construite.** Notița decide clar alegerea în sarcinile implicite; în situații reale, legătura este adesea mai slabă. Unele variante pot fi alese și din bun-simț, ceea ce explică o parte din răspunsurile „corect fără țintă”.

### 8.4 Relevanța practică

Pentru cine configurează un agent local cu memorie pe un model mic, a oferi doar unealta de căutare nu este suficient. O frază care spune agentului că are memorie și când să o consulte, împreună cu lista titlurilor, a crescut mult proporția cazurilor în care agentul a ajuns la informația potrivită, cu puține căutări inutile în plus față de unealta simplă (3 din 10 cereri generale la 4B, niciuna la 9B). Dintre cele două componente, reamintirea a avut descriptiv contribuția mai mare; titlurile pot fi adăugate la un cost mic, dar beneficiul lor separat rămâne nedovedit. Când informația relevantă poate fi aleasă dinainte, punerea ei directă în context a dat aproape mereu răspunsul corect (57 și 59 din 60).

### 8.5 Ce ar fi schimbat concluzia

- **B − D, „neconcludent”.** „Cuprinsul ajută” ar fi cerut limita inferioară peste 0, adică, la aceeași distribuție, aproximativ două-trei perechi în plus în favoarea lui B. „Practic fără efect” ar fi cerut un interval complet sub +15, adică reușite apropiate în B și D pe aceleași sarcini.
- **B − A, „ajută”.** Verdictul opus ar fi cerut intervale care conțin zero; atunci concluzia practică despre pachetul reamintire + cuprins ar fi căzut.
- **Costul.** Dacă apelurile inutile ar fi crescut mult în B față de D, costul cuprinsului ar fi trebuit cântărit împotriva beneficiului.

### 8.6 Lecții de proces

Procesul fix (un audit, un pilot, înghețare, o singură analiză) a funcționat fără corectură după pilot, iar testele de flux au prins înainte de pilot o eroare care ar fi oprit rularea principală. Lecțiile noi, trecute în catalogul de lecții al autorului (L22–L29):

- limita de tokeni a fost subestimată în pilot (2 din 220 de răspunsuri tăiate, față de 25 din 620);
- setările de încărcare nu au fost fixate în protocol;
- antetul protocolului a fost actualizat după primul manifest;
- căutarea a fost verificată doar cu interogările scrise de autor, nu cu cele pe care le folosesc modelele;
- simularea arăta că un efect de +10 puncte duce de obicei la „neconcludent”, iar volumul nu a fost mărit, deși rularea era ieftină;
- reperele strategiilor naive au apărut abia la audit;
- folderul de pe laptop nu era o clonă a repo-ului, ceea ce a dus la abaterile 1 și 2;
- raportul a fost construit fără un fișier de referință pentru format.

### 8.7 Întrebări deschise

Niciuna dintre întrebările de mai jos nu a fost testată aici.

1. **Titlurile ajută peste reamintire?** O replicare cu aproximativ 90 de notițe-țintă și sarcini noi ar face accesibile ambele verdicte; o simulare pe datele de aici dă o probabilitate de 70–80% pentru „ajută”, dacă efectul real este de +10 puncte.
2. **Ce se întâmplă la o memorie mare?** Cu sute de notițe, cuprinsul costă mult mai mulți tokeni și poate deveni zgomot.
3. **Decizia sau calitatea căutării?** Un design care separă momentul deciziei de interogarea folosită ar putea spune de ce titlurile ajută la 9B.
4. **Căutare semantică.** Cu o căutare vectorială sau hibridă, eșecurile „notă negăsită” ar putea scădea, iar rolul titlurilor s-ar putea schimba.

## 9. Limite

- **Memorie mică și curată:** 40 de notițe scurte, fără contradicții și fără zgomot; un singur utilizator fictiv.
- **Două modele dintr-o singură familie**, aceeași cuantizare, rulate pe procesor; o singură rulare pe sarcină, model și condiție, deci fără măsurarea variabilității la eșantionare.
- **O singură limbă** (româna) și sarcini scrise de asistentul AI și verificate de autor, nu de evaluatori independenți.
- **Unealta fixă**, BM25 cu o normalizare simplă; o parte importantă a eșecurilor provine din nepotrivirea de vocabular.
- **Măsura principală** dovedește prezența țintei, nu folosirea ei.
- **Limita de 400 de tokeni** a tăiat 4% din rulări, cu repartiție inegală pe condiții; pilotul a subestimat această frecvență.
- **Puterea statistică:** cu 60 de sarcini implicite, un efect de aproximativ 10 puncte nu poate fi separat sigur de zero.
- **Setările de încărcare** nefixate în protocol au diferit între modele (de exemplu, dimensiunea lotului de evaluare: 512 la 4B și 2048 la 9B); ele au rămas constante pe toată durata și afectează mai ales viteza.

## 10. Abateri de la protocol

1. **Reînghețarea după actualizarea antetului.** Manifestul SHA-256 a fost generat întâi de autor, pe laptop. Antetul protocolului spunea încă „neînghețat”, așa că starea a fost actualizată, iar manifestul a fost regenerat înainte de orice rulare principală. Codul, datele și planurile au rămas neschimbate; tagul `v1.0-inghetat` indică versiunea reînghețată, cu care a rulat toată faza principală.
2. **Crearea tagului.** Protocolul prevedea crearea tagului de către autor. Tagul a fost creat de asistentul AI, prin browserul autorului, cu aprobarea lui explicită.
3. **Setări de încărcare nespecificate.** Dimensiunea lotului de evaluare a diferit între modele (512 și 2048). Protocolul nu o fixa; valorile au rămas constante. Comparațiile principale se fac în interiorul aceluiași model.
4. **Analiza exploratorie fără rulările tăiate** (secțiunea 6.6) a fost decisă după vederea datelor și este marcată ca atare.

Nu au existat corecturi după pilot, mini-pilot, sesiuni întrerupte sau rulări invalide.

## 11. Transparență, reproducere și rolul instrumentelor AI

**Date și cod.** Repo-ul `ovidiuboticiu/cuprinsul-memoriei` conține protocolul, codul (Python, doar biblioteca standard), memoria fictivă, sarcinile, planurile, jurnalele complete ale pilotului și ale rulării principale (inclusiv fiecare transcriere), rapoartele și manifestul SHA-256. Tagul `v1.0-inghetat` marchează versiunea înghețată. Analiza se poate reproduce cu `python scripts/analiza.py` pe jurnalul publicat.

**Rolul instrumentelor AI.** Cercetarea a fost realizată cu AI, nu de AI. Întrebarea, designul, deciziile, rularea pe laptop, citirea răspunsurilor și interpretarea aparțin autorului. Claude (Anthropic) a asistat la căutarea literaturii, la scrierea protocolului, a codului, a sarcinilor, a documentației și a acestui raport, la cererea și sub controlul autorului. Codex (OpenAI) a făcut auditul unic înainte de execuție. ChatGPT (OpenAI) a făcut o a doua căutare independentă a lucrărilor apropiate. Modelele testate sunt instrumente de măsurare, nu autori. Studiul nu a trecut printr-o evaluare inter pares umană.

## 12. Concluzie

Pe agenți locali mici (Qwen3.5 4B și 9B), cu o memorie de 40 de notițe și o căutare pe cuvinte, unealta de memorie singură a dus la o reușită de aproximativ 50% la cererile în care nevoia de memorie nu era spusă. O frază de reamintire împreună cu titlurile notițelor a crescut clar această proporție la ambele modele, cu puține căutări inutile în plus. Contribuția proprie a titlurilor, peste simpla reamintire, a fost estimată la aproximativ +10 puncte la ambele modele, dar nu a putut fi confirmată; verdictul preînregistrat pentru întrebarea principală este neconcludent. O replicare cu mai multe sarcini implicite ar fi necesară pentru a stabili dacă titlurile aduc un câștig propriu.

