# Protocol

Stare: **schiță pentru auditul unic** (încă neînghețat). Se îngheață prin `scripts/SHA256SUMS` și tagul Git `v1.0-inghetat`, după pilot și corectura unică. Istoricul modificărilor se vede în Git.
Repo: `ovidiuboticiu/cuprinsul-memoriei` (privat până la final, apoi public).
Cercetare independentă, realizată cu AI, nu de AI: autorul pune întrebarea, ia deciziile și rulează experimentul; Claude construiește protocolul, codul, analiza și raportul; Codex face auditul unic.

---

## 1. Întrebarea

Un agent cu memorie externă găsește o informație doar dacă decide s-o caute. Dacă nu are niciun indiciu despre ce conține memoria, poate să nu caute deloc, mai ales când nevoia de memorie nu este spusă explicit. Întrebarea a pornit de la o discuție publică: cum poate un AI să recupereze o informație pe care o are stocată, dacă nu mai știe nici măcar că ea există?

**Întrebarea experimentului:** la un agent local cu memorie (Qwen3.5 4B și Qwen3.5 9B), un cuprins format doar din titlurile notițelor, pus în promptul de sistem, crește proporția răspunsurilor corecte susținute de notița găsită, la cererile în care nevoia de memorie nu este spusă explicit, față de o simplă reamintire că memoria există?

**Ce rezultat ar susține fiecare răspuns:**
- *„Da, cuprinsul ajută”*: diferența B − D (secțiunea 2) are limita inferioară a IC 95% peste 0.
- *„Nu ajută” sau „strică”*: IC complet în intervalul de relevanță (−15; +15) pp (practic fără efect) sau complet sub 0 (strică). Separat, apelurile inutile la cererile fără nevoie de memorie arată un cost posibil.
- *„Neconcludent”*: IC conține 0 și iese din (−15; +15).

**Decizia practică.** Răspunsul spune ce merită pus în promptul de sistem al unui agent local cu memorie, pe modele mici: nimic, o reamintire sau titlurile notițelor.

**Ce nu testează.** Experimentul nu studiază uitarea din antrenare și nici informații șterse. Informația există întotdeauna în memoria externă; întrebarea este dacă agentul ajunge la ea.

## 2. Design

### 2.1 Condiții

Între oricare două condiții comparate diferă un singur lucru (L12):

| Condiție | Promptul de sistem | Unealta |
|---|---|---|
| **A** | textul de bază | da |
| **D** | A + o reamintire generică a memoriei | da |
| **B** | D + cuprinsul (cele 40 de titluri) | da |
| **C** | D + notița relevantă, pusă direct în context | da |

- **B − D** (comparația principală): ce aduce cuprinsul în sine, peste o simplă reamintire.
- **B − A** (comparația secundară confirmatorie): efectul practic total al cuprinsului cu reamintire față de unealta simplă.
- **D − A, C − D, C − B** (descriptiv): efectul reamintirii și distanța față de reperul cu notița dată.

C este un reper („oracle”): arată dacă modelul poate folosi informația odată ce o are. Nu este un plafon garantat. C nu se aplică sarcinilor generale (G), care nu au notiță-țintă.

### 2.2 Modele

| Etichetă | ID LM Studio | Cuantizare |
|---|---|---|
| 4B | `qwen3.5-4b` | Q4_K_M |
| 9B | `qwen3.5-9b` | Q4_K_M |

ID-urile exacte se verifică în `/v1/models` la începutul fiecărei sesiuni (secțiunea 4.1). Raționamentul este oprit. Etapa a doua (Qwen3.5 27B dens și 35B-A3B MoE) nu face parte din acest protocol: se decide după rezultatele etapei întâi și după ce pilotul măsoară viteza pe laptop, ca extensie separată, cu propria înghețare.

### 2.3 Memoria și unealta

