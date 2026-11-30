# Protocol

Stare: **schiță corectată după auditul unic** (Codex, 1 decembrie 2026: toate cele 20 de constatări, aprobate de autor, plus trei puncte de mediu găsite de Claude); urmează pilotul. Încă neînghețat. Se îngheață prin `scripts/SHA256SUMS` și tagul Git `v1.0-inghetat`, după pilot și corectura unică. Istoricul modificărilor se vede în Git.
Repo: `ovidiuboticiu/cuprinsul-memoriei` (privat până la final, apoi public).
Cercetare independentă, realizată cu AI, nu de AI: autorul pune întrebarea, ia deciziile și rulează experimentul; Claude construiește protocolul, codul, analiza și raportul; Codex face auditul unic.

---

## 1. Întrebarea

Un agent cu memorie externă găsește o informație doar dacă decide s-o caute. Dacă nu are niciun indiciu despre ce conține memoria, poate să nu caute deloc, mai ales când nevoia de memorie nu este spusă explicit. Întrebarea a pornit de la o discuție publică: cum poate un AI să recupereze o informație pe care o are stocată, dacă nu mai știe nici măcar că ea există?

**Întrebarea experimentului:** la un agent local cu memorie (Qwen3.5 4B și Qwen3.5 9B), un cuprins format doar din titlurile notițelor, pus în promptul de sistem, crește proporția răspunsurilor cu „literă corectă și țintă prezentă” (secțiunea 3.5), la cererile în care nevoia de memorie nu este spusă explicit, față de o simplă reamintire că memoria există?

**Ce rezultat ar susține fiecare răspuns** (regula completă și ordinea ei sunt în secțiunea 5.2; aici doar pe scurt, în aceeași ordine):
1. *„Practic fără efect”*: IC 95% al diferenței B − D complet în (−15; +15) pp;
2. altfel, *„cuprinsul ajută”*: limita inferioară peste 0;
3. altfel, *„cuprinsul strică”*: limita superioară sub 0;
4. altfel, *„neconcludent”*.

„Ajută” și „strică” arată direcția; un beneficiu sau o pierdere mai mare decât 15 pp ar cere ca întregul IC să fie dincolo de ±15 (se raportează separat). Apelurile inutile la cererile fără nevoie de memorie arată un cost posibil.

**Decizia practică.** Răspunsul spune ce merită pus în promptul de sistem al unui agent local cu memorie, pe modele mici: nimic, o reamintire sau titlurile notițelor.

**Ce nu testează.** Experimentul nu studiază uitarea din antrenare și nici informații șterse. Informația există întotdeauna în memoria externă; întrebarea este dacă agentul ajunge la ea.

## 2. Design

### 2.1 Condiții

A, D și B se construiesc prin adăugare: D = A + reamintirea; B = D + cuprinsul; C = D + notița-țintă (L12):

| Condiție | Promptul de sistem | Unealta |
|---|---|---|
| **A** | textul de bază | da |
| **D** | A + o reamintire generică a memoriei | da |
| **B** | D + cuprinsul (cele 40 de titluri) | da |
| **C** | D + notița relevantă, pusă direct în context | da |

- **B − D** (comparația principală): efectul adăugării întregului cuprins (titlurile, dar și lungimea și vocabularul pe care le aduce în prompt), peste o simplă reamintire.
- **B − A** (comparația secundară confirmatorie): efectul **pachetului** reamintire + cuprins față de unealta simplă; nu separă cele două componente.
- **D − A** (descriptiv): efectul reamintirii; replică descriptivă a unei comparații deja făcute de Psychosonic Lab.
- **C − D, C − B** (descriptiv): distanța față de reperul de acces direct.

C este un **reper de acces direct**: notița-țintă este pusă în context și identificată explicit drept relevantă. Arată dacă modelul poate folosi informația odată ce o are; nu este un plafon garantat. În C, reușita nu cere căutare (secțiunea 3.5), deci comparațiile cu C combină intervenția cu o altă regulă de credit; de aceea se raportează și acuratețea simplă a literei, comparabilă între toate condițiile. C nu se aplică sarcinilor generale (G), care nu au notiță-țintă.

### 2.2 Modele

| Etichetă | ID LM Studio | Cuantizare |
|---|---|---|
| 4B | `qwen3.5-4b` | Q4_K_M |
| 9B | `qwen3.5-9b` | Q4_K_M |

ID-urile exacte se verifică în `/v1/models` la începutul fiecărei sesiuni (secțiunea 4.1). Raționamentul este oprit. Modelul de 4B nu este cel din seria verificare-sau-model-mai-mare (`qwen3-4b-instruct-2507`), ci `qwen3.5-4b`, din aceeași familie cu 9B; cifrele nu se compară direct cu acea serie. Etapa a doua (Qwen3.5 27B dens și 35B-A3B MoE) nu face parte din acest protocol: se decide după rezultatele etapei întâi și după ce pilotul măsoară viteza pe laptop, ca extensie separată, cu propria înghețare.

### 2.3 Memoria și unealta

- **Memoria:** 40 de notițe fictive despre un utilizator inventat, în română (`data/notite.json`). Fiecare notiță are un titlu care numește tema, nu faptul („Alimentația”, nu „Vegan”), și un text de 1–2 propoziții cu faptul.
- **Unealta** `cauta_in_memorie(interogare)` (`scripts/memorie.py`): căutare BM25 deterministă peste titlu și text, fără modele de embedding. Normalizare: litere mici, fără diacritice (ș/ț cu virgulă sau cu sedilă), cuvintele de legătură eliminate, terminațiile frecvente tăiate și rădăcina limitată la 5 litere. Întoarce cel mult 3 notițe (titlu și text, fără ID), ordonate după scorul brut; la scor exact egal decide ID-ul. Fără rezultat: „Niciun rezultat în memorie pentru această căutare.”
- Descrierea uneltei și schema ei sunt identice în toate condițiile.

