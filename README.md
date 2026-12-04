# Where Does Marine Debris Come From? A Monte Carlo Estimate

CECS 381 bonus project. Extends [PlasticProject](https://github.com/lse2001/PlasticProject).

The language printed on a piece of marine debris is used as a proxy for its country of origin. Language is missing for about 97% of the HPU master dataset, but gear type and color are recorded for nearly every piece. This project:

1. Estimates P(Language | Gear Type, Color) from 246 debris pieces I hand-labeled, falling back to gear type alone and then the overall distribution when a group has little data.
2. Fills in every missing language at random, and repeats this 10,000 times (Monte Carlo). Each run also redraws the probabilities, so the results reflect how few labeled pieces there are.
3. Reports the origin breakdown with 95% intervals.
4. Checks the model with k-fold cross-validation on the labeled pieces, against simple baselines.

## Files

| File | Purpose |
|---|---|
| `clean_data.py` | Cleans the raw CSVs once; writes `subset_clean.csv` and `master_clean.csv` |
| `bonus_project.ipynb` | The analysis; loads the clean CSVs |
| `subset_data.csv` | 246 pieces I labeled with their language (raw, unchanged) |
| `master_data.csv` | HPU master dataset, 10,199 pieces (raw, unchanged) |
| `project_context.md` | Background, decisions and plan |
| `notes.txt` | Points to include in the report |

## Running it

```bash
pip install pandas numpy matplotlib jupyter
jupyter notebook bonus_project.ipynb
```

Run `python3 clean_data.py` first. The notebook reads the clean CSVs from its own folder and sets the random seed once (`rng = np.random.default_rng(381)`). Generated files are not tracked; everything is rebuilt by rerunning the notebook.