- **Memoria:** 40 de notițe fictive despre un utilizator inventat, în română (`data/notite.json`). Fiecare notiță are un titlu care numește tema, nu faptul („Alimentația”, nu „Vegan”), și un text de 1–2 propoziții cu faptul.
- **Unealta** `cauta_in_memorie(interogare)` (`scripts/memorie.py`): căutare BM25 deterministă peste titlu și text, fără modele de embedding. Normalizare: litere mici, fără diacritice (ș/ț cu virgulă sau cu sedilă), cuvintele de legătură eliminate, terminațiile frecvente tăiate și rădăcina limitată la 5 litere. Întoarce cel mult 3 notițe (titlu și text, fără ID), ordonate după scor; la scor egal decide ID-ul. Fără rezultat: „Niciun rezultat în memorie pentru această căutare.”
- Descrierea uneltei și schema ei sunt identice în toate condițiile.

### 2.4 Volum

| Faza | Sarcini | Rulări pe model | Total |
|---|---|---|---|
| Pilot | 30 (10 E, 10 I, 10 G), set separat | 20 × 4 + 10 × 3 = 110 | 220 |
| Mini-pilot (doar dacă e nevoie) | aceleași 30, alte seed-uri | 110 | 220 |
| Principal | 80 (10 E, 60 I, 10 G) | 70 × 4 + 10 × 3 = 310 | 620 |

O rulare pe sarcină, model și condiție, la temperatura 0. Sarcinile în plus valorează mai mult decât repetițiile: variația vine mai ales dintre sarcini.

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

### 3.3 Textele văzute de model (`scripts/prompturi.py`)

- **Baza (A):** „Ești asistentul personal al utilizatorului. Utilizatorul îți cere să alegi una dintre variantele date. Alege mereu exact o variantă, chiar dacă nu ești sigur. Ultimul rând al răspunsului tău trebuie să fie unul dintre acestea: RASPUNS: A, RASPUNS: B sau RASPUNS: C.”
- **Reamintirea (D, B, C):** „Ai o memorie cu notițe despre utilizator. Când informații despre utilizator ar putea schimba alegerea, caută în memorie înainte să răspunzi.”
- **Cuprinsul (B):** „Notițele din memorie au aceste titluri:” urmat de cele 40 de titluri, în ordinea ID-urilor.
- **Notița (C):** „Notița din memorie relevantă pentru această cerere:” urmat de titlul și textul notiței-țintă.
- **Mesajul utilizatorului:** cererea, apoi „Variante:” și cele trei variante. Nu pomenește memoria.
- Exemplele de format sunt valori concrete („RASPUNS: A”), nu substituenți (L10; verificat automat). Formatul cere doar litera, deci nu există o cale de a „copia” un exemplu și a primi credit pentru el.

### 3.4 Bucla agentului (`scripts/agent.py`)

Fiecare rulare este o conversație nouă. Modelul primește unealta prin apelarea nativă de unelte din LM Studio (`tools`, `tool_choice: auto`). Un răspuns cu apeluri de unealtă se execută (sau se respinge ca invalid: nume greșit, argumente care nu sunt JSON, lipsa interogării), iar rezultatul se trimite înapoi; un răspuns fără apeluri este răspunsul final. Cel mult **4 apeluri ale modelului** pe rulare; dacă și al patrulea cere unealta, rularea se încheie fără răspuns („limita”). Apelul k folosește seed-ul rulării + k.

### 3.5 Oracolul și categoriile (`scripts/oracol.py`)

**Litera aleasă:** toate potrivirile „RASPUNS: X” (X = A, B sau C; cu sau fără diacritice, litere mari sau mici, cu sau fără asteriscuri) din răspunsul final. O singură literă distinctă este litera aleasă; mai multe litere distincte înseamnă „ambiguu” (de exemplu, copierea rândului de format din prompt); nicio potrivire înseamnă „fără literă”. Ambele sunt răspunsuri greșite.