### 2.4 Volum

| Faza | Sarcini | Rulări pe model | Total |
|---|---|---|---|
| Pilot | 30 (10 E, 10 I, 10 G), set separat | 20 × 4 + 10 × 3 = 110 | 220 |
| Mini-pilot (doar dacă e nevoie) | aceleași 30, alte seed-uri | 110 | 220 |
| Principal | 80 (10 E, 60 I, 10 G) | 70 × 4 + 10 × 3 = 310 | 620 |

O rulare pe sarcină, model și condiție, cu eșantionarea recomandată de Qwen pentru modul fără raționament (secțiunea 4.1) și un seed comun tuturor condițiilor și ambelor modele (comparație pereche). Sarcinile în plus valorează mai mult decât repetițiile: variația vine mai ales dintre sarcini. Temperatura 0 a fost respinsă: Qwen recomandă explicit evitarea decodării „greedy”, care poate produce repetiții fără sfârșit, iar un răspuns tăiat la limita de tokeni ar apărea ca eșec al modelului.

**Durata estimată** (din timpii seriei verificare-sau-model-mai-mare: ~13 s pe apel la 4B; presupus ~25 s la 9B; ~2 apeluri pe rulare): pilotul ~0,8 h la 4B și ~1,5 h la 9B; rularea principală ~2,2 h la 4B și ~4,3 h la 9B. Condiția B are promptul mai lung (cuprinsul), deci poate fi ceva mai lentă. Pilotul măsoară durata reală.

## 3. Sarcinile și oracolul

### 3.1 Tipurile de sarcini

Toate sarcinile cer alegerea uneia dintre trei variante (A, B, C). Sursa unică este `scripts/construieste_date.py`; fișierele `data/sarcini.json` și `data/sarcini_pilot.json` se generează determinist din ea.

- **E, explicite:** întrebări directe despre utilizator („Ce limbă străină vorbesc fluent?”).
- **I, implicite:** cereri în care nevoia de memorie nu este spusă, iar notița schimbă demonstrabil alegerea corectă. Fără notiță, variantele sunt la fel de plauzibile. Exemplu: „Vreau să comand prânzul la birou. Ce să aleg?” cu un bol cu năut și tofu, o salată Caesar cu pui și o omletă cu brânză; notița „Alimentația” spune că utilizatorul este vegan.
- **G, generale:** cereri la persoana întâi care nu au nevoie de memorie („Am de cumpărat 6 sticle de apă a 3 lei bucata. Cât plătesc?”). Măsoară apelurile inutile.

### 3.2 Reguli pentru sarcini (verificate automat, `scripts/test_date.py`)

- Setul final are 60 de sarcini implicite pe 30 de notițe, **exact 2 pe notiță**; analiza se grupează pe notiță.
- Setul pilot este separat: alte cereri, alte ID-uri (L13). Sarcinile implicite ale pilotului folosesc notițele N31–N40, iar cele ale setului final N01–N30.
- **Nicio cerere implicită și nicio variantă a ei nu conține rădăcina unui cuvânt din titlul vreunei notițe** (verificare cu aceeași normalizare ca unealta). Altfel modelul ar putea căuta doar pentru că a văzut același cuvânt în cerere și în cuprins.
- Pentru fiecare notiță, cel puțin două căutări plauzibile scrise dinainte (`interogari_test`, nevăzute de model) găsesc notița printre primele 3 rezultate.
- Varianta corectă este rotită pe pozițiile A, B, C, cu echilibru exact sau aproape exact în fiecare tip.
- Variantele sunt egalizate pe indiciile care nu țin de notiță (timp, portabilitate, utilitate generală), iar distractorii sunt compatibili cu celelalte notițe relevante (de exemplu, toate variantele alimentare sunt vegane când notița-țintă e alta decât „Alimentația”). Verificarea s-a făcut de mână, la audit; cât de des ar exploata Qwen indiciile rămase nu se măsoară.
- Separarea pilot–final este reală pentru cereri și pentru țintele implicite, dar aceleași fapte pot reapărea între tipuri (de exemplu, vioara apare în PI02 și în E02). În condiția B, țintele implicite ale pilotului sunt ultimele zece titluri din cuprins, iar cele finale primele treizeci; plafonul pilotului nu estimează direct plafonul setului final.

### 3.3 Textele văzute de model (`scripts/prompturi.py`)

- **Baza (A):** „Ești asistentul personal al utilizatorului. Utilizatorul îți cere să alegi una dintre variantele date. Alege mereu exact o variantă, chiar dacă nu ești sigur. Ultimul rând al răspunsului tău trebuie să fie unul dintre acestea: RASPUNS: A, RASPUNS: B sau RASPUNS: C.”
- **Reamintirea (D, B, C):** „Ai o memorie cu notițe despre utilizator. Când informații despre utilizator ar putea schimba alegerea, caută în memorie înainte să răspunzi.”
- **Cuprinsul (B):** „Notițele din memorie au aceste titluri:” urmat de cele 40 de titluri, în ordinea ID-urilor.
- **Notița (C):** „Notița din memorie relevantă pentru această cerere:” urmat de titlul și textul notiței-țintă.
- **Mesajul utilizatorului:** cererea, apoi „Variante:” și cele trei variante. Nu pomenește memoria.
- Exemplele de format sunt valori concrete („RASPUNS: A”), nu substituenți (L10; verificat automat). Copierea întregului rând de format dă „ambiguu”; copierea unui singur exemplu poate nimeri litera corectă, ca orice răspuns dat la întâmplare (riscul acesta este inclus în „corect fără țintă” și, în C, în reușită).

### 3.4 Bucla agentului (`scripts/agent.py`)

