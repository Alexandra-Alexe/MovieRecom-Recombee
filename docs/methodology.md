# Sistem hibrid de recomandare de filme cu Recombee și LLM

## 1. Obiectivul proiectului

Dezvoltarea unui sistem hibrid de recomandare de filme bazat pe Recombee, prin combinarea informațiilor colaborative cu metadatele originale și atributele semantice generate de un model lingvistic.

Proiectul urmărește completarea metadatelor disponibile și tratarea problemelor de user cold-start și item cold-start.

## 2. Dataset și selecția subsetului

Proiectul utilizează MovieLens 32M, care conține 87.585 de filme, 32.000.204 ratinguri și 2.000.072 de înregistrări de tip tag.

Analiza exploratorie a evidențiat o distribuție dezechilibrată a popularității: mediana numărului de ratinguri per film este 5, iar 36.262 de filme nu au taguri.

Pentru reducerea volumului de date, a fost selectat un subset de 5.000 de filme prin eșantionare aleatorie stratificată proporțională, utilizând două criterii:

- Ratingul mediu al filmului.
- Popularitatea, exprimată prin numărul de ratinguri.

Pragul minim de 10 ratinguri per film a determinat o populație eligibilă de 31.961 de filme. Acesta reprezintă un compromis între diversitatea catalogului și disponibilitatea interacțiunilor necesare filtrării colaborative.

Selecția utilizează `random_state=42`, iar identificatorii filmelor sunt salvați pentru reproductibilitate.

## 3. Validarea subsetului

| Indicator | Valoare |
|---|---:|
| Filme | 5.000 |
| Utilizatori | 200.496 |
| Ratinguri | 5.143.803 |
| Înregistrări de tip tag | 304.605 |
| Filme fără taguri | 557 |
| Filme fără an identificat | 24 |
| Filme fără genuri specificate | 110 |

Distribuția ratingurilor medii:

| Categorie | Populație eligibilă (%) | Subset (%) |
|---|---:|---:|
| Foarte slab cotate | 0,38 | 0,38 |
| Slab cotate | 10,07 | 10,04 |
| Mediu cotate | 63,08 | 63,10 |
| Bine cotate | 26,47 | 26,48 |
| Foarte bine cotate | 0,00 | 0,00 |

Diferența maximă dintre distribuțiile ratingurilor medii este de 0,03 puncte procentuale la precizia de raportare utilizată, iar pentru distribuția genurilor este de aproximativ 0,58 puncte procentuale.

Numărul mediu de filme evaluate per utilizator este 25,66, cu o mediană de 12.

Graficele rezultate din analiza datelor sunt disponibile în `reports/figures/`.

## 4. Îmbogățirea semantică

### Model și configurare

A fost utilizat Google Gemini 2.5 Flash datorită eficienței procesării și suportului pentru răspunsuri JSON structurate.

Modelul primește titlul, anul lansării, genurile și tagurile originale ale filmului. Ratingurile și indicatorii de popularitate nu sunt incluși în prompt.

Sunt generate șapte categorii semantice:

- `themes` — teme narative și conceptuale;
- `tone` — atmosferă emoțională;
- `style` — stil cinematografic și narativ;
- `pace` — ritm narativ;
- `setting` — context geografic, istoric sau ficțional;
- `audience` — interesele publicului potențial;
- `keywords` — concepte semantice distinctive.

Configurația utilizează temperatura 0,2 și maximum cinci atribute per categorie, în limba engleză.

Modelul este instruit să evite informațiile nejustificate și să returneze categorii goale în caz de incertitudine.

### Generarea și validarea atributelor

Generarea a fost realizată inițial pe un subset pilot de 30 de filme, dintre care 20 cu taguri originale și 10 fără taguri.

După validarea structurii răspunsurilor, celelalte 4.970 de filme au fost procesate prin Gemini Batch API, utilizând aceeași configurație.

Atributele au fost normalizate textual și deduplicate.

| Indicator | Valoare |
|---|---:|
| Filme în catalogul final | 5.000 |
| Filme cu atribute semantice generate | 4.993 |
| Filme fără atribute semantice generate | 7 |
| Acoperire semantică | 99,86% |
| Media atributelor distincte per film | 25,77 |

Filmele fără atribute generate au fost păstrate în catalog, utilizând metadatele originale disponibile.

Catalogul rezultat este salvat în `movies_enriched.csv`.

## 5. Selecția interacțiunilor și integrarea Recombee

Catalogul celor 5.000 de filme a fost importat în Recombee împreună cu metadatele originale și atributele semantice.

Având în vedere volumul ratingurilor disponibile și limitele platformei, au fost selectate 80.000 de ratinguri pentru componenta colaborativă.

Selecția a urmărit extinderea acoperirii catalogului prin:

- Selectarea utilizatorilor cu istorice cuprinse între 10 și 100 de ratinguri aferente catalogului.
- Calcularea frecvenței fiecărui film în istoricul utilizatorilor eligibili.
- Prioritizarea utilizatorilor care au evaluat filme mai rar întâlnite, utilizând media inverselor frecvențelor acestora.
- Păstrarea istoricului complet aferent catalogului pentru fiecare utilizator selectat, în limita volumului stabilit.

| Indicator | Valoare |
|---|---:|
| Ratinguri selectate | 80.000 |
| Utilizatori selectați | 2.122 |
| Filme acoperite | 4.708 |
| Acoperirea catalogului | 94,16% |
| Filme candidate pentru item cold-start | 292 |

Ratingurile MovieLens au fost transformate din intervalul [0,5; 5] în intervalul [-1; 1], conform formatului Recombee:

`normalized_rating = (rating - 2.75) / 2.25`

Timestampurile originale ale interacțiunilor au fost păstrate.

Selecția exactă a ratingurilor este disponibilă în `recombee_ratings.csv`.

## 6. Strategii cold-start

### 6.1. User cold-start

Pentru utilizatorii fără istoric de interacțiuni, recomandările se bazează pe popularitatea și calitatea evaluată a filmelor.

Au fost calculate și integrate în Recombee trei proprietăți:

- `avg_rating` — media aritmetică a ratingurilor acordate fiecărui film.
- `rating_count` — numărul total de ratinguri primite de fiecare film.
- `weighted_rating` — scorul Bayesian ponderat.

Scorul Bayesian este calculat conform formulei:

`WR = (v × R + m × C) / (v + m)`

unde:

- `R` reprezintă ratingul mediu al filmului;
- `v` reprezintă numărul ratingurilor filmului;
- `C` reprezintă media globală ponderată a ratingurilor;
- `m` reprezintă percentila 75 a numărului de ratinguri per film.

Valorile obținute pentru catalogul selectat sunt:

- `C = 3,554408`
- `m = 288,25`

Media globală este calculată prin ponderarea ratingului mediu al fiecărui film cu numărul său de evaluări.

Utilizarea percentilei 75 permite reducerea influenței mediilor calculate pe baza unui număr mic de ratinguri.

Statisticile sunt calculate folosind toate cele 5.143.803 ratinguri aferente catalogului selectat, deoarece subsetul importat în Recombee a fost construit pentru acoperirea catalogului, nu pentru reproducerea distribuției originale a popularității.

Recomandările sunt generate direct în Recombee, prin logica `recombee:custom-sort`, utilizând proprietatea `weighted_rating` pentru ordonarea descrescătoare a filmelor.

### 6.2. Item cold-start

Pentru filmele fără ratinguri importate, sistemul utilizează similaritatea bazată pe proprietățile disponibile în catalog.

Cele 292 de filme candidate pentru item cold-start au rezultat natural în urma selecției interacțiunilor, fără excluderea artificială a unor filme.

| Indicator | Valoare |
|---|---:|
| Filme candidate pentru item cold-start | 292 |
| Filme cu taguri originale | 238 |
| Filme cu atribute Gemini | 291 |
| Filme fără taguri originale, dar cu atribute Gemini | 54 |

Recomandările de filme similare sunt generate prin logica Recombee `recombee:similar-properties`.

Atributele semantice completează informațiile descriptive disponibile, inclusiv în situațiile în care filmele nu dispun de taguri originale MovieLens.

## 7. Validarea funcțională

Validarea urmărește funcționarea mecanismelor de recomandare prin scenarii reprezentative.

Pentru user cold-start, recomandările generate de Recombee au coincis cu ordinea descrescătoare a scorurilor Bayesian calculate pentru catalog.

Pentru item cold-start, au fost analizate două scenarii:

- **Big Bully (1996)** — film cu taguri originale și atribute semantice Gemini.
- **The Star Maker (1995)** — film fără taguri originale, dar cu atribute semantice Gemini.

În ambele cazuri au fost generate recomandări de filme similare, cu suprapuneri observabile la nivelul genurilor și atributelor semantice.

În cazul filmului The Star Maker, toate cele zece recomandări au prezentat cel puțin un gen și un atribut semantic comun cu filmul de referință.

Validarea are caracter funcțional și calitativ, fiind orientată către demonstrarea scenariilor de utilizare.

## 8. Limitări

- Pragul minim de 10 ratinguri introduce un bias de selecție. Subsetul reflectă populația eligibilă, nu întregul catalog MovieLens.
- Selecția interacțiunilor favorizează acoperirea catalogului și nu reproduce distribuția originală a ratingurilor.
- Atributele generate de LLM pot conține redundanțe, inconsistențe sau informații inexacte.
- Statisticile de popularitate reflectă datele istorice MovieLens.
- Validarea funcțională nu cuantifică acuratețea predictivă sau contribuția individuală a atributelor generate de LLM.