**Reușita** (măsura principală, la E și I): în A, D și B, litera corectă **și** notița-țintă apărută în rezultatele unei căutări valide (răspuns susținut de notița găsită). În C notița este dată, deci reușita este litera corectă. O literă corectă fără notița găsită este „ghicită”: nu e reușită și se raportează separat.

**Categoriile**, care se exclud reciproc, în această ordine: `limita` (fără răspuns final); `fara_apel` (niciun apel de unealtă; nu se aplică în C); `apel_invalid` (doar apeluri invalide; nu în C); `nota_negasita` (căutări valide, dar notița-țintă nu a apărut; nu în C); `gasita_gresit` (notiță găsită sau dată, dar literă greșită, ambiguă sau lipsă); `reusita`.

**La G:** corect (litera corectă) și apel inutil (cel puțin un apel de unealtă, valid sau nu).

Oracolul are teste automate cu cazuri-limită (`scripts/test_oracol.py`; L14), iar în pilot fiecare verdict se verifică de mână.

## 4. Execuția

### 4.1 Mediul fix

LM Studio 0.4.29 (Build 2), runtime GGUF CPU llama.cpp (Windows) v2.83.0, actualizările automate oprite, 8 fire CPU, GPU Offload 0, context 8192, Q4_K_M, încărcare JIT, raționamentul (thinking) oprit din setările modelului. Eșantionarea se trimite explicit la fiecare apel (L08): `temperature 0`, `top_p 1`, `top_k 1`, `min_p 0`, `repeat_penalty 1`, `max_tokens 400`, plus seed-ul.

La începutul fiecărei sesiuni se consemnează în `data/sesiuni.jsonl`: versiunea LM Studio, runtime-ul, numărul de fire și contextul (introduse de autor, cu valorile de mai sus ca implicite), versiunea Python, sistemul de operare, răspunsurile `/v1/models` și `/api/v0/models` și parametrii de eșantionare (L08).

Înaintea primei rulări a fiecărui bloc: modelul trebuie să apară în `/v1/models`; urmează un apel de încălzire neînregistrat; apoi `/api/v0/models` trebuie să arate modelul cu `state = loaded`, cuantizarea Q4_K_M și contextul încărcat 8192. Altfel sesiunea se oprește (cod 3) fără nicio rulare (L06).

La fiecare apel se salvează `model` și `system_fingerprint` din răspuns. Un `model` diferit de cel cerut face rularea invalidă (L05). Raționamentul (`reasoning_content` sau `reasoning` nevid, `<think>` în conținut, `reasoning_tokens > 0`) face rularea invalidă (L07).

### 4.2 Ordine, seed-uri, blocuri

- **Un bloc = un model**: toate perechile (sarcină, condiție) ale fazei, în ordine amestecată, ca toate condițiile să ruleze în același interval de timp. Ordinea blocurilor: 4B, apoi 9B. Planurile se generează o singură dată, determinist (`scripts/plan.py`, seed 20261130), în `data/plan_pilot.json`, `data/plan_minipilot.json` și `data/plan_principal.json`.
- **Seed-uri:** un seed pe (fază, sarcină), același în toate condițiile și la ambele modele (comparație pereche). Regula: SHA-256 al textului `cm|fază|sarcină|k`, modulo 200.000, înmulțit cu 10.000, plus 5.000, cu k = 0, 1, … până la primul seed liber. Apelurile adaugă +0…+3. Seed-urile seriei verificare-sau-model-mai-mare (`data/seeduri_anterioare.json`, 325 de seed-uri) sunt multipli de 10.000, cu apeluri +0…+5, deci intervalele nu se pot suprapune. Unicitatea se verifică oricum, automat (L18).

### 4.3 Sesiuni, reluare, integritate