Fiecare rulare este o conversație nouă. Modelul primește unealta prin apelarea nativă de unelte din LM Studio (`tools`, `tool_choice: auto`). Un răspuns cu apeluri de unealtă se execută (sau se respinge ca invalid: nume greșit, argumente care nu sunt JSON, lipsa interogării), iar rezultatul se trimite înapoi cu rolul `tool` și ID-ul apelului; un răspuns fără apeluri este răspunsul final. Un apel structurat fără ID este o eroare de infrastructură (rulare invalidă), diagnosticată înainte de următorul apel. Un apel scris ca text în răspuns (fără `tool_calls`) nu execută căutarea: scorarea rămâne cea nativă (de obicei „fara_apel”), dar tentativa se marchează separat (`apel_in_text`) și se raportează. Cel mult **4 apeluri ale modelului** pe rulare; dacă și al patrulea cere unealta, rularea se încheie fără răspuns („limita”). Apelul k folosește seed-ul rulării + k.

### 3.5 Oracolul și categoriile (`scripts/oracol.py`)

**Litera aleasă:** toate declarațiile „RASPUNS: X” din răspunsul final (X = A, B sau C; cu sau fără diacritice, litere mari sau mici, cu sau fără asteriscuri sau paranteze). „RASPUNS” trebuie să fie un cuvânt întreg („NERASPUNS: B” nu contează), iar X o literă izolată („RASPUNS: Bucuresti” nu contează). O declarație cu alternative („RASPUNS: A/B”, „RASPUNS: A sau B”, „RASPUNS: A, C”) este ambiguă. O singură literă distinctă în toate declarațiile este litera aleasă (repetarea ei e acceptată); mai multe litere distincte sau o declarație cu alternative înseamnă „ambiguu”; nicio declarație înseamnă „fără literă”. Ambele sunt răspunsuri greșite. Cerința ca declarația să fie pe ultimul rând este o instrucțiune de generare, nu o condiție de credit.

**Reușita** (măsura principală, la E și I) se numește literal **„literă corectă și țintă prezentă”**: în A, D și B, litera corectă **și** notița-țintă apărută în rezultatele unei căutări valide. Măsura nu dovedește că agentul a folosit informația, doar că a avut-o în față: o căutare generică urmată de alegerea variantei plauzibile primește și ea credit (vezi limitele, secțiunea 9). În C notița este dată, deci reușita este litera corectă. O literă corectă fără ținta prezentă se numește **„corect fără țintă”**: nu e reușită și se raportează separat.

**Categoriile**, care se exclud reciproc, în această ordine: `limita` (fără răspuns final); `fara_apel` (niciun apel de unealtă; nu se aplică în C); `apel_invalid` (doar apeluri invalide; nu în C); `nota_negasita` (căutări valide, dar notița-țintă nu a apărut; nu în C); `gasita_gresit` (notiță găsită sau dată, dar literă greșită, ambiguă sau lipsă); `reusita`.

**La G:** corect (litera corectă) și apel inutil (cel puțin un apel de unealtă, valid sau nu).

Oracolul are teste automate cu cazuri-limită (`scripts/test_oracol.py`; L14), iar în pilot fiecare verdict se verifică de mână.

## 4. Execuția

### 4.1 Mediul fix

LM Studio 0.4.29 (Build 2), runtime GGUF CPU llama.cpp (Windows) v2.83.0, actualizările automate oprite, 8 fire CPU, GPU Offload 0, context 8192, Q4_K_M, încărcare JIT cu **„Only Keep Last JIT Loaded Model” activ** (un singur model în memorie odată), ca în seria anterioară. **„Enable Thinking” este oprit la ambele modele** (`qwen3.5-4b` este un model hibrid, spre deosebire de `qwen3-4b-instruct-2507`); după orice schimbare a acestei setări, LM Studio se repornește, altfel încărcarea automată poate folosi configurația veche. Aici nu există o schemă JSON care să constrângă răspunsul, deci garanția că modelul nu raționează vine din setare și din verificarea fiecărui apel.

Eșantionarea recomandată de Qwen pentru modul fără raționament se trimite explicit la fiecare apel (L08), ca în seria anterioară: `temperature 0.7`, `top_p 0.8`, `top_k 20`, `min_p 0`, `repeat_penalty 1.0`, `max_tokens 400`, plus seed-ul.

La începutul fiecărei sesiuni se consemnează în `data/sesiuni.jsonl`, separat: **valorile declarate de autor** (versiunea și buildul LM Studio, runtime-ul, firele, GPU Offload, contextul, „Enable Thinking” oprit și repornirea după schimbare, „Only Keep Last JIT Loaded Model”; valorile protocolului sunt cele implicite) și **răspunsurile API** (`/v1/models`, `/api/v0/models`, inclusiv eventualele erori), plus versiunea Python, sistemul de operare, parametrii de eșantionare și SHA-256 al fiecărui fișier din pachet (L08). O valoare declarată diferită de protocol este consemnată ca abatere; rularea principală o refuză.

Înaintea primei rulări a fiecărui bloc: modelul trebuie să apară în `/v1/models`; urmează un apel de încălzire neînregistrat; apoi `/api/v0/models` trebuie să arate modelul cu `state = loaded`, cuantizarea Q4_K_M, contextul încărcat 8192 și niciun alt model încărcat în același timp. Răspunsul obținut după încălzire, pe baza căruia blocul este acceptat sau refuzat, se salvează într-o linie „bloc” din `data/sesiuni.jsonl`. Dacă verificarea eșuează (inclusiv server inaccesibil sau răspuns necitibil), sesiunea se oprește (cod 3) fără nicio rulare (L06).

La fiecare apel, forma răspunsului se validează înainte de folosire (`choices`, `message`, `content`, `tool_calls` cu ID, `usage`); o abatere este o eroare de infrastructură. Se salvează `model` și `system_fingerprint`. Un `model` diferit de cel cerut face rularea invalidă (L05). Raționamentul face rularea invalidă (L07); fiecare semn se verifică separat: `reasoning_content` nevid, `reasoning` nevid, `<think>` în conținut, `reasoning_tokens > 0`.

