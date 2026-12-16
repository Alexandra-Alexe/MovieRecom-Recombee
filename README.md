# MovieRecom-Recombee

Sistem hibrid de recomandare de filme bazat pe Recombee, îmbogățit cu atribute semantice generate de un model lingvistic (Google Gemini). Proiectul combină filtrarea colaborativă (comportamentul utilizatorilor) cu recomandarea pe conținut (atributele filmelor), inclusiv tratarea cazurilor cold-start, și oferă o interfață de demonstrație implementată folosind HTML, CSS și FastAPI .

## Ce face proiectul

- Catalog de 5.000 de filme din MovieLens 32M, fiecare îmbogățit cu șapte categorii de atribute semantice generate de Gemini (`themes`, `tone`, `style`, `pace`, `setting`, `audience`, `keywords`).
- Interacțiuni (ratinguri) importate în Recombee pentru filtrarea colaborativă.
- Trei tipuri de recomandare:
  - **Personalizată (hibridă)** — pentru utilizatori cu istoric; folosește comportamentul și conținutul împreună (`recombee:personal`).
  - **User cold-start** — pentru utilizatori fără istoric; filme populare și bine cotate, după un rating ponderat bayesian.
  - **Content-based / item cold-start** — filme similare pe baza atributelor (inclusiv cele LLM), prin `recombee:similar-properties`; funcționează și pentru filme fără niciun rating.
- Interfață web (backend FastAPI + frontend HTML/CSS/JS) cu postere de filme (TMDB), pentru demonstrație live.

Recombee folosește implicit un ansamblu de filtrare colaborativă și recomandare pe conținut, deci sistemul este hibrid: atributele generate de LLM constituie partea de conținut.

## Structura proiectului

```
src/
├── data/            # pregătirea și analiza datelor (poate fi reorganizat)
├── enrichment/      # generarea atributelor semantice cu Gemini (Batch API)
├── cold_start/      # import ratinguri + popularitate, strategii cold-start
├── recommender/     # motorul de recomandare (engine.py): hibrid + dispecer
├── api/             # backend FastAPI (servește și frontend-ul web)
└── frontend/        # posterele, maparea TMDB și interfața web (web/)

scripts/             # utilitare (ex. alegerea exemplelor pentru demo)
data/final/          # catalogul, ratingurile și fișierele de legătură
reports/figures/     # grafice din analiza datelor
```

Componente principale:

| Fișier | Rol |
|---|---|
| `src/recommender/engine.py` | Cele trei strategii de recomandare + dispecerul automat. Reutilizează strategiile cold-start. |
| `src/cold_start/recommendations.py` | Strategiile cold-start (user și item), format comun de rezultat. |
| `src/cold_start/prepare_ratings.py` | Selecția ratingurilor de importat și a filmelor cold-start. |
| `src/cold_start/import_ratings.py` | Importul ratingurilor în Recombee. |
| `src/cold_start/import_popularity.py` | Adaugă proprietățile de popularitate (`weighted_rating`). |
| `src/api/main.py` | Backend FastAPI: endpoint-urile de recomandare + explicații; servește frontend-ul web. |
| `src/frontend/web/` | Interfața web (`index.html`, `style.css`, `app.js`) cu trei moduri de demonstrație. |
| `src/frontend/posters.py` | Rezolvarea posterelor (TMDB sau placeholder). |
| `src/frontend/build_tmdb_map.py` | Construiește maparea `movieId -> tmdbId` pentru subset. |
| `scripts/find_demo_examples.py` | Alege utilizatori și filme bune pentru demo. |

## Date

Proiectul utilizează un subset MovieLens 32M, obținut prin eșantionare aleatorie stratificată proporțională după ratingul mediu și popularitate.

| Indicator | Valoare |
|---|---:|
| Filme | 5.000 |
| Filme cu atribute generate de LLM | 4.993 (99,86%) |
| Ratinguri importate în Recombee | 80.000 |

Fișierele din `data/final/`:

| Fișier | Descriere |
|---|---|
| `movies_enriched.csv` | Catalogul celor 5.000 de filme, cu metadate și atribute semantice. |
| `ratings_subset.csv.gz` | Ratingurile subsetului, comprimate. |
| `selected_movie_ids.csv` | Identificatorii filmelor selectate. |
| `movie_links.csv` | Maparea `movieId -> imdbId/tmdbId`, pentru postere. |
| `MOVIELENS_LICENSE.txt` | Licența datasetului original. |

## Instalare

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Configurarea `.env` (vezi `.env.example`):

```
RECOMBEE_DB_NAME=upb-univ-prod
RECOMBEE_PRIVATE_TOKEN=<token-ul tău>
RECOMBEE_REGION=eu-west
TMDB_API_KEY=<opțional, pentru postere reale>
```

Fără `TMDB_API_KEY`, frontend-ul afișează postere placeholder.

## Tehnologii

- Python, Pandas, NumPy, Scikit-learn, Matplotlib
- Google Gemini (îmbogățire semantică)
- Recombee API (motorul de recomandare)
- FastAPI (backend) + HTML/CSS/JS (frontend web)
- TMDB API (postere)

## Securitate și licențiere

Cheile API, datasetul original și rezultatele intermediare sunt excluse din versionare (`.gitignore`).

Datele provin din MovieLens 32M, furnizat de GroupLens Research, University of Minnesota, și sunt distribuite conform licenței originale (`data/final/MOVIELENS_LICENSE.txt`).

Harper, F. M., & Konstan, J. A. (2015). The MovieLens Datasets: History and Context. ACM TiiS, 5(4). https://doi.org/10.1145/2827872
