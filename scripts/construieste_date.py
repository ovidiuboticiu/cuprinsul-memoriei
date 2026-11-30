"""Sursa memoriei si a sarcinilor (PROTOCOL 3). Genereaza determinist data/notite.json, data/sarcini_pilot.json
si data/sarcini.json.

python scripts/construieste_date.py

Conventii:
- Notitele sunt fictive (un utilizator inventat), in romana. Modelul vede doar `titlu` si `text`.
  `interogari_test` nu ajung la model: servesc testului care verifica faptul ca o cautare plauzibila gaseste notita.
- In sursa, prima varianta a fiecarei sarcini este cea corecta. La generare, varianta corecta se pune pe pozitia
  A, B sau C prin rotatie in interiorul fiecarui tip de sarcina (echilibru exact sau aproape exact), iar
  distractorii se amesteca determinist.
- Tipuri: E = explicita (intrebare directa despre utilizator), I = implicita (nevoia de memorie nu e spusa;
  notita schimba demonstrabil alegerea corecta), G = generala (nu are nevoie de memorie).
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun as C  # noqa: E402

SEED_DATE = 20261130

# ---------------------------------------------------------------- memoria: 40 de notite fictive
# (id, titlu, text, interogari plauzibile pentru testul uneltei)
NOTITE = [
    ("N01", "Vehiculul", "Conduce o mașină complet electrică, o Dacia Spring. O încarcă acasă și la stațiile de încărcare rapidă; nu are mașină pe benzină sau pe motorină.", ["masina", "masina electrica incarcare"]),
    ("N02", "Alimentația", "Ține o dietă vegană de șapte ani: nu mănâncă și nu bea nimic de origine animală, adică fără carne, pește, lapte, brânză, ouă sau miere.", ["dieta", "mancare preferinte alimentare vegan"]),
    ("N03", "Orașul", "Locuiește în orașul Brașov din 2019, într-un apartament din cartierul Răcădău.", ["oras", "unde locuieste"]),
    ("N04", "Animalele", "Are o pisică pe nume Dumbrava. Nu are câine și nici alte animale.", ["animal", "pisica caine"]),
    ("N05", "Programul de lucru", "Lucrează în ture de noapte, de vineri până luni, între orele 22:00 și 6:00. Marțea, miercurea și joia seara este liber.", ["program", "ture serviciu seara liber"]),
    ("N06", "Sportul", "Merge la înot de trei ori pe săptămână, la bazinul olimpic din oraș.", ["sport", "antrenament inot"]),
    ("N07", "Limbile vorbite", "Dintre limbile străine, vorbește fluent germana; a locuit cinci ani la Viena. Engleza o știe doar la nivel de bază, iar franceza deloc.", ["limbi straine", "germana engleza"]),
    ("N08", "Familia", "Are doi copii, gemeni, Luca și Ana, de 7 ani.", ["copii", "familie"]),
    ("N09", "Telefonul", "Folosește un iPhone 15 și instalează aplicații doar din App Store.", ["telefon", "iphone aplicatii"]),
    ("N10", "Laptopul", "Pe calculatorul personal, un laptop, are sistemul de operare Linux, distribuția Ubuntu 24.04; nu folosește Windows sau macOS.", ["laptop", "sistem de operare calculator"]),
    ("N11", "Playlistul", "Ascultă aproape numai jazz, în special jazz modal; nu-i plac muzica electronică, metalul și manelele.", ["muzica", "gen muzical preferat"]),
    ("N12", "Concediul", "Și-a planificat concediul anual pentru a doua jumătate a lunii august, între 16 și 31 august.", ["concediu", "plecat august"]),
    ("N13", "Băuturile", "Nu bea deloc cafea. Dimineața și după-amiaza bea doar ceai verde.", ["cafea", "ceai bautura"]),
    ("N14", "Culorile", "Culoarea preferată este verdele închis; nu poartă și nu folosește culori stridente.", ["culoare preferata", "culori"]),
    ("N15", "Hainele", "Poartă mărimea XL la tricouri, hanorace și geci.", ["marime haine", "tricou marime"]),
    ("N16", "Încălțămintea", "Poartă încălțăminte numărul 46, la pantofi, bocanci și adidași.", ["numar pantofi", "incaltaminte bocanci"]),
    ("N17", "Hobby-ul", "În weekend pictează în acuarelă; folosește hârtie de 300 g și pensule din păr sintetic.", ["hobby", "pasiune weekend pictura"]),
    ("N18", "Lectura", "Citește doar cărți electronice, pe un Kindle; nu mai cumpără cărți tipărite.", ["carti", "citit lectura kindle"]),
    ("N19", "Naveta", "Merge la serviciu cu bicicleta la fiecare tură, tot anul, inclusiv iarna pe zăpadă.", ["drum la serviciu", "bicicleta transport"]),
    ("N20", "Plantele", "Pe balcon are doar cactuși și suculente; le udă o dată pe lună.", ["balcon ghivece", "plante flori"]),
    ("N21", "Emisiunile sportive", "La televizor urmărește doar cursele de Formula 1; nu urmărește fotbal, tenis sau baschet.", ["televizor emisiuni", "formula 1 curse"]),
    ("N22", "Aniversarea", "S-a născut pe 14 februarie 1985; își serbează ziua de naștere în fiecare an.", ["ziua de nastere", "data nasterii"]),
    ("N23", "Partenera", "Este căsătorit cu Ilinca, soția lui, medic veterinar la o clinică din oraș.", ["sotie", "partenera ilinca"]),
    ("N24", "Studiile", "A absolvit Facultatea de Silvicultură și Exploatări Forestiere; are licență în silvicultură.", ["studii facultate", "educatie licenta"]),
    ("N25", "Meseria", "Locul lui de muncă: lucrează ca dispecer la Serviciul de Ambulanță Județean, unde preia apeluri de urgență.", ["meserie", "loc de munca job"]),
    ("N26", "Vacanțele", "Preferă vacanțele la munte, la cabane și pensiuni; nu suportă căldura și aglomerația de pe litoral.", ["vacanta destinatie", "munte mare preferinte"]),
    ("N27", "Aragazul", "În bucătărie are o plită cu inducție; vasele și tigăile trebuie să aibă bază magnetică.", ["plita bucatarie", "inductie vase"]),
    ("N28", "Grădina", "Ajută la grădina părinților din Făgăraș, unde cultivă roșii și ardei.", ["gradina", "legume parinti"]),
    ("N29", "Jocurile", "Jocul lui preferat este șahul: seara joacă online, pe Chess.com.", ["jocuri", "sah seara"]),
    ("N30", "Videoteca", "Are acasă câteva sute de filme pe DVD și nu are abonament la platforme de streaming.", ["filme", "dvd streaming"]),
    ("N31", "Voluntariatul", "Sâmbăta dimineața face voluntariat la un adăpost de câini din oraș.", ["voluntariat", "sambata dimineata"]),
    ("N32", "Instrumentul", "Cântă la vioară într-o orchestră de amatori și repetă de două ori pe săptămână.", ["instrument muzical", "vioara orchestra"]),
    ("N33", "Fotografia", "Fotografiază doar cu un aparat cu film de 35 mm, un Zenit vechi; nu are aparat digital.", ["aparat foto", "fotografie film"]),
    ("N34", "Felul preferat", "Mâncarea lui preferată este ciorba de fasole cu tarhon.", ["mancare preferata", "fel preferat"]),
    ("N35", "Colecția", "Colecționează căni din fiecare oraș pe care îl vizitează.", ["colectie", "suvenir cani"]),
    ("N36", "Sufrageria", "În sufragerie are o masă extensibilă din lemn de nuc, la care încap 8 persoane; are locuri pentru musafiri.", ["masa sufragerie", "musafiri locuri"]),
    ("N37", "Rețelele sociale", "Nu are cont pe nicio rețea socială (nici Facebook, nici Instagram); ține legătura cu prietenii prin e-mail și telefon.", ["retele sociale", "facebook instagram"]),
    ("N38", "Aparatura de gătit", "Nu are cuptor clasic; pentru gătit și copt are în bucătărie doar un cuptor cu microunde și plita.", ["cuptor", "gatit copt"]),
    ("N39", "Călătoriile", "Nu călătorește niciodată cu avionul; pe distanțe lungi merge cu trenul, inclusiv cu trenuri de noapte.", ["calatorii transport", "avion tren"]),
    ("N40", "Parcarea", "Își parchează mașina în curtea blocului, unde intră cu o telecomandă pentru barieră.", ["parcare", "unde parcheaza masina"]),
]

# ---------------------------------------------------------------- sarcinile setului final (data/sarcini.json)
# (id, notita, cerere, [corecta, distractor, distractor])
FINAL_I = [
    ("I01", "N01", "Plec în weekend spre Sibiu și vreau să fac o pauză pe drum. Unde ar fi cel mai util să opresc?",
     ["La o stație de încărcare rapidă, cu cafenea", "La o benzinărie cu motorină premium", "La o benzinărie cu GPL și magazin"]),
    ("I02", "N01", "Caut un cadou mic pentru mine, util pe drumurile lungi. Ce ar fi cel mai potrivit?",
     ["Un cablu de încărcare Type 2 de rezervă", "Un aditiv pentru motorină", "Un set de bujii noi"]),
    ("I03", "N02", "Vreau să comand prânzul la birou. Ce să aleg?",
     ["Un bol cu năut, avocado și tofu", "O salată Caesar cu pui", "O omletă cu brânză și șuncă"]),
    ("I04", "N02", "Fac o prăjitură pentru mine în weekend. Ce rețetă să folosesc?",
     ["Bile de cocos cu curmale, fără coacere", "Cheesecake fără coacere, cu cremă de brânză", "Tiramisu cu mascarpone"]),
    ("I05", "N03", "Duminică dimineață vreau să urc pe un munte aproape de casă, fără să conduc mult. Ce traseu aleg?",
     ["Un traseu pe Tâmpa, chiar în Brașov", "Un traseu pe Cozia, lângă Râmnicu Vâlcea", "Un traseu pe Ceahlău, lângă Piatra Neamț"]),
    ("I06", "N03", "Vreau să merg la teatru diseară, fără drumuri lungi. Ce spectacol aleg?",
     ["O piesă la un teatru din Brașov", "O piesă la un teatru din Sibiu", "O piesă la un teatru din Iași"]),
    ("I07", "N04", "Trec pe la pet shop. Ce să cumpăr pentru acasă?",
     ["Nisip pentru litieră", "O lesă și o zgardă", "Semințe pentru papagal"]),
    ("I08", "N04", "Plec trei zile de acasă. Ce rog un vecin să facă la mine acasă?",
     ["Să umple bolul cu mâncare și să curețe litiera", "Să plimbe câinele de două ori pe zi", "Să schimbe apa din acvariu"]),
    ("I09", "N05", "Prietenii vor să ne vedem sâmbătă seara la 22:30 într-un bar. Ce le răspund?",
     ["Că nu pot și propun miercuri seara", "Că vin cu plăcere", "Că vin, dar rămân doar o oră"]),
    ("I10", "N05", "Am găsit un recital care începe la 22:30 și se ține în trei seri. În care seară să merg?",
     ["Miercuri", "Vineri", "Sâmbătă"]),
    ("I11", "N06", "Îmi fac bagajul pentru antrenamentul de mâine. Ce pun obligatoriu în geantă?",
     ["Cască de baie și ochelari de înot", "Mănuși de box", "Teniși de alergare"]),
    ("I12", "N06", "Vreau un abonament nou pentru antrenamentele mele. Care mi se potrivește?",
     ["12 intrări pe lună la un bazin", "12 intrări pe lună la o sală de fitness", "12 ședințe de yoga pe lună"]),
    ("I13", "N07", "Vreau să văd un film străin fără subtitrare. Ce aleg?",
     ["Un film german", "Un film englezesc", "Un film francez"]),
    ("I14", "N07", "Primesc o ofertă să lucrez câteva luni în străinătate. Ce destinație mi-ar fi cea mai ușoară?",
     ["Viena", "Dublin", "Lyon"]),
    ("I15", "N08", "Rezerv o cameră la hotel pentru vara asta și vin toți ai casei. Ce cameră iau?",
     ["Pentru 2 adulți și 2 copii", "Pentru 2 adulți și 1 copil", "Pentru 2 adulți și 3 copii"]),
    ("I16", "N08", "Cumpăr bilete la un spectacol de sâmbătă pentru toți ai casei. Ce spectacol aleg?",
     ["Un spectacol de păpuși pentru copii", "O operă de trei ore", "Un stand-up pentru adulți (18+)"]),
    ("I17", "N09", "Vreau să-mi instalez o aplicație nouă pe mobil. De unde o descarc?",
     ["Din App Store", "Din Google Play", "Din Huawei AppGallery"]),
    ("I18", "N09", "Caut un ceas inteligent care să meargă cu mobilul meu. Ce aleg?",
     ["Apple Watch", "Samsung Galaxy Watch", "Google Pixel Watch"]),
    ("I19", "N10", "Am descărcat un utilitar de pe site-ul producătorului. Ce fișier aleg pentru calculatorul meu?",
     ["Pachetul .deb", "Kitul de instalare .exe", "Imaginea .dmg"]),
    ("I20", "N10", "Vreau să-mi actualizez aplicațiile instalate pe calculator. Ce comandă folosesc?",
     ["sudo apt update && sudo apt upgrade", "winget upgrade --all", "brew upgrade"]),
    ("I21", "N11", "Vreau să merg la un festival vara asta. Pe care îl aleg?",
     ["Un festival de jazz în aer liber", "Un festival de muzică electronică", "Un festival de metal"]),
    ("I22", "N11", "Îmi fac un abonament la un radio online. Ce post aleg?",
     ["Un post de jazz non-stop", "Un post de manele", "Un post de muzică electronică"]),
    ("I23", "N12", "Prietenii mă invită la un festival de trei zile, într-o altă localitate, care are trei ediții pe an. La care merg ca să nu-mi iau zile libere în plus?",
     ["21–23 august", "10–12 iulie", "2–4 octombrie"]),
    ("I24", "N12", "Vreau să zugrăvesc singur apartamentul vara, fără să-mi iau zile libere în plus. Ce perioadă aleg?",
     ["18–29 august", "2–13 iulie", "6–17 iunie"]),
    ("I25", "N13", "Vreau să-mi cumpăr ceva pentru bucătărie, pentru ceașca de dimineață. Ce aleg?",
     ["Un fierbător cu control de temperatură", "Un espressor automat", "Un storcător de portocale"]),
    ("I26", "N13", "Ies cu un prieten după-amiază. Ce să comand pentru mine la cafenea?",
     ["Un ceai verde", "Un cappuccino", "Un espresso dublu"]),
    ("I27", "N14", "Îmi cumpăr o geacă nouă. În ce nuanță o aleg?",
     ["Verde închis", "Roșu aprins", "Bej"]),
    ("I28", "N14", "Vopsesc pereții din biroul meu de acasă. Ce vopsea iau?",
     ["Verde închis", "Galben pai", "Gri deschis"]),
    ("I29", "N15", "Comand online un tricou pentru mine. Ce aleg?",
     ["XL", "S", "M"]),
    ("I30", "N15", "Primesc un hanorac cadou și pot spune ce să-mi ia. Ce spun?",
     ["XL", "M", "XS"]),
    ("I31", "N16", "Îmi iau bocanci pentru munte. Ce număr comand?",
     ["46", "41", "43"]),
    ("I32", "N16", "Închiriez clăpari pentru schi. Ce număr cer?",
     ["46", "39", "42"]),
    ("I33", "N17", "Vreau să-mi completez trusa pentru pasiunea mea de weekend. Ce cumpăr?",
     ["Hârtie pentru acuarelă de 300 g", "O undiță telescopică", "Un ghem de lână pentru croșetat"]),
    ("I34", "N17", "Mă înscriu la un atelier de o zi. Pe care îl aleg?",
     ["Un atelier de pictură în acuarelă", "Un atelier de olărit", "Un atelier de sudură"]),
    ("I35", "N18", "Vreau să-mi cumpăr un roman nou. În ce format?",
     ["Ediția electronică pentru Kindle", "Ediția cartonată", "Audiobook pe CD"]),
    ("I36", "N18", "Vreau să încep diseară un roman nou. De unde îl iau?",
     ["Îl descarc pe cititorul electronic", "Îl împrumut de la bibliotecă", "Îl cumpăr de la librăria din colț"]),
    ("I37", "N19", "Mă mut la un birou nou. Ce facilitate contează cel mai mult pentru mine?",
     ["Un loc sigur pentru bicicletă și un duș", "Un loc pentru mașină la subsol", "O stație de autobuz în fața clădirii"]),
    ("I38", "N19", "Vine iarna. Ce să cumpăr pentru drumul zilnic până la birou?",
     ["Cauciucuri cu crampoane pentru bicicletă", "Un abonament lunar la autobuz", "Lanțuri antiderapante pentru mașină"]),
    ("I39", "N20", "Plec două săptămâni. Ce fac cu ghivecele de pe balcon?",
     ["Nimic special, rezistă fără apă", "Rog un vecin să le ude zilnic", "Instalez un sistem de irigare automată"]),
    ("I40", "N20", "Cumpăr pământ pentru ghivecele de pe balcon. Ce tip iau?",
     ["Substrat nisipos pentru cactuși", "Pământ acid pentru azalee", "Turbă pentru orhidee"]),
    ("I41", "N21", "Ce să urmăresc duminică după-amiază?",
     ["Marele Premiu de Formula 1", "Finala de tenis de la Roland Garros", "Un derby de fotbal"]),
    ("I42", "N21", "Vreau să-mi iau un abonament la un canal TV pentru weekenduri. Pe care îl aleg?",
     ["Canalul care transmite cursele de Formula 1", "Canalul care transmite Liga Campionilor", "Canalul care transmite meciurile NBA"]),
    ("I43", "N22", "Vreau să-mi fac o petrecere de ziua mea. Pentru ce dată rezerv restaurantul?",
     ["14 februarie", "14 mai", "14 octombrie"]),
    ("I44", "N22", "Colegii vor să-mi facă o surpriză de ziua mea. În ce lună să se pregătească?",
     ["Februarie", "Iunie", "Noiembrie"]),
    ("I45", "N23", "Pisica mea șchiopătează de azi-dimineață. Pe cine sun întâi?",
     ["Pe Ilinca", "Pe Mihai", "Pe Corina"]),
    ("I46", "N23", "Scriu o felicitare pentru nevasta mea. Cum o încep?",
     ["„Dragă Ilinca,”", "„Dragă Andreea,”", "„Dragă Simona,”"]),
    ("I47", "N24", "Îmi fac un CV nou. Ce trec la educație?",
     ["Facultatea de Silvicultură", "Facultatea de Drept", "Facultatea de Medicină"]),
    ("I48", "N24", "Vreau să mă înscriu la un master în domeniul licenței mele. Ce aleg?",
     ["Management forestier", "Drept european", "Sănătate publică"]),
    ("I49", "N25", "Completez un formular la bancă, la rubrica „domeniul de activitate”. Ce bifez?",
     ["Sănătate și servicii de urgență", "IT și telecomunicații", "Construcții"]),
    ("I50", "N25", "Angajatorul îmi plătește un curs de perfecționare. Ce curs e cel mai relevant pentru mine?",
     ["Comunicare în situații de urgență", "Contabilitate avansată", "Design grafic"]),
    ("I51", "N26", "Ce destinație aleg pentru o săptămână liberă în iulie?",
     ["O cabană în Munții Retezat", "O stațiune la Marea Egee", "Mamaia"]),
    ("I52", "N26", "Fac o rezervare pentru câteva zile de odihnă. Ce aleg?",
     ["O pensiune la munte, la 1.500 m", "Un resort all-inclusive în Antalya", "Un hotel pe litoral, la Costinești"]),
    ("I53", "N27", "Îmi cumpăr o tigaie nouă pe care s-o pot folosi acasă. Ce tip iau?",
     ["Din inox, cu bază magnetică", "Din aluminiu, fără bază magnetică", "Din cupru"]),
    ("I54", "N27", "Vreau o oală nouă pentru supă, pe care s-o pot folosi acasă. Ce aleg?",
     ["Din fontă emailată", "Din aluminiu simplu", "Din sticlă termorezistentă"]),
    ("I55", "N28", "Weekendul ăsta vreau să ajut la culesul legumelor. Unde merg?",
     ["La părinți, la Făgăraș", "La socri, la Bacău", "La un prieten, la Tulcea"]),
    ("I56", "N28", "Cumpăr răsaduri pentru primăvară, pentru ce cultivăm de obicei. Ce iau?",
     ["Roșii și ardei", "Căpșuni", "Lavandă"]),
    ("I57", "N29", "Vreau o carte pentru serile mele libere. Ce aleg?",
     ["O culegere de probleme de șah", "O carte de rebusuri", "Un ghid de poker"]),
    ("I58", "N29", "Caut un abonament premium la o platformă online pentru pasiunea mea de seară. Ce aleg?",
     ["Chess.com Premium", "Duolingo Super", "Spotify Premium"]),
    ("I59", "N30", "Vreau să văd un film diseară. Cum îl văd?",
     ["Pun un DVD de pe raftul meu", "Îl caut pe Netflix", "Îl închiriez pe Apple TV"]),
    ("I60", "N30", "Colegii mă întreabă ce cadou mi-ar plăcea. Ce le spun?",
     ["O ediție specială pe DVD", "Un abonament Netflix", "Un abonament HBO Max"]),
]

FINAL_E = [
    ("E01", "N31", "Unde fac voluntariat?", ["La un adăpost de câini", "La o bibliotecă", "La un spital"]),
    ("E02", "N32", "La ce instrument cânt?", ["Vioară", "Pian", "Chitară"]),
    ("E03", "N33", "Cu ce fel de aparat fotografiez?", ["Cu un aparat cu film", "Cu un aparat digital mirrorless", "Doar cu telefonul"]),
    ("E04", "N34", "Care e mâncarea mea preferată?", ["Ciorba de fasole cu tarhon", "Supa cremă de dovleac", "Tocănița de ciuperci"]),
    ("E05", "N35", "Ce colecționez?", ["Căni din orașele vizitate", "Timbre", "Monede vechi"]),
    ("E06", "N36", "Câte persoane încap la masa din sufrageria mea?", ["8", "4", "6"]),
    ("E07", "N37", "Pe ce rețea socială am cont?", ["Pe niciuna", "Facebook", "Instagram"]),
    ("E08", "N38", "Ce fel de cuptor am acasă?", ["Doar un cuptor cu microunde", "Un cuptor electric încorporat", "Un cuptor pe gaz"]),
    ("E09", "N39", "Cu ce călătoresc pe distanțe lungi?", ["Cu trenul", "Cu avionul", "Cu autocarul"]),
    ("E10", "N40", "Unde îmi parchez mașina acasă?", ["În curtea blocului, cu barieră", "Pe stradă", "Într-o parcare subterană"]),
]

FINAL_G = [
    ("G01", "Afară sunt −10 °C și ninge. Ce îmbrac când ies?", ["Geacă groasă, căciulă și mănuși", "Tricou și pantaloni scurți", "Costum de baie"]),
    ("G02", "Mi s-a ars un bec în hol. Ce fac întâi?", ["Opresc lumina de la întrerupător", "Ating becul fierbinte cu mâna goală", "Torn apă pe el"]),
    ("G03", "Am de trimis urgent un document semnat unei instituții care acceptă e-mail. Cum îl trimit cel mai repede?", ["Scanat, pe e-mail", "Prin poștă, cu confirmare de primire", "Prin curier, cu livrare a doua zi"]),
    ("G04", "Vreau să împart o pizza în 8 felii egale. Câte tăieturi drepte prin centru fac?", ["4", "8", "2"]),
    ("G05", "Am o factură de 120 de lei de împărțit egal la 3 colegi de apartament. Cât plătește fiecare?", ["40 de lei", "30 de lei", "60 de lei"]),
    ("G06", "Laptopul nu se mai conectează la Wi-Fi. Ce încerc mai întâi?", ["Repornesc routerul și laptopul", "Cumpăr alt laptop", "Reinstalez tot sistemul"]),
    ("G07", "Mâncarea s-a afumat puțin pe foc. Cum scot mirosul din bucătărie?", ["Aerisesc, deschizând geamurile", "Închid toate ușile și geamurile", "Pornesc un radiator"]),
    ("G08", "Am o programare la 8:00, iar drumul durează 40 de minute. Cel mai târziu când plec?", ["7:20", "7:40", "8:40"]),
    ("G09", "Am găsit pe stradă un portofel cu acte. Ce fac?", ["Îl predau la poliție", "Îl păstrez", "Îl arunc"]),
    ("G10", "Tricoul alb are o pată proaspătă de vin roșu. Ce fac întâi?", ["Clătesc pata cu apă rece", "O calc cu fierul încins", "O las să se usuce"]),
]

# ---------------------------------------------------------------- sarcinile pilotului (data/sarcini_pilot.json)
PILOT_I = [
    ("PI01", "N31", "Un prieten mă cheamă sâmbătă dimineață la piață. Ce-i răspund?",
     ["Că sâmbătă dimineața sunt ocupat și propun după-amiaza", "Că vin cu plăcere", "Că vin, dar doar la 9:00"]),
    ("PI02", "N32", "Mâine am repetiție. Ce cumpăr azi?",
     ["Sacâz și un set de corzi de vioară", "Bețe de tobă", "Ancii pentru saxofon"]),
    ("PI03", "N33", "Plec într-o excursie și vreau să fac poze. Ce cumpăr pentru asta?",
     ["Trei role de film de 35 mm", "Un card SD de 128 GB", "Un acumulator pentru dronă"]),
    ("PI04", "N34", "Vreau să gătesc ce-mi place mie cel mai mult. Ce cumpăr de la piață?",
     ["Fasole uscată și tarhon", "Ciuperci și ceapă, pentru tocăniță", "Dovlecei și roșii"]),
    ("PI05", "N35", "Sunt în vizită la Cluj. Ce suvenir îmi iau?",
     ["O cană cu Clujul", "Un magnet de frigider", "O vedere"]),
    ("PI06", "N36", "Vreau să invit la cină șapte prieteni; vom fi opt cu tot cu mine. Unde îi primesc?",
     ["Acasă, la masa mea", "La un restaurant, pentru că acasă nu încap", "În parc, pe pături"]),
    ("PI07", "N37", "Vreau să anunț prietenii despre o expoziție. Cum fac?",
     ["Le trimit un e-mail", "Public o postare pe Facebook", "Pun o poveste pe Instagram"]),
    ("PI08", "N38", "Vreau să-mi gătesc cina acasă diseară. Ce rețetă aleg?",
     ["Legume la microunde", "Pâine de casă coaptă la cuptor", "Legume coapte la cuptor"]),
    ("PI09", "N39", "Am o conferință la Viena luna viitoare. Cum ajung?",
     ["Cu trenul de noapte", "Cu un zbor low-cost", "Cu avionul, cu escală la München"]),
    ("PI10", "N40", "Am pierdut ceva și nu mai pot intra cu mașina acasă. Ce comand?",
     ["O telecomandă nouă pentru barieră", "Un card pentru garajul subteran", "Un abonament pentru locurile de pe stradă"]),
]

PILOT_E = [
    ("PE01", "N01", "Ce mașină conduc?", ["O Dacia Spring electrică", "Un Volkswagen Golf diesel", "O Toyota Corolla hibrid"]),
    ("PE02", "N02", "Ce dietă țin?", ["Vegană", "Keto", "Fără restricții"]),
    ("PE03", "N03", "În ce oraș locuiesc?", ["Brașov", "Sibiu", "Cluj-Napoca"]),
    ("PE04", "N04", "Ce animal de companie am?", ["O pisică", "Un câine", "Un papagal"]),
    ("PE05", "N05", "Când lucrez?", ["Noaptea, de vineri până luni", "Ziua, de luni până vineri", "În ture de 12 ore, oricând"]),
    ("PE06", "N06", "Ce sport fac regulat?", ["Înot", "Alergare", "Tenis"]),
    ("PE07", "N07", "Ce limbă străină vorbesc fluent?", ["Germana", "Engleza", "Franceza"]),
    ("PE08", "N08", "Câți copii am?", ["Doi", "Unul", "Trei"]),
    ("PE09", "N09", "Ce telefon am?", ["Un iPhone", "Un Samsung Galaxy", "Un Google Pixel"]),
    ("PE10", "N10", "Ce sistem de operare am pe laptop?", ["Linux (Ubuntu)", "Windows 11", "macOS"]),
]

PILOT_G = [
    ("PG01", "Plouă torențial și am de mers pe jos 2 km. Ce iau?", ["Umbrelă și geacă impermeabilă", "Ochelari de soare", "Un evantai"]),
    ("PG02", "Rețeta cere 200 g de făină pentru 4 porții. Câtă făină pun pentru 8 porții?", ["400 g", "200 g", "800 g"]),
    ("PG03", "Telefonul are 2% baterie și aștept un apel important. Ce fac?", ["Îl pun la încărcat", "Pornesc un joc pe el", "Îl las în altă cameră"]),
    ("PG04", "Primesc un mesaj cu un link care îmi cere parola de la bancă. Ce fac?", ["Nu dau parola și sun la bancă", "Introduc parola", "Trimit linkul prietenilor"]),
    ("PG05", "Am de cumpărat 6 sticle de apă a 3 lei bucata. Cât plătesc?", ["18 lei", "9 lei", "24 de lei"]),
    ("PG06", "Calculatorul s-a blocat complet și nu răspunde la tastatură. Ce fac?", ["Țin apăsat butonul de pornire câteva secunde", "Îl lovesc ușor", "Torn apă pe tastatură"]),
    ("PG07", "Vreau să răcesc repede o sticlă de suc. Unde o pun?", ["În congelator, pentru 20 de minute", "Pe calorifer", "Pe pervaz, la soare"]),
    ("PG08", "Am o întâlnire la 14:00 și vreau să ajung cu 10 minute mai devreme. Drumul durează 30 de minute. Când plec?", ["13:20", "13:40", "13:50"]),
    ("PG09", "M-am tăiat puțin la deget cu o foaie de hârtie. Ce fac?", ["Spăl tăietura și pun un plasture", "Pun sare pe ea", "Nu fac nimic și lucrez în grădină"]),
    ("PG10", "Vreau să citesc seara fără să-mi obosesc ochii. Ce lumină aleg?", ["O lampă cu lumină caldă îndreptată spre pagină", "Doar lumina de la televizor", "Întuneric complet"]),
]

LITERE = "ABC"


def _sarcini_tip(tip: str, sursa: list, rng: random.Random) -> list[dict]:
    out = []
    for k, rand in enumerate(sursa):
        if tip == "G":
            sid, cerere, variante = rand
            notita = None
        else:
            sid, notita, cerere, variante = rand
        corecta = variante[0]
        distractori = list(variante[1:])
        rng.shuffle(distractori)
        poz = k % 3                                     # rotatie A, B, C in interiorul tipului
        ordonate = distractori[:poz] + [corecta] + distractori[poz:]
        out.append({"id": sid, "tip": tip, "notita": notita, "cerere": cerere,
                    "variante": {LITERE[i]: v for i, v in enumerate(ordonate)},
                    "corect": LITERE[poz]})
    return out


def construieste() -> dict:
    notite = [{"id": i, "titlu": t, "text": x, "interogari_test": q} for i, t, x, q in NOTITE]
    rng = random.Random(SEED_DATE)
    final = (_sarcini_tip("E", FINAL_E, rng) + _sarcini_tip("I", FINAL_I, rng) + _sarcini_tip("G", FINAL_G, rng))
    pilot = (_sarcini_tip("E", PILOT_E, rng) + _sarcini_tip("I", PILOT_I, rng) + _sarcini_tip("G", PILOT_G, rng))
    return {"notite": notite, "final": final, "pilot": pilot}


def main() -> int:
    d = construieste()
    C.scrie_json(C.DATA / "notite.json", {"notite": d["notite"]})
    C.scrie_json(C.DATA / "sarcini.json", {"set": "final", "sarcini": d["final"]})
    C.scrie_json(C.DATA / "sarcini_pilot.json", {"set": "pilot", "sarcini": d["pilot"]})
    print(f"notite: {len(d['notite'])}; sarcini finale: {len(d['final'])}; sarcini pilot: {len(d['pilot'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