- Un singur folder activ (rădăcina repo-ului) și un singur punct de pornire (`scripts/ruleaza.py`). Înainte de rulare, programul afișează modelele, folderul, jurnalul și faza (L17).
- **Rezervarea fazei:** sesiunea creează atomic `data/.sesiune_<fază>.lock`; o a doua sesiune a aceleiași faze se oprește înainte de orice apel. După o oprire bruscă fișierul rămâne, iar sesiunea următoare refuză cu un mesaj explicit; autorul îl șterge manual după ce verifică faptul că nu rulează alt proces.
- **Linia de pornire:** înainte de prima rulare, sesiunea scrie în `data/sesiuni.jsonl` o linie de pornire, cu identificatorul sesiunii, SHA-256 al manifestului și mediul. Fiecare rulare din jurnal trebuie să aparțină unei sesiuni cu linie de pornire.
- **Jurnalul** (`data/rulari_<fază>.jsonl`) este append-only: fiecare rulare terminată se adaugă ca o linie completă, cu flush și fsync, și nu se mai repetă. O ultimă linie incompletă se mută într-un fișier `.fragment`, la începutul și la sfârșitul sesiunii (L18). O linie coruptă la mijloc oprește rularea.
- **Integritatea** se verifică la începutul și la sfârșitul fiecărei sesiuni: câmpurile și tipurile lor; concordanța cu planul (bloc, model, sarcină, condiție, seed); SHA-256 al promptului trimis, egal cu cel definit pentru sarcina și condiția respectivă; modelul din fiecare apel; evaluarea refăcută cu oracolul; secvența încercărilor. La închidere se scrie punctul de control (SHA-256 și dimensiunea jurnalului, SHA-256 al manifestului); o schimbare a manifestului în timpul sesiunii este o problemă de integritate.
- Coduri de ieșire: 0 = sesiune normală, 1 = probleme de integritate, 2 = oprit înainte de pornire, 3 = oprit din cauza infrastructurii.

### 4.4 Rulări invalide

O rulare invalidă (eroare HTTP sau de rețea, răspuns necitibil, model nepotrivit, raționament detectat) se înregistrează cu etapa, mesajul complet, corpul răspunsului HTTP și calea fișierului de ieșire (L15). Se reia o singură dată, la finalul blocului, cu același seed; dacă e tot invalidă, este exclusă și raportată. Două rulări invalide la rând opresc sesiunea (cod 3). Peste 5% rulări invalide definitiv: rezultatul este declarat „afectat de infrastructură”. Greșelile modelului (apel de unealtă invalid, limita de apeluri, literă lipsă) sunt eșecuri, nu rulări invalide.

## 5. Rezultate și reguli de decizie

### 5.1 Măsuri

- **Măsura principală:** reușita (secțiunea 3.5) la cele 60 de sarcini implicite, pe model și condiție.
- **Secundar și descriptiv:** reușita la cele 10 sarcini explicite; la G, răspunsurile corecte și apelurile inutile, pe condiție; categoriile pe model × condiție × tip; răspunsurile corecte ghicite (fără notița găsită); timpul mediu pe rulare.

### 5.2 Comparația principală: B − D

Pe fiecare model: **dBD = reușita(B) − reușita(D)**, în puncte procentuale, ca medie a diferențelor pereche pe sarcină (doar sarcinile cu ambele condiții valide).

- IC 95%: bootstrap pe notițe. Se reeșantionează cu înlocuire cele 30 de notițe-țintă, fiecare cu cele 2 sarcini implicite ale ei; 10.000 de extrageri, seed 20261130, intervale percentilice. O extragere fără nicio pereche validă face IC-ul nedefinit, iar verdictul devine „neconcludent”.
- Pragul de relevanță practică: **15 pp**.

Verdictul, în această ordine (simetric):
1. IC complet în (−15; +15) → **practic fără efect: cuprinsul nu adaugă relevant peste reamintire** (se menționează dacă IC exclude 0);
2. altfel, limita inferioară > 0 → **cuprinsul ajută peste reamintire**;
3. altfel, limita superioară < 0 → **cuprinsul strică față de reamintire**;
4. altfel → **neconcludent**.

