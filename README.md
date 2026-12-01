# Cuprinsul memoriei

**Ajută un agent AI local să-și consulte memoria dacă vede în prompt doar titlurile notițelor?**

Un agent cu memorie externă găsește o informație doar dacă decide s-o caute. Experimentul testează, pe modele locale mici (Qwen3.5 4B și 9B, rulate pe procesor în LM Studio), dacă un cuprins scurt (doar titlurile celor 40 de notițe) ajută agentul să caute și să găsească informația potrivită, mai ales când nevoia de memorie nu e spusă explicit. Cuprinsul se compară cu o simplă reamintire că memoria există, cu unealta de căutare singură și cu un reper în care notița relevantă e dată direct.

Experimentul nu studiază uitarea din antrenare: informația există mereu în memoria externă, iar întrebarea este dacă agentul ajunge la ea.

**Stare:** protocol și cod corectate după auditul unic; urmează pilotul. Până la înghețare, protocolul este un proiect de preînregistrare. Detaliile sunt în [PROTOCOL.md](PROTOCOL.md).

## Structura

- `PROTOCOL.md` – întrebarea, designul, regulile de decizie, procesul și limitele;
- `scripts/` – codul (Python, doar biblioteca standard) și testele automate;
- `data/` – memoria fictivă, sarcinile, planurile și, după rulare, jurnalele;
- `rezultate/` – rapoartele pilotului și analiza (după rulare).

Comenzile sunt în secțiunea 12 a protocolului.

## Despre realizare

Cercetare independentă, asistată de AI: întrebarea, designul, deciziile, rularea și interpretarea aparțin autorului; Claude a construit protocolul și codul, iar Codex face auditul unic. Rezultatele nu au trecut printr-o evaluare inter pares umană.

## Summary

*Does a small local AI agent consult its memory more often if its system prompt shows only the titles of the stored notes?* This experiment (a preregistration draft until the protocol is frozen) compares four conditions on Qwen3.5 4B and 9B (LM Studio, CPU only): a memory-search tool alone; the tool plus a generic reminder; the reminder plus a table of contents of the 40 note titles; and the reminder plus the relevant note given directly. The primary measure is “correct letter with the target note present in the search results”, on 60 requests whose need for memory is implicit. All materials are in Romanian. Independent research, done with AI rather than by AI.
