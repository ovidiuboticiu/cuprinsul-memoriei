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