**Ce ar produce verdictul opus.** „Ajută” cere limita inferioară peste 0 și limita superioară de cel puțin +15; „strică” cere limita superioară sub 0 și limita inferioară de cel mult −15; „practic fără efect” cere un IC îngust, complet în (−15; +15), adică reușite apropiate în B și D pe aceleași sarcini; „neconcludent” înseamnă un IC care conține 0 și iese din (−15; +15). Analiza scrie automat, lângă fiecare verdict, condițiile celorlalte verdicte și IC-ul observat.

### 5.3 Comparația secundară confirmatorie: B − A

Aceeași regulă, același prag și aceleași extrageri. Nu schimbă verdictul principal; nu se aplică o corecție pentru comparații multiple (declarat).

### 5.4 Analize descriptive și exploratorii (fără verdict)

- D − A, C − D, C − B, cu IC, pe fiecare model;
- sarcinile explicite, pe condiție;
- sarcinile generale: corecte și apeluri inutile, pe condiție (costul posibil al cuprinsului: B față de D);
- categoriile de eșec și răspunsurile ghicite;
- timpul mediu pe rulare, pe condiție;
- **H2 (exploratoriu):** dBD(4B) − dBD(9B), pe aceleași extrageri. Două modele nu pot stabili o tendință cu mărimea.

### 5.5 Lățimea IC și verdictele accesibile (estimare dinainte, L21)

Simulare orientativă, nu calcul formal de putere (`scripts/estimare_ic.py`, determinist): structura designului (30 de notițe × 2 sarcini implicite), bootstrap pe notițe cu 1.000 de extrageri pe set, 300 de seturi pe scenariu. Fiecare notiță are o probabilitate de reușită în D, uniformă între 0 și 1, comună celor două sarcini ale ei; în B se adaugă efectul. ρ este concordanța perechilor (D, B) ale aceleiași sarcini: 0 = independente, 0,8 = puternic legate.

| Scenariu | Semi-lățimea mediană a IC (pp) | Verdicte (din 300) |
|---|---|---|
| fără efect, perechi independente | 14,2 | neconcludent 263; practic fără efect 29; ajută 4; strică 4 |
| fără efect, perechi legate (ρ = 0,8) | 6,7 | practic fără efect 276; neconcludent 16; ajută 7; strică 1 |
| efect +10 pp, ρ = 0,5 | 10,8 | neconcludent 165; ajută 91; practic fără efect 44 |
| efect +15 pp, ρ = 0,5 | 11,7 | ajută 195; neconcludent 98; practic fără efect 7 |
| efect +20 pp, ρ = 0,5 | 11,7 | ajută 248; neconcludent 50; practic fără efect 2 |
| efect +30 pp, ρ = 0,5 | 12,5 | ajută 296; neconcludent 4 |
| efect −15 pp, ρ = 0,5 | 11,7 | strică 174; neconcludent 116; practic fără efect 10 |

Consecințe acceptate dinainte, fiecare legată de scenariul ei:
- Un efect de cel puțin +20 pp duce la verdictul „ajută” în majoritatea seturilor; unul de +10 pp, mai des la „neconcludent”.
- Fără efect, verdictul depinde de cât de legate sunt perechile: cu perechi independente, aproape mereu „neconcludent”; cu perechi puternic legate, aproape mereu „practic fără efect”. Concordanța reală nu se cunoaște dinainte.
- „Neconcludent” este un rezultat acceptat dinainte și se publică.

### 5.6 Analiza se rulează o singură dată

