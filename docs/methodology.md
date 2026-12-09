# Sistem hibrid de recomandare de filme cu Recombee și LLM

## 1. Obiectivul proiectului

Evaluarea impactului atributelor semantice generate de un model lingvistic asupra performanței unui sistem hibrid de recomandare bazat pe Recombee.

Se urmărește combinarea informațiilor descriptive despre filme cu interacțiunile utilizatorilor, precum și atenuarea problemelor asociate metadatelor incomplete și fenomenului cold-start.

## 2. Dataset și selecția subsetului

Proiectul utilizează MovieLens 32M, care conține 87.585 de filme, 32.000.204 ratinguri și 2.000.072 de înregistrări de tip tag.

Analiza exploratorie a evidențiat o distribuție dezechilibrată a popularității: mediana numărului de ratinguri per film este 5, iar 36.262 de filme nu au taguri.

Pentru reducerea complexității computaționale, a fost selectat un subset de 5.000 de filme prin eșantionare aleatorie stratificată proporțională, utilizând:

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

Numărul mediu de filme evaluate per utilizator este 25,66, cu o mediană de 12. Aproximativ 85,35% dintre utilizatori au evaluat cel puțin cinci filme.

Graficele rezultate sunt disponibile în `reports/figures/`.

## 4. Îmbogățirea semantică

### Model și configurare

A fost selectat Google Gemini 2.5 Flash datorită costului redus, suportului pentru răspunsuri JSON structurate și rezultatelor comparabile obținute anterior cu GPT, Gemini și Claude într-o cercetare preliminară.

Alegerea este pragmatică și nu presupune superioritatea modelului față de alternative.

Modelul primește titlul, anul lansării, genurile și tagurile originale ale filmului, limitate la 30 de taguri și 1.500 de caractere. Ratingurile și indicatorii de popularitate nu sunt incluși în prompt.

Sunt generate șapte categorii semantice:

- `themes` — teme narative și conceptuale;
- `tone` — atmosferă emoțională;
- `style` — stil cinematografic și narativ;
- `pace` — ritm narativ;
- `setting` — context geografic, istoric sau ficțional;
- `audience` — interesele publicului potențial;
- `keywords` — concepte semantice distinctive.

Configurația utilizează temperatura 0,2, thinking dezactivat, maximum 1.024 de tokeni de ieșire și maximum cinci atribute per categorie, în limba engleză.

Modelul este instruit să evite informațiile nejustificate și să returneze categorii goale în caz de incertitudine.

### Experiment pilot și procesare completă

Pilotul a inclus 30 de filme, dintre care 20 cu taguri originale și 10 fără taguri, selectate reproductibil cu seed-ul 42.

Toate răspunsurile pilotului au fost valide structural, cu o medie de 26,37 atribute distincte per film.

Celelalte 4.970 de filme au fost procesate prin Gemini Batch API, utilizând același model, prompt și parametri de generare.

### Rezultate finale

| Indicator | Valoare |
|---|---:|
| Filme în datasetul final | 5.000 |
| Filme cu atribute generate | 4.993 |
| Răspunsuri valide, fără atribute | 5 |
| Răspunsuri blocate de filtrele Gemini | 2 |
| Acoperire semantică | 99,86% |
| Media atributelor distincte per film | 25,77 |
| Deviația standard | 3,70 |
| Tokeni de intrare | 1.381.155 |
| Tokeni de ieșire | 1.101.794 |
| Cost total estimat | 1,593751 USD |

Filmele fără atribute sunt păstrate în catalog, fără completarea artificială a caracteristicilor lipsă. Coloana `enrichment_status` diferențiază răspunsurile cu atribute, răspunsurile goale și cele blocate.

Rezultatele sunt salvate în `gemini_movie_attributes.csv`, iar combinarea cu metadatele originale produce `movies_enriched.csv`, cu 5.000 de filme și 29 de coloane.

## 5. Evaluarea sistemului de recomandare

Vor fi comparate două configurații:

- **Baseline:** Recombee cu metadatele originale și interacțiunile utilizatorilor.
- **LLM-enriched:** aceeași configurație, completată cu atributele semantice Gemini.

Se propune separarea cronologică 80/20 a ratingurilor fiecărui utilizator pentru antrenare și testare, utilizând aceleași date și condiții de evaluare în ambele configurații.

Metricile propuse sunt Precision@K, Recall@K și NDCG@K.

Volumul interacțiunilor importate și configurația algoritmului vor fi stabilite în funcție de posibilitățile și limitele platformei Recombee.

Îmbunătățirea performanței reprezintă o ipoteză care urmează să fie validată experimental.

## 6. Limitări și proveniența codului

- Pragul minim de 10 ratinguri introduce un bias de selecție. Subsetul reflectă populația eligibilă, nu întregul catalog MovieLens.
- Atributele generate pot conține redundanțe, inconsistențe terminologice sau informații incorecte. Validarea structurală nu garantează corectitudinea semantică.
- Selecția filmelor utilizează statisticile întregului dataset, iar metadatele sunt tratate ca un catalog static. Evaluarea nu reprezintă o simulare istorică strictă și poate include taguri ulterioare interacțiunilor de test.
- Costurile sunt estimate pe baza consumului de tokeni, nu a facturii finale.

Proiectul reutilizează selectiv componente dezvoltate anterior în cadrul unei cercetări individuale de disertație, dar utilizează propriul subset, propriile integrări și propriile rezultate experimentale.