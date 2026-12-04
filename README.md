# MovieRecom-Recombee

Hybrid movie recommendation system using Recombee and LLM-based semantic enrichment.

## Project objective

Evaluate the impact of LLM-generated semantic movie attributes on the performance of a hybrid recommendation system.

## Dataset

MovieLens 32M — a reproducible subset of 5,000 movies selected through proportional stratified random sampling based on average rating and popularity.

- 5,000 movies
- 200,496 users
- 5,143,803 ratings
- 304,605 tag records

## Technologies

- Python
- Pandas, NumPy, Matplotlib, Scikit-learn
- Google Gemini API
- Recombee API

## Setup

Create a virtual environment and install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Download MovieLens 32M from https://grouplens.org/datasets/movielens/32m/ and extract it into `data/raw/ml-32m/`.

Run the preprocessing scripts in the following order:

```bash
python src/analyze_dataset.py
python src/preprocess.py
python src/dataset_graphics.py
```

## Project status

- [x] Exploratory data analysis
- [x] Stratified movie selection
- [x] Dataset validation and visualization
- [ ] Gemini semantic enrichment adaptation
- [ ] Recombee integration
- [ ] Cold-start strategy
- [ ] Comparative evaluation

The existing Gemini generator is preliminary and requires adaptation before execution.

## Documentation

Methodological decisions, experimental results and limitations are documented in `docs/methodology.md`.

## Security

API keys, raw datasets, generated datasets and local virtual environments are excluded from version control.