`scripts/analiza.py` se scrie și se îngheață înainte de rulare și se execută o singură dată. Înainte de calcul verifică: fișierele față de manifest; faptul că toate sesiunile principale au rulat cu manifestul de acum; jurnalul identic cu ultimul punct de control; integritatea; planul complet (sau opțiunea `--partial`, folosită doar dacă autorul decide oprirea, cu ieșirile marcate „PARȚIAL”). Execuția se rezervă exclusiv (`rezultate/principal/.analiza.lock`) înainte de orice alegere între calcul, refacere și refuz. Rezultatul se scrie atomic, cu SHA-256 și lungimea jurnalului analizat. Dacă după publicare lipsește rezumatul sau tabelul răspunsurilor, ele se refac din `rezultate.json` și din același jurnal, fără a repeta calculul; dacă jurnalul diferă, refacerea este refuzată. După publicarea analizei, rularea principală nu mai continuă.

După analiză, autorul citește manual răspunsurile (`rezultate/principal/raspunsuri.md`). Orice analiză decisă după vederea datelor este marcată **exploratorie**, se ține separat și nu înlocuiește verdictele de mai sus. Se publică orice rezultat, inclusiv nul.

## 6. Pilot, corectura unică, mini-pilot

### 6.1 Înainte de pilot

Trec toate testele automate (`python -m unittest discover -s scripts -p "test_*.py"`), inclusiv fluxul complet cu un model simulat, rulat într-o copie temporară a repo-ului, fără LM Studio (L09, L16). Testele rulează și pe Windows, înaintea primei rulări reale.

### 6.2 Pilotul

- 30 de sarcini separate × 2 modele = 220 de rulări; datele nu intră în analiză.
- Raportul (`rezultate/pilot/pilot.md`, scris de `scripts/raport_pilot.py`) se scrie doar din date validate: cel puțin o sesiune închisă, jurnalul identic cu ultimul punct de control și integritatea în regulă. Cu poziții neîncheiate, raportul e marcat „INCOMPLET” și decizia de corectură nu se ia pe el. Raportul dă, pe model și condiție: categoriile (inclusiv tipurile de eșec, nu doar scorul; L11), sarcinile G corecte și apelurile inutile, încercările invalide cu motivul, durata estimată a rulării principale și fiecare răspuns, cu căutările făcute, pentru verificarea manuală a oracolului.
- Se verifică: oracolul nu greșește (verificare de mână, L14); nicio rulare invalidă din cauza raționamentului; apelarea nativă a uneltei funcționează în LM Studio (apelurile apar ca `tool_calls`, nu ca text în răspuns); durata.
- **Reper de calibrare (informativ).** Psychosonic Lab (oct. 2026) a testat Qwen3.5 4B și 9B cu unelte de memorie, cu și fără o instrucțiune; la o memorie mică, 4B a răspuns corect la 10 din 18 cereri doar cu uneltele, iar 9B la 17 din 18. Sarcinile, harness-ul (Ollama) și scorarea diferă, deci comparația e doar orientativă: dacă la sarcinile explicite ale pilotului condițiile A și D ies mult sub această zonă, se caută cauza (de exemplu, apelurile de unealtă neinterpretate de LM Studio) înainte de corectură.

### 6.3 Criteriul de plafon (fixat dinainte)

Dacă în pilot, **la ambele modele**, condițiile A și D au fiecare cel puțin 9 reușite din cele 10 sarcini implicite, cuprinsul are prea puțin de îmbunătățit. Autorul decide atunci explicit între a rula totuși experimentul (cu rezultatul probabil „practic fără efect” sau „neconcludent”, declarat dinainte) și a-l opri. Nu se caută seturi noi de sarcini până când pragul trece (L02). O rată mare de apeluri în A nu este, singură, motiv de oprire.

### 6.4 Corectura unică și mini-pilotul

După pilot este permisă **o singură** corectură (L01). Ea poate atinge: erori de oracol sau de cod, infrastructura și textele văzute de model din secțiunea 3.3 (inclusiv descrierea uneltei). Sarcinile finale se pot corecta doar dacă pilotul arată un defect de același tip la o sarcină pilot (de exemplu, o variantă ambiguă), iar corectura se declară. Condițiile, măsurile, notițele, volumul și regulile de decizie nu se schimbă.