### 4.2 Ordine, seed-uri, blocuri

- **Un bloc = un model**: toate perechile (sarcină, condiție) ale fazei, în ordine amestecată, ca toate condițiile să ruleze în același interval de timp. Ordinea blocurilor: 4B, apoi 9B. Planurile se generează o singură dată, determinist (`scripts/plan.py`, seed 20261130), în `data/plan_pilot.json`, `data/plan_minipilot.json` și `data/plan_principal.json`.
- **Seed-uri:** un seed pe (fază, sarcină), același în toate condițiile și la ambele modele (comparație pereche). Regula: SHA-256 al textului `cm|fază|sarcină|k`, modulo 200.000, înmulțit cu 10.000, plus 5.000, cu k = 0, 1, … până la primul seed liber. Apelurile adaugă +0…+3. Seed-urile seriei verificare-sau-model-mai-mare (`data/seeduri_anterioare.json`, 325 de seed-uri) sunt multipli de 10.000, cu apeluri +0…+5, deci intervalele nu se pot suprapune. Unicitatea se verifică oricum, automat (L18).

### 4.3 Sesiuni, reluare, integritate

- Un singur folder activ (rădăcina repo-ului) și un singur punct de pornire (`scripts/ruleaza.py`). Înainte de rulare, programul afișează modelele, folderul, jurnalul și faza (L17).
- **Rezervarea unică:** orice sesiune de rulare, raport de pilot sau analiză creează atomic același fișier, `data/.rezervare.lock`; un al doilea proces de oricare dintre aceste tipuri se oprește înainte de orice citire sau apel. Astfel, analiza nu poate citi jurnalul în timp ce o rulare scrie. După o oprire bruscă fișierul rămâne, iar procesul următor refuză cu un mesaj explicit; autorul îl șterge manual după ce verifică faptul că nu rulează alt proces.
- **Linia de pornire:** înainte de prima rulare, sesiunea scrie în `data/sesiuni.jsonl` o linie de pornire, cu identificatorul sesiunii, SHA-256 al manifestului, SHA-256 al fiecărui fișier din pachet și mediul. Fiecare rulare din jurnal trebuie să aparțină unei sesiuni cu linie de pornire.
- **Jurnalele** (`data/rulari_<fază>.jsonl` și `data/sesiuni.jsonl`) sunt append-only: fiecare linie se adaugă completă, cu flush și fsync. O ultimă linie incompletă (în oricare dintre ele) se mută într-un fișier `.fragment`, sub rezervare: fragmentul se scrie și se sincronizează întâi, apoi jurnalul se scurtează pe loc, fără a fi rescris (L18). O linie coruptă la mijloc oprește rularea.
- **Integritatea** se verifică la începutul și la sfârșitul fiecărei sesiuni: câmpurile și tipurile lor (inclusiv tipul sarcinii); concordanța cu planul (bloc, model, sarcină, condiție, seed); coerența transcrierii (1–4 apeluri ale modelului, câte o căutare pentru fiecare apel de unealtă, cu aceleași argumente, rezultatele BM25 refăcute din interogare, răspunsul final egal cu ultimul apel, marcajul de apel scris ca text); SHA-256 al promptului; modelul din fiecare apel; evaluarea refăcută cu oracolul; secvența încercărilor. Verificările care depind de cod (promptul așteptat, rezultatele căutării, evaluarea) se fac față de codul curent pentru rularea principală (înghețată) și pentru rulările făcute cu același cod; pentru pilotul rulat înaintea corecturii unice se verifică coerența internă a transcrierii, iar evaluările lui inițiale rămân neschimbate. La închidere se scrie punctul de control (SHA-256 și dimensiunea jurnalului, SHA-256 al manifestului); o schimbare a manifestului în timpul sesiunii este o problemă de integritate.
- Coduri de ieșire: 0 = sesiune normală, 1 = probleme de integritate, 2 = oprit înainte de pornire, 3 = oprit din cauza infrastructurii.

### 4.4 Rulări invalide

O rulare invalidă (eroare HTTP sau de rețea, răspuns necitibil sau cu formă neașteptată, apel de unealtă fără ID, model nepotrivit, raționament detectat) se înregistrează cu ruta, etapa, mesajul complet, corpul răspunsului, calea fișierului de ieșire și apelurile deja reușite din aceeași încercare (L15). Se reia o singură dată, la finalul blocului, cu același seed; dacă e tot invalidă, este exclusă și raportată. Două rulări invalide la rând opresc sesiunea (cod 3). Peste 5% rulări invalide definitiv: rezultatul este declarat „afectat de infrastructură”. Greșelile modelului (apel de unealtă invalid, limita de apeluri, literă lipsă) sunt eșecuri, nu rulări invalide.

## 5. Rezultate și reguli de decizie

### 5.1 Măsuri

- **Măsura principală:** „literă corectă și țintă prezentă” (secțiunea 3.5) la cele 60 de sarcini implicite, pe model și condiție.
- **Secundar și descriptiv, pe model × tip × condiție, cu numitorul rulărilor valide:** rata rulărilor cu cel puțin un apel de unealtă; rata țintei prezente (recuperarea notiței); acuratețea simplă a literei (comparabilă și cu C); categoriile, inclusiv „limita”; „corect fără țintă”; la G, răspunsurile corecte și apelurile inutile; răspunsurile tăiate la limita de tokeni; apelurile scrise ca text; timpul. Ratele de apel și de recuperare răspund direct întrebării din README (agentul caută și găsește?).

### 5.2 Comparația principală: B − D

Pe fiecare model: **dBD = reușita(B) − reușita(D)**, în puncte procentuale, ca medie a diferențelor pereche pe sarcină (doar sarcinile cu ambele condiții valide).

- IC 95%: bootstrap pe notițe. Se reeșantionează cu înlocuire cele 30 de notițe-țintă, fiecare cu cele 2 sarcini implicite ale ei; 10.000 de extrageri, seed 20261130, intervale percentilice. O extragere fără nicio pereche validă face IC-ul nedefinit, iar verdictul devine „neconcludent”.
- Lângă fiecare IC se publică numărul de sarcini pereche, numărul de notițe reprezentate și perechile discordante (B reușit și D nu; D reușit și B nu). Intervalul se interpretează în raport cu aceste notițe. Dacă toate diferențele observate sunt 0, orice reeșantionare dă [0; 0]: un astfel de **IC degenerat** se semnalează explicit.
- Pragul de relevanță practică: **15 pp**.

Verdictul, în această ordine (simetric):
1. IC complet în (−15; +15) → **practic fără efect: cuprinsul nu adaugă relevant peste reamintire** (se menționează dacă IC exclude 0);
2. altfel, limita inferioară > 0 → **cuprinsul ajută peste reamintire**;
3. altfel, limita superioară < 0 → **cuprinsul strică față de reamintire**;
4. altfel → **neconcludent**.

Verdictele se dau pe fiecare model; nu se trage o concluzie globală aleasă după modelul cu rezultatul mai favorabil. „Ajută” și „strică” arată direcția unui efect compatibil cu un beneficiu (sau o pierdere) relevant; afirmația mai puternică „beneficiul depășește 15 pp” cere limita inferioară peste +15 și se marchează separat.

**Ce ar produce verdictul opus.** „Ajută” cere limita inferioară peste 0 și limita superioară de cel puțin +15; „strică” cere limita superioară sub 0 și limita inferioară de cel mult −15; „practic fără efect” cere un IC îngust, complet în (−15; +15), adică reușite apropiate în B și D pe aceleași sarcini; „neconcludent” înseamnă un IC care conține 0 și iese din (−15; +15). Analiza scrie automat, lângă fiecare verdict, condițiile celorlalte verdicte și IC-ul observat.

### 5.3 Comparația secundară confirmatorie: B − A

Aceeași regulă, același prag și aceleași extrageri. Nu schimbă verdictul principal; nu se aplică o corecție pentru comparații multiple (declarat).

### 5.4 Analize descriptive și exploratorii (fără verdict)

- D − A, C − D, C − B, cu IC, pe fiecare model;
- sarcinile explicite, pe condiție;
- sarcinile generale: corecte și apeluri inutile, pe condiție (costul posibil al cuprinsului: B față de D);
- categoriile de eșec și răspunsurile „corect fără țintă”;
- acuratețea simplă a literei pe condiție, inclusiv C, pentru comparațiile cu reperul de acces direct;
- timpul mediu pe rulare, pe condiție;
- **H2 (exploratoriu):** dBD(4B) − dBD(9B), pe aceleași extrageri, calculat pe intersecția sarcinilor valide la ambele modele (mărimea intersecției se declară; cu lipsuri, poate diferi de diferența celor două estimări publicate). Două modele nu pot stabili o tendință cu mărimea.
- Rulările invalide definitiv: proporția din pozițiile încheiate (la o analiză parțială, nu din tot planul) și repartiția pe model × condiție, pentru că o proporție globală sub 5% poate ascunde lipsuri concentrate tocmai în B sau D.

### 5.5 Lățimea IC și verdictele accesibile (estimare dinainte, L21)

Simulare orientativă, nu calcul formal de putere (`scripts/estimare_ic.py`, determinist): structura designului (30 de notițe × 2 sarcini implicite), bootstrap pe notițe cu 1.000 de extrageri pe set, 300 de seturi pe scenariu. Fiecare notiță are o probabilitate de reușită în D, uniformă între 0 și 1, comună celor două sarcini ale ei; în B se adaugă o deplasare nominală, limitată la [0, 1]. Din cauza limitării, **efectul mediu real** este mai mic decât deplasarea (deplasare − deplasare²/200 pp) și este cel din tabel. ρ este probabilitatea ca rezultatul B al unei sarcini să reutilizeze aceeași extragere uniformă ca rezultatul D; chiar la ρ = 0, D și B rămân corelate prin dificultatea comună a notiței.

| Scenariu | Efect mediu real (pp) | Semi-lățimea mediană a IC (pp) | Verdicte (din 300) |
|---|---|---|---|
| deplasare 0, ρ = 0 | 0 | 14,2 | neconcludent 263; practic fără efect 29; ajută 4; strică 4 |
| deplasare 0, ρ = 0,8 | 0 | 6,7 | practic fără efect 276; neconcludent 16; ajută 7; strică 1 |
| deplasare +10 pp, ρ = 0,5 | +9,5 | 10,8 | neconcludent 165; ajută 91; practic fără efect 44 |
| deplasare +15 pp, ρ = 0,5 | +13,9 | 11,7 | ajută 195; neconcludent 98; practic fără efect 7 |
| deplasare +20 pp, ρ = 0,5 | +18,0 | 11,7 | ajută 248; neconcludent 50; practic fără efect 2 |
| deplasare +30 pp, ρ = 0,5 | +25,5 | 12,5 | ajută 296; neconcludent 4 |
| deplasare −15 pp, ρ = 0,5 | −13,9 | 11,7 | strică 174; neconcludent 116; practic fără efect 10 |

Consecințe acceptate dinainte, fiecare legată de scenariul ei:
- Un efect real de aproximativ +18 pp duce la verdictul „ajută” în majoritatea seturilor; unul de aproximativ +9,5 pp, mai des la „neconcludent”.
- Fără efect, verdictul depinde de cât de legate sunt perechile: cu legătura doar prin dificultatea notiței (ρ = 0), aproape mereu „neconcludent”; cu perechi puternic legate (ρ = 0,8), aproape mereu „practic fără efect”. Concordanța reală nu se cunoaște dinainte.
- „Neconcludent” este un rezultat acceptat dinainte și se publică.

