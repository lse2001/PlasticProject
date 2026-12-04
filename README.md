# Where Does Marine Debris Come From? A Monte Carlo Estimate

The language printed on a piece of marine debris is a clue to where it came from. In this dataset, though, language is recorded for only about 3% of pieces, while gear type and color are recorded for nearly all of them. This project learns how language depends on gear type and color from pieces I labeled by hand, then uses Monte Carlo simulation to estimate the origin of all the debris, with an honest measure of uncertainty.

## Background

I hand-labeled 246 debris pieces with the language printed on them during a volunteer internship with the Moore Institute for Plastic Pollution Research in Long Beach, California, in collaboration with Hawaii Pacific University. The master dataset (10,199 pieces) comes from the same collaboration.

The project has two versions:

- **v1 (internship):** estimated P(Language | Gear Type, Color) from the labeled pieces and filled in each missing language with a single random draw. Tagged [`v1-internship`](https://github.com/lse2001/PlasticProject/tree/v1-internship).
- **v2 (current):** turns that into a full Monte Carlo study, with uncertainty in the estimates, a fallback for groups with little data, 10,000 simulation runs, and cross-validation.

## Method

1. **Model.** Estimate P(Language | Gear Type, Color) from 154 usable labeled pieces. Groups with few or no labeled pieces fall back to their gear type, and then to the overall distribution.
2. **Monte Carlo.** In each of 10,000 runs, redraw the probabilities (Dirichlet) to reflect how much data each group has, then draw a language for each of the ~3,900 pieces missing one. Pieces with a known language keep it.
3. **Results.** Report each country's share of the debris, with the middle 95% of runs as the uncertainty range.
4. **Validation.** 5-fold cross-validation on the labeled pieces, compared with two baselines that ignore gear type and color.

## Key results

- **Gear type and color carry real information about language.** On held-out pieces, the model picks the right language 78% of the time, against 53% for always guessing the most common language.
- **The overall estimate is uncertain**, because about 80% of the pieces to simulate are fishing line, but only 6 labeled pieces are line. Across all debris, the estimated shares have wide ranges (e.g. Japan 44%, middle 95% of runs: 21–66%).
- **Excluding line, the picture is much sharper:** USA ~64% (55–72%), China ~19% (14–26%), Japan ~8% (4–14%).
- **The most useful next step is more labeled line**, not a more complex model.

**Limitations:** language is not the same as country (English is used worldwide; Japanese pieces may partly reflect tsunami debris), and pieces with readable printing may not represent the rest.

## Files

| File | Purpose |
|---|---|
| `marine_debris_monte_carlo.ipynb` | The full analysis, with figures |
| `clean_data.py` | Cleans the raw CSVs; writes `subset_clean.csv` and `master_clean.csv` |
| `subset_data.csv` | 246 pieces I labeled with their language (raw) |
| `master_data.csv` | Master dataset, 10,199 pieces (raw) |

## Running it

```bash
pip install pandas numpy matplotlib jupyter
python3 clean_data.py
jupyter lab marine_debris_monte_carlo.ipynb
```

`clean_data.py` must run first; the notebook loads the clean CSVs it creates. The random seed is set once in the notebook (`rng = np.random.default_rng(381)`), so results are reproducible.

## Acknowledgments

Data courtesy of the Moore Institute for Plastic Pollution Research and Hawaii Pacific University.
