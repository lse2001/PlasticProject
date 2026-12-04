# CECS 381 Bonus Project: Project Context

Background, decisions, and plan for the Monte Carlo extension of PlasticProject.
**Due:** Sunday, December 13, 11:59 p.m. (no late submissions)

## Background

During a volunteer internship with the Moore Institute for Plastic Pollution Research in Long Beach, California, in collaboration with Hawaii Pacific University, I hand-labeled 246 pieces of marine debris with the language printed on them. I then built a first version of this project, which filled in missing languages with a single random draw from conditional probabilities. For this bonus project, I extended that work into a full Monte Carlo study: repeated simulation with parameter uncertainty, a fallback model for small groups, confidence intervals, and cross-validation.

## Goal

- Real question: where does the marine debris come from?
- The language printed on debris is a proxy for country of origin.
- Language is almost always missing, but gear type and color are recorded for nearly every piece. So: learn P(Language | Gear, Color) from the labeled pieces and use it to infer origin for the unlabeled ones.

## Data

- **My collected data:** the 246-piece subset (`Subset Data.csv`), hand-labeled with language during the internship. Gear type and color come from the dataset.
- **Master dataset:** 10,199 pieces from 195 samples (mostly OAH, MID, NPG). Only about 270 rows (~2.6%) have any language recorded.
- **Subset funnel:**

  | Step | Count |
  |---|---|
  | Total | 246 |
  | Identifiable language | 194 |
  | Script only ("Arabic numbers", "Latin letters") | 52 |
  | **Usable** (language + accepted gear type and color) | **154** |
  | Dropped for gear/color outside the lists (e.g. net, brown) | 40 |

- **Usable labels:** 81 English, 49 Chinese, 15 Japanese, 6 Korean, 2 Vietnamese, 1 Spanish. Mandarin is merged into Chinese; Vietnamese and Spanish are merged into "other".
- **Cleaned master:** 4,035 rows, 3,876 missing a language. Script-only pieces are now treated as missing and simulated (v1 left them blank by mistake).
- `ID Name` is not unique in the master (several pieces share an ID).

## Original project (v1)

- `main.py` cleaned the subset and plotted distributions.
- `find_proportions.py` computed P(Language | Gear, Color).
- `simulate_missing.py` cleaned the master and did **one** random fill-in.
- `pca_plot.py` did exploratory PCA (not part of Units 6–8).
- **Issues:** a single draw (no uncertainty); no validation; 1,601 master rows never filled because their gear/color group wasn't in the subset (mostly `line`); output mostly Japanese (1,054) even though the labels are mostly English.

## Method: why this is Monte Carlo

- **Conditional probability** = the odds, computed by counting.
  **Simulation** = a random draw using those odds.
  **Monte Carlo** = repeating the whole fill-in thousands of times and studying the spread of the results.
- **Worked example (blue floats):** 28 labeled, 27 Chinese and 1 English, so P(Chinese | float, blue) ≈ 96%. The 23 unlabeled blue floats in the master get a random language with those odds in each run.
- **Parameter uncertainty:** the proportions are redrawn each run (Dirichlet, with bootstrap as a comparison), so small groups get wide, uncertain draws.
- **Fallback:** (gear, color) → gear only → overall, blended by sample size with strength `k = 2`.

## Confidence intervals vs validation

- The CI comes from the spread of the 10,000 runs. It measures **consistency, not correctness**, and needs no true labels.
- Scale analogy: a scale that reads 5 lbs heavy is very consistent and still wrong.
- Validation checks correctness: k-fold cross-validation on the 154 labeled pieces, never testing on a piece the model learned from.
- Baselines: (1) always guess the majority language (English); (2) draw from the overall distribution, ignoring gear and color.
- The final master simulation uses all 154 labels; CV measures how much to trust it.

## Limitations

- **Language ≠ country.** English is used worldwide; "Chinese" could mean China or Taiwan; Japanese may partly reflect tsunami debris.
- **Selection bias.** Pieces get labeled *because* they have readable printing (buoys and floats more than line).
- **Small sample.** 154 labels across 23 gear/color groups, 13 of which have 5 or fewer pieces.
- **The `line` problem.** About 77% of the cleaned master is `line`, but only 6 labeled pieces are line, so the overall estimate is mostly a guess about line.

## Early results (from testing the refactor)

- Japan ≈ 43% (95% CI 21–66%), USA ≈ 33% (17–57%), China ≈ 20% (6–43%). These are wide intervals, driven by `line`.
- Cross-validation: the model picks the right language **77%** of the time, against **53%** for always guessing English.

## Project layout

```
Master Data.csv, Subset Data.csv   raw, unchanged, next to the notebook
bonus_project.ipynb   the deliverable, self-contained, follows the course template
                      (code done; TODO = text you write in your own words)
README.md, project_context.md, notes.txt
```

## Next steps

1. Notebook section 4: Monte Carlo results, country chart with error bars, histogram, convergence plot.
2. The `line` problem: report all debris and debris excluding line, results by gear type, and a sensitivity check on `k`.
3. Notebook section 5: CV table and predicted vs actual counts.
4. Stretch: learning curve (50% / 75% of labels), location comparison (OAH vs MID vs NPG).
5. References: at least two real peer-reviewed papers with DOIs, each one verified.
6. Write the PDF report.

**Open items:** get the handout PDF to check against the rubric.

## Submission (Canvas)

- [ ] PDF report
- [ ] Jupyter notebook
- [ ] Raw data `.csv` (`Subset Data.csv`, plus the master)

A fabricated reference makes the whole project worth 0 points.
