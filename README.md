# MovieRecom-Recombee

Sistem hibrid de recomandare de filme bazat pe Recombee și îmbogățirea semantică a metadatelor utilizând modele lingvistice (LLM).

## Obiectivul proiectului

Dezvoltarea unui sistem de recomandare de filme care combină informațiile colaborative, reprezentate de ratingurile utilizatorilor, cu informațiile despre conținutul filmelor, completate prin atribute semantice generate de inteligența artificială.

Proiectul abordează atât recomandările personalizate, cât și problemele de user cold-start și item cold-start.

## Dataset

Proiectul utilizează un subset MovieLens 32M, obținut prin eșantionare aleatorie stratificată proporțională în funcție de ratingul mediu și popularitatea filmelor. Selecția a fost realizată dintre filmele cu minimum 10 ratinguri.

| Indicator | Valoare |
|---|---:|
| Filme selectate | 5.000 |
| Utilizatori în subset | 200.496 |
| Ratinguri disponibile | 5.143.803 |
| Înregistrări de tip tag | 304.605 |
| Filme cu atribute semantice generate de AI | 4.993 |
| Acoperire semantică | 99,86% |

## Tehnologii utilizate

- Python
- Pandas, NumPy, Matplotlib, Scikit-learn
- Google Gemini 2.5 Flash
- Gemini Batch API
- Recombee API

## Metodologie

### Preprocesarea datelor

Datele MovieLens au fost analizate și preprocesate pentru construirea unui catalog de 5.000 de filme, păstrând diversitatea categoriilor de rating și popularitate din populația eligibilă.

Metadatele originale includ titlul, anul lansării, genurile și tagurile asociate filmelor.

### Îmbogățirea semantică

Metadatele filmelor au fost completate utilizând Gemini 2.5 Flash, prin generarea a șapte categorii de atribute semantice:

- `themes` — teme narative și conceptuale;
- `tone` — atmosfera emoțională;
- `style` — stilul cinematografic;
- `pace` — ritmul narativ;
- `setting` — cadrul acțiunii;
- `audience` — interesele publicului potențial;
- `keywords` — concepte semantice distinctive.

Atributele au fost generate în format JSON structurat, validate și integrate în catalogul final.

### Integrarea Recombee

Catalogul de filme și metadatele aferente au fost importate în Recombee.

Pentru componenta colaborativă au fost selectate 80.000 de ratinguri, urmărind o acoperire cât mai extinsă a catalogului, în limitele resurselor disponibile.

Selecția acoperă 4.708 filme, reprezentând 94,16% din catalog.

Ratingurile au fost normalizate din intervalul [0,5; 5] în intervalul [-1; 1], păstrând timestampurile originale.

## Strategii cold-start

### User cold-start

Pentru utilizatorii fără istoric, recomandările se bazează pe popularitatea și ratingul ponderat al filmelor.

Scorul Bayesian utilizat este:

`WR = (v × R + m × C) / (v + m)`

unde:

- `R` — ratingul mediu al filmului;
- `v` — numărul ratingurilor filmului;
- `C` — media globală ponderată a ratingurilor;
- `m` — percentila 75 a numărului de ratinguri per film.

Statisticile sunt calculate pe baza tuturor ratingurilor MovieLens aferente catalogului selectat.

Recomandările sunt generate direct în Recombee, utilizând scorul ponderat pentru ordonarea filmelor.

### Item cold-start

Pentru filmele fără ratinguri importate, recomandările bazate pe conținut utilizează proprietățile disponibile în catalog, inclusiv genurile, tagurile originale și atributele semantice generate de Gemini.

Mecanismul permite generarea recomandărilor de filme similare inclusiv în cazul filmelor fără taguri originale MovieLens.

## Validarea sistemului

Validarea urmărește funcționalitatea mecanismelor de recomandare prin testarea scenariilor de utilizare și demonstrarea rezultatelor generate prin Recombee.

## Structura proiectului

- `src/` — analiza, preprocesarea și integrarea datelor;
- `src/enrichment/` — îmbogățirea semantică;
- `src/experiments/` — experimentul pilot și validarea atributelor;
- `src/cold_start/` — implementarea strategiilor cold-start;
- `data/final/` — datele finale utilizate în proiect;
- `docs/` — documentația metodologică;
- `reports/figures/` — vizualizările rezultate din analiza datelor.

## Date finale

| Fișier | Descriere |
|---|---|
| `movies_enriched.csv` | Catalogul de filme cu metadate originale și atribute semantice. |
| `ratings_subset.csv.gz` | Ratingurile disponibile pentru catalogul selectat. |
| `selected_movie_ids.csv` | Identificatorii filmelor selectate. |
| `recombee_ratings.csv` | Ratingurile selectate pentru integrarea Recombee. |
| `cold_start_items.csv` | Filmele identificate pentru scenariile item cold-start. |
| `MOVIELENS_LICENSE.txt` | Licența datasetului original. |

## Documentație și securitate

Metodologia proiectului este descrisă în `docs/methodology.md`.

Credențialele API și fișierele intermediare sunt excluse din versionare.

## Sursa datelor și licențiere

Datele provin din [MovieLens 32M](https://grouplens.org/datasets/movielens/32m/), furnizat de GroupLens Research, University of Minnesota.

Datele sunt utilizate în scop academic, conform condițiilor de licențiere disponibile în `data/final/MOVIELENS_LICENSE.txt`.

**Referință bibliografică:**

Harper, F. M., & Konstan, J. A. (2015). The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems, 5(4), 19:1–19:19. https://doi.org/10.1145/2827872