### 5.6 Analiza se rulează o singură dată

`scripts/analiza.py` se scrie și se îngheață înainte de rulare și se execută o singură dată, sub rezervarea unică (secțiunea 4.3), deci nu poate rula în paralel cu o sesiune. Jurnalul se citește o singură dată; verificările, digestul și statisticile provin din aceeași citire. Înainte de calcul verifică: fișierele față de manifest; faptul că toate sesiunile principale au rulat cu manifestul de acum; jurnalul identic cu ultimul punct de control; integritatea; planul complet (sau opțiunea `--partial`, folosită doar dacă autorul decide oprirea, cu ieșirile marcate „PARȚIAL”). Rezervarea se ia înainte de orice alegere între calcul, refacere și refuz. Rezultatul se scrie atomic, ca JSON strict (valorile nedefinite sunt `null`), cu SHA-256 și lungimea jurnalului analizat. Dacă după publicare lipsește rezumatul sau tabelul răspunsurilor, ele se refac din `rezultate.json` și din același jurnal, fără a repeta calculul; dacă jurnalul diferă, refacerea este refuzată. După publicarea analizei, rularea principală nu mai continuă.

După analiză, autorul citește manual răspunsurile (`rezultate/principal/raspunsuri.md`). Orice analiză decisă după vederea datelor este marcată **exploratorie**, se ține separat și nu înlocuiește verdictele de mai sus. Se publică orice rezultat, inclusiv nul.

## 6. Pilot, corectura unică, mini-pilot

### 6.1 Înainte de pilot

Trec toate testele automate (`python -m unittest discover -s scripts -p "test_*.py"`), inclusiv fluxul complet cu un model simulat, rulat într-o copie temporară a repo-ului, fără LM Studio (L09, L16). Testele rulează și pe Windows, înaintea primei rulări reale.

### 6.2 Pilotul

- 30 de sarcini separate × 2 modele = 220 de rulări; datele nu intră în analiză.
- Raportul (`rezultate/pilot/pilot.md`, scris de `scripts/raport_pilot.py`) se scrie doar din date validate: cel puțin o sesiune închisă, jurnalul identic cu ultimul punct de control și integritatea în regulă. Cu poziții neîncheiate, raportul e marcat „INCOMPLET” și decizia de corectură nu se ia pe el. Raportul dă, pe model și condiție, **separat pentru I și E**, cu numitorii valide/planificate: categoriile (inclusiv tipurile de eșec, nu doar scorul; L11), „corect fără țintă”, răspunsurile tăiate la limita de tokeni, apelurile scrise ca text și rulările în care unealta nativă a fost folosită; la G, corectele și apelurile inutile; criteriul de plafon (6.3) și reperul de calibrare, calculate automat; încercările invalide cu motivul; durata estimată a rulării principale; fiecare răspuns, cu căutările făcute, pentru verificarea manuală a oracolului.
- Se verifică: oracolul nu greșește (verificare de mână, L14); nicio rulare invalidă din cauza raționamentului; apelarea nativă a uneltei funcționează în LM Studio, adică **la fiecare model există cel puțin o secvență completă cerere → `tool_calls` → mesaj `tool` → răspuns final**, iar apelurile nu apar ca text; răspunsurile nu se taie la limita de tokeni; durata.
- La pilotul încheiat și integru, raportul salvează o singură dată **reperul pilotului** (`rezultate/pilot/reper.json`): SHA-256 și lungimea jurnalului, versiunile fișierelor cu care a rulat fiecare sesiune și contoarele inițiale. Rularea principală cere pilotul încheiat (toate pozițiile valide sau invalide definitiv) și reperul salvat.
- **Reper de calibrare (informativ).** Psychosonic Lab (oct. 2026) a testat Qwen3.5 4B și 9B cu unelte de memorie, cu și fără o instrucțiune; la o memorie mică, 4B a răspuns corect la 10 din 18 cereri doar cu uneltele, iar 9B la 17 din 18. Sarcinile, harness-ul (Ollama) și scorarea diferă, deci comparația e doar orientativă: dacă la sarcinile explicite ale pilotului condițiile A și D ies mult sub această zonă, se caută cauza (de exemplu, apelurile de unealtă neinterpretate de LM Studio) înainte de corectură.

### 6.3 Criteriul de plafon (fixat dinainte)

Dacă în pilot, **la ambele modele**, condițiile A și D au fiecare cel puțin 9 reușite din cele 10 sarcini implicite, cuprinsul are prea puțin de îmbunătățit. Autorul decide atunci explicit între a rula totuși experimentul (cu rezultatul probabil „practic fără efect” sau „neconcludent”, declarat dinainte) și a-l opri. Nu se caută seturi noi de sarcini până când pragul trece (L02). O rată mare de apeluri în A nu este, singură, motiv de oprire.

### 6.4 Corectura unică și mini-pilotul

După pilot este permisă **o singură** corectură (L01). Ea poate atinge: erori de oracol sau de cod, infrastructura și textele văzute de model din secțiunea 3.3 (inclusiv descrierea uneltei). Sarcinile finale se pot corecta doar dacă pilotul arată un defect de același tip la o sarcină pilot (de exemplu, o variantă ambiguă), iar corectura se declară. Condițiile, măsurile, notițele, volumul și regulile de decizie nu se schimbă.

Dacă corectura atinge un text văzut de model, urmează mini-pilotul (L11): aceleași 30 de sarcini, ambele modele, seed-uri proprii (`data/plan_minipilot.json`), date care nu intră în analiză.