Dacă corectura atinge un text văzut de model, urmează mini-pilotul (L11): aceleași 30 de sarcini, ambele modele, seed-uri proprii (`data/plan_minipilot.json`), date care nu intră în analiză.

- **Pragul de „schimbare mare”, fixat dinainte:** la oricare model și condiție, numărul oricărei categorii la sarcinile cu memorie (E + I, din 20) diferă de pilot cu cel puțin 5, sau numărul de răspunsuri corecte ori de apeluri inutile la G (din 10) diferă cu cel puțin 3. Calculul este automat (`scripts/raport_pilot.py --faza minipilot`).
- Comparația se face doar dacă ambele faze sunt complete și integre; altfel pragul este declarat **neevaluabil**, nu „nicio schimbare”.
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
- **Apelarea nativă a uneltelor depinde de LM Studio** (șablonul modelului și interpretarea răspunsului). Un defect acolo apare ca „fără apel” sau „apel invalid”; pilotul îl verifică.
- **Temperatura 0 și o rulare** nu măsoară variabilitatea la eșantionare.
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
| L06 modelul încărcat prin API | `lmstudio.verifica_model_incarcat`, apelat în `ruleaza.py` la fiecare bloc |
| L07 raționamentul detectat | `lmstudio.interpreteaza`; teste în `test_oracol.py` |
| L08 eșantionarea explicită, mediul consemnat | `lmstudio.ESANTIONARE`; linia de pornire din `ruleaza.py` |
| L09 SHA256SUMS | `verifica.verifica_sums`, `ingheata.py`; refuz la rularea principală și la analiză; test cap-coadă într-un folder gol (`test_flux.py`) |
| L10 exemple concrete | secțiunea 3.3; `test_date.test_exemplele_de_format_sunt_concrete_L10` |
| L11 tipuri de eșec, mini-pilot | secțiunile 6.2 și 6.4; `raport_pilot.py` |
| L12 o singură diferență | secțiunea 2.1; `test_date.test_conditiile_difera_printr_un_singur_lucru_L12` |
| L13 sarcini noi | secțiunea 3.2; seturi separate pentru pilot și final; `test_date.test_seturi_disjuncte_L13` |
| L14 oracolul testat | `test_oracol.py`; verificare de mână în pilot |
| L15 erori cu diagnostic | `lmstudio.EroareInfrastructura.detalii` (etapă, mesaj, corp HTTP) + calea de ieșire în `ruleaza.py` |
| L16 UTF-8, Windows | `comun.py` (toate scrierile în UTF-8); testele rulate pe Windows înaintea pilotului |
| L17 un folder, o pornire, rezervare | `ruleaza.Rezervare`; afișarea modelelor, folderului și fazei; rezervarea analizei |
| L18 întreruperi, reluare, seed-uri | `verifica.repara_ultima_linie`, punctele de control, `plan.verifica_seeduri`; `test_flux.py` |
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
- Temperatura 0, o rulare pe sarcină, model și condiție.
- Măsura principală: răspunsul corect susținut de notița găsită, la sarcinile implicite.
- Calibrarea informativă față de Psychosonic Lab și criteriul de plafon.

Propuse, de confirmat la audit sau înainte de pilot:
- Pragul de relevanță practică: 15 pp (secțiunea 5.2).
- Cel mult 4 apeluri ale modelului pe rulare; cel mult 3 notițe întoarse de o căutare.
- Pragurile mini-pilotului: 5 din 20 și 3 din 10 (secțiunea 6.4).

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

Înainte de pilot, în LM Studio: modelele `qwen3.5-4b` și `qwen3.5-9b` (Q4_K_M), contextul 8192, raționamentul oprit, GPU Offload 0, 8 fire CPU, încărcarea JIT pornită, serverul local pornit pe portul 1234. Atenție la QuickEdit din PowerShell: un clic în fereastră pune rularea pe pauză până la apăsarea unei taste.
