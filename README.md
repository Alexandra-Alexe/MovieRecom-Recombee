# MovieRecom-Recombee

Sistem hibrid de recomandare de filme bazat pe Recombee și îmbogățirea semantică a metadatelor utilizând modele lingvistice (LLM).

## Obiectivul proiectului

Evaluarea impactului atributelor semantice generate de LLM asupra performanței unui sistem hibrid de recomandare, prin compararea configurațiilor cu și fără îmbogățire semantică.

## Dataset

Proiectul utilizează un subset MovieLens 32M, obținut prin eșantionare aleatorie stratificată proporțională, în funcție de ratingul mediu și popularitatea filmelor.

| Indicator | Valoare |
|---|---:|
| Filme | 5.000 |
| Utilizatori | 200.496 |
| Ratinguri | 5.143.803 |
| Înregistrări de tip tag | 304.605 |
| Filme cu atribute generate de AI | 4.993 |
| Acoperire semantică | 99,86% |

## Tehnologii utilizate

- Python
- Pandas, NumPy, Matplotlib, Scikit-learn
- Google Gemini 2.5 Flash
- Recombee API

## Structura proiectului

- `src/` — analiza, preprocesarea și vizualizarea datelor.
- `src/enrichment/` — procesarea semantică prin Gemini Batch API.
- `src/experiments/` — experimentul pilot și validarea preliminară.
- `data/raw/` — datasetul original.
- `data/processed/` — rezultate intermediare.
- `data/final/` — datele finale pentru integrare și evaluare.
- `docs/` — documentația metodologică.
- `reports/figures/` — graficele rezultate din analiza datelor.

## Instalare și configurare

Crearea mediului virtual și instalarea dependențelor:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Pentru reproducerea preprocesării, se descarcă datasetul [MovieLens 32M](https://grouplens.org/datasets/movielens/32m/) și se extrage în directorul `data/raw/ml-32m/`.

Scripturile se execută în următoarea ordine:

```bash
python src/analyze_dataset.py
python src/preprocess.py
python src/dataset_graphics.py
```

## Îmbogățirea semantică

Atributele semantice au fost generate utilizând Gemini 2.5 Flash, printr-un experiment pilot pe 30 de filme și procesarea celorlalte 4.970 de filme prin Batch API.

Au fost generate șapte categorii de atribute: `themes`, `tone`, `style`, `pace`, `setting`, `audience` și `keywords`.

Costul total estimat al generării a fost de aproximativ 1,59 USD.

Rezultatele existente pot fi reutilizate fără apeluri suplimentare către Gemini. Regenerarea atributelor necesită configurarea unei chei `GEMINI_API_KEY` în fișierul `.env`.

## Date finale

Directorul `data/final/` conține:

| Fișier | Descriere |
|---|---|
| `movies_enriched.csv` | Catalogul celor 5.000 de filme, cu metadate originale și atribute semantice generate de AI. |
| `ratings_subset.csv.gz` | Cele 5.143.803 ratinguri, comprimate fără pierderi. |
| `selected_movie_ids.csv` | Identificatorii filmelor selectate, pentru reproductibilitate. |
| `MOVIELENS_LICENSE.txt` | Documentația și licența datasetului original. |

Aceste fișiere reprezintă datele de intrare pentru integrarea Recombee și evaluarea comparativă. Separarea datelor de antrenare și testare, precum și adaptarea la schema Recombee, vor fi realizate în etapa următoare.

## Stadiul proiectului

- [x] Analiza exploratorie a datelor
- [x] Selecția stratificată a subsetului
- [x] Validarea și vizualizarea datelor
- [x] Experimentul pilot Gemini
- [x] Îmbogățirea semantică a catalogului
- [x] Construirea datasetului final
- [ ] Separarea datelor de antrenare și testare
- [ ] Integrarea Recombee
- [ ] Implementarea strategiei cold-start
- [ ] Evaluarea comparativă a recomandărilor

## Documentație și securitate

Metodologia, deciziile experimentale, rezultatele și limitările sunt descrise în `docs/methodology.md`.

Cheile API, datasetul original, rezultatele intermediare și mediile virtuale sunt excluse din versionare.

Datele finale sunt destinate colaborării și reproducerii experimentelor, cu respectarea condițiilor de licențiere MovieLens.

## Sursa datelor și licențiere

Datele provin din MovieLens 32M, furnizat de GroupLens Research, University of Minnesota.

Subsetul și datele transformate sunt distribuite conform condițiilor originale, disponibile în `data/final/MOVIELENS_LICENSE.txt`.

Referință bibliografică:

Harper, F. M., & Konstan, J. A. (2015). The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems, 5(4), 19:1–19:19. https://doi.org/10.1145/2827872