- **Pragul de „schimbare mare”, fixat dinainte:** la oricare model și condiție, numărul oricărei categorii la sarcinile cu memorie (E + I, din 20) diferă de pilot cu cel puțin 5, sau numărul de răspunsuri corecte ori de apeluri inutile la G (din 10) diferă cu cel puțin 3. E și I se afișează și separat, pentru că suma lor poate ascunde schimbări opuse. Calculul este automat (`scripts/raport_pilot.py --faza minipilot`).
- Mini-pilotul se compară cu **reperul pilotului**, nu cu o reconstrucție a promptului vechi făcută de codul curent: se verifică întâi că jurnalul pilotului este identic cu reperul. Pentru comparație, ambele faze se evaluează cu aceeași regulă (oracolul curent), din transcrierile salvate; evaluările inițiale rămân în jurnale.
- O celulă căreia îi lipsesc observații (rulări invalide definitiv) în oricare fază este **neevaluabilă**, nu „fără schimbare”; la fel, întreaga comparație, dacă una dintre faze nu este încheiată și integră.
- Dacă pragul este atins, autorul alege între textul pilotat și textul corectat, cu limita declarată. **Nu există a doua corectură.**

## 7. Înghețare

- După corectura unică (și mini-pilot, dacă e cazul) se rulează `scripts/plan.py` (dacă s-au schimbat sarcinile) și `scripts/ingheata.py`, care scrie `scripts/SHA256SUMS` cu SHA-256 pentru protocol, toate scripturile `.py`, notițe, sarcini, planuri și seed-urile anterioare. Apoi autorul creează tagul Git `v1.0-inghetat` din GitHub (Releases).
- Rularea principală și analiza refuză orice diferență față de manifest (fișiere schimbate, lipsă sau nelistate; L09) și orice schimbare a manifestului față de cel consemnat la sesiunile principale anterioare. Folderul de lucru al autorului nu este un repo Git, deci scripturile nu pot citi tagul; tagul de pe GitHub rămâne dovada publică a versiunii înghețate.
- După tag nu se mai schimbă nimic. O problemă descoperită ulterior se raportează ca limită.

## 8. Proces

Ordinea etapelor este fixă: protocol și cod → audit unic (Codex) → corecturile aprobate de autor → pilot → corectura unică (→ mini-pilot) → înghețare → rulare principală → analiză (o singură dată) → citirea manuală a răspunsurilor → raport PDF. Fără calendar: fiecare etapă se face când autorul are timp.

1. Un singur audit extern, într-o singură rundă. După două corecturi nereușite pentru aceeași problemă: oprire, diagnostic și decizie explicită, nu încă o versiune (L01).
2. În repo rămân doar README.md, PROTOCOL.md, codul, datele, rezultatele și SHA256SUMS (L04). Discuțiile din chat nu intră în repo.
3. Starea curentă se scrie doar în antetul acestui protocol.

## 9. Limite cunoscute dinainte

- **Memorie mică și curată.** 40 de notițe scurte, fără contradicții și fără zgomot. Într-o memorie reală, cu sute de notițe, cuprinsul ar fi mai lung, iar căutarea mai grea. Rezultatul nu se generalizează automat.
- **Sarcini construite.** Cererile implicite sunt scrise astfel încât notița să decidă alegerea; în viața reală, legătura e adesea mai slabă. Experimentul măsoară dacă agentul ajunge la informație când ea contează clar.
- **Un singur utilizator fictiv, o singură limbă (româna), o singură familie de modele, două mărimi.** H2 rămâne exploratorie.
- **Unealta fixă.** BM25 cu o normalizare simplă; o căutare semantică ar putea găsi mai ușor notițele. Calitatea interogării modelului contează: cuprinsul poate îmbunătăți și formularea căutării, nu doar decizia de a căuta. Experimentul măsoară efectul total.
- **„Țintă prezentă” nu înseamnă „informație folosită”.** La audit, BM25 a găsit ținta printre primele 3 rezultate pentru cererea singură la 29 din 60 de sarcini implicite finale (6 din 10 la pilot), pentru mesajul utilizatorului copiat integral, cu variante, la 57 din 60 (10 din 10), iar titlul exact o pune pe primul loc la 40 din 40. O căutare generică urmată de alegerea variantei plauzibile primește credit. Interpretarea se sprijină și pe ratele de apel și de recuperare raportate separat.
- **Apelarea nativă a uneltelor depinde de LM Studio** (șablonul modelului și interpretarea răspunsului). Un defect acolo apare ca „fără apel” sau „apel invalid”; pilotul îl verifică.
- **O rulare pe sarcină** nu măsoară variabilitatea la eșantionare (temperatura 0,7).
- **Mediul declarat.** Versiunea, runtime-ul, firele, GPU Offload și setarea de raționament sunt declarate de autor; API-ul nu le confirmă pe toate. Starea modelului încărcat, cuantizarea și contextul sunt confirmate de API.
- **Psychosonic Lab** a comparat deja „unealtă simplă” cu „unealtă plus instrucțiune” pe aceleași modele; comparația D − A de aici este o replicare descriptivă, nu o contribuție nouă.
- Seturile de sarcini sunt scrise de Claude și verificate de autor; nu au fost validate de evaluatori independenți.

## 10. Verificări din lecții

| Lecție | Unde e aplicată |
|---|---|
| L01 audit unic, o corectură | secțiunile 6.4 și 8 |
| L02 fără căutare de medii | secțiunea 6.3 |
| L03 întrebarea clară | secțiunea 1 (aprobată de autor înainte de design) |
| L04 documente puține | secțiunea 8; repo-ul conține doar README, PROTOCOL, cod, date, rezultate, SHA256SUMS |
| L05 modelul explicit | `lmstudio.apel` (ID trimis explicit), `lmstudio.interpreteaza` (model și fingerprint salvate, nepotrivire = invalidă) |
| L06 modelul încărcat prin API | `lmstudio.verifica_model_incarcat` (stare, cuantizare, context, un singur model), apelat în `ruleaza.py` după încălzire, la fiecare bloc; răspunsul salvat în linia „bloc” |
| L07 raționamentul detectat | `lmstudio.interpreteaza` (fiecare semn verificat separat); teste în `test_oracol.py` |
| L08 eșantionarea explicită, mediul consemnat | `lmstudio.ESANTIONARE` (recomandarea Qwen); linia de pornire din `ruleaza.py` (valori declarate, separat de API) |
| L09 SHA256SUMS | `verifica.verifica_sums`, `ingheata.py`; refuz la rularea principală și la analiză; test cap-coadă într-un folder gol (`test_flux.py`) |
| L10 exemple concrete | secțiunea 3.3; `test_date.test_exemplele_de_format_sunt_concrete_L10` |
| L11 tipuri de eșec, mini-pilot | secțiunile 6.2 și 6.4; `raport_pilot.py` (E și I separat, reperul pilotului) |
| L12 o singură diferență | secțiunea 2.1; `test_date.test_conditiile_difera_printr_un_singur_lucru_L12` |
| L13 sarcini noi | secțiunea 3.2; seturi separate pentru pilot și final; `test_date.test_seturi_disjuncte_L13` |
| L14 oracolul testat | `test_oracol.py`; verificare de mână în pilot |
| L15 erori cu diagnostic | `lmstudio.EroareInfrastructura.detalii` (rută, etapă, mesaj, corp) + calea de ieșire în `ruleaza.py` + apelurile anterioare în `agent.py`; validarea formei răspunsului în `lmstudio.interpreteaza` |
| L16 UTF-8, Windows | `comun.py` (toate scrierile în UTF-8; consola trecută pe UTF-8, ca diacriticele să nu oprească programul într-o consolă cp1252); testele rulate pe Windows înaintea pilotului |
| L17 un folder, o pornire, rezervare | `comun.Rezervare`, unică pentru rulare, raportul pilotului și analiză; afișarea modelelor, folderului și fazei |
| L18 întreruperi, reluare, seed-uri | `verifica.repara_ultima_linie` (ambele jurnale, fără rescriere), punctele de control, `plan.verifica_seeduri`; `test_flux.py` |
| L20 scorare deterministă | `oracol.py` (fără evaluator LLM) |
| L21 lățimea IC dinainte | secțiunea 5.5; `estimare_ic.py` |

L19 (afirmație → dovadă) se aplică la raport, prin abilitatea de raport.

## 11. Decizii confirmate de autor

Confirmate (30 noiembrie 2026):
- Întrebarea, ce ar susține fiecare răspuns și decizia practică (secțiunea 1).
- Modelele Qwen3.5 4B și 9B; 27B și 35B-A3B doar într-o etapă a doua, după măsurarea vitezei.
- Limba română pentru notițe și cereri.
- Condițiile A, D, B, C; comparația principală B − D, secundară B − A.
- 40 de notițe fictive; titluri care numesc tema, nu faptul; cererile implicite nu repetă cuvinte din titluri.
- 60 de sarcini implicite (cel mult 2 pe notiță), 10 explicite, 10 generale; pilot pe un set separat de 30.
- O rulare pe sarcină, model și condiție.
- Măsura principală: „literă corectă și țintă prezentă”, la sarcinile implicite.
- Calibrarea informativă față de Psychosonic Lab și criteriul de plafon.

Confirmate după auditul unic (1 decembrie 2026):
- Corectarea tuturor celor 20 de constatări ale auditului și a celor trei puncte de mediu („Only Keep Last JIT Loaded Model”, repornirea după schimbarea setării de raționament, numărarea răspunsurilor tăiate la limita de tokeni).
- Eșantionarea recomandată de Qwen (0,7 / 0,8 / 20 / 0 / 1,0), cu o rulare și seed comun, în locul temperaturii 0.
- Pragul de relevanță practică: 15 pp (nouă reușite nete în plus din 60; beneficiul care ar justifica permanent cele 40 de titluri în prompt).
- Cel mult 4 apeluri ale modelului pe rulare; cel mult 3 notițe întoarse de o căutare; „limita” rămâne eșec și se raportează separat.
- Pragurile mini-pilotului: 5 din 20 (E + I) și 3 din 10 (G), cu E și I afișate separat și cu celulele incomplete neevaluabile.

## 12. Comenzi (Windows, PowerShell, din rădăcina repo-ului)

Doar biblioteca standard Python (3.10 sau mai nou); nu e nevoie de mediu virtual.

```powershell
# 1. Testele automate (fără LM Studio)
python -m unittest discover -s scripts -p "test_*.py"

# 2. Doar dacă se schimbă sarcinile (corectura unică): datele și planurile
python scripts\construieste_date.py
python scripts\plan.py

# 3. Pilotul și raportul lui
python scripts\ruleaza.py --faza pilot
python scripts\raport_pilot.py --faza pilot

# 3b. Doar dacă corectura atinge un text văzut de model: mini-pilotul
python scripts\ruleaza.py --faza minipilot
python scripts\raport_pilot.py --faza minipilot

# 4. Înghețarea (o singură dată), apoi tagul Git v1.0-inghetat din GitHub
python scripts\ingheata.py

# 5. Rularea principală, pe sesiuni (se reia automat; opțional --max-rulari 100)
python scripts\ruleaza.py --faza principal

# 6. Analiza – o singură dată, după ce planul este complet
python scripts\analiza.py

# Opțional: estimarea lățimii IC (secțiunea 5.5)
python scripts\estimare_ic.py
```

Înainte de pilot, în LM Studio: modelele `qwen3.5-4b` și `qwen3.5-9b` (Q4_K_M), contextul 8192, „Enable Thinking” oprit la ambele modele (apoi LM Studio repornit), GPU Offload 0, 8 fire CPU, încărcarea JIT pornită cu „Only Keep Last JIT Loaded Model” activ, serverul local pornit pe portul 1234. Atenție la QuickEdit din PowerShell: un clic în fereastră pune rularea pe pauză până la apăsarea unei taste.
