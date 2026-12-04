"""
plastic_mc.py

Monte Carlo estimation of the origin (by language proxy) of marine debris.

Pipeline
--------
1. clean()             - one shared cleaning function for the subset and master
2. LanguageModel       - P(Language | Gear Type, Color), falling back to
                         P(Language | Gear Type) and then P(Language) when a
                         group has little or no data
3. run_monte_carlo()   - repeat the random fill-in of missing languages many
                         times; each run redraws the probabilities too
4. summarize()         - mean and 95% interval for each language / country
5. cross_validate()    - k-fold check of the model on the labeled data,
                         against two baselines
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

ACCEPTED_LANGUAGES = ["english", "chinese", "mandarin", "japanese", "korean",
                      "spanish", "vietnamese", "greek"]
ACCEPTED_GEAR_TYPES = ["buoy", "float", "line", "hard plastic", "metal"]
ALLOWED_COLORS = ["multi", "black", "orange", "blue", "white", "green", "red",
                  "yellow", "grey", "clear", "silver", "rust", "pink"]

# Text that marks a script (not a language); removed before matching.
SCRIPT_ONLY_TEXT = ["arabic numbers", "arabic number", "latin style letters",
                    "latin letters", "?", "/", " ", "(", ")", ","]

LANG_TO_COUNTRY = {
    "english": "USA", "chinese": "China", "japanese": "Japan",
    "korean": "South Korea", "vietnamese": "Vietnam", "greek": "Greece",
    "spanish": "LATAM", "other": "Other",
}

COLOR_MAP = {
    "multi": "limegreen", "black": "black", "orange": "orange", "blue": "blue",
    "white": "white", "green": "green", "red": "red", "yellow": "yellow",
    "grey": "grey", "clear": "#d3d3d3", "silver": "silver", "rust": "#b7410e",
    "pink": "pink",
}

GROUP = ["Gear Type", "Color"]


# ----------------------------------------------------------------------------
# 1. Cleaning
# ----------------------------------------------------------------------------

def _parse_language(value):
    """Return the first accepted language in a raw Language string, or NaN.

    'English/Arabic numbers' -> 'english'
    'Arabic numbers/Chinese' -> 'chinese'
    'Arabic numbers'         -> NaN   (script only, no identifiable language)
    """
    if not isinstance(value, str):
        return np.nan
    text = value.lower()
    for sub in SCRIPT_ONLY_TEXT:
        text = text.replace(sub, "")
    found = [(text.find(lang), lang) for lang in ACCEPTED_LANGUAGES if lang in text]
    if not found:
        return np.nan
    lang = min(found)[1]                     # earliest language in the string
    return "chinese" if lang == "mandarin" else lang


def clean(df, require_language):
    """Clean the subset or master data the same way.

    Parameters
    ----------
    df : raw DataFrame (subset or master)
    require_language : True  -> keep only rows with an identifiable language
                                (the labeled training data)
                       False -> keep rows with a missing language too
                                (the master data to simulate)
    """
    out = df[["ID Name", "Sample Name", "Gear Type", "Color", "Language"]].copy()
    out["Gear Type"] = out["Gear Type"].str.lower().str.strip()
    out["Color"] = out["Color"].str.lower().str.strip()
    out["Language"] = out["Language"].apply(_parse_language)
    out["Location"] = out["Sample Name"].str.extract(r"^([A-Za-z]+)")[0].str.upper()

    out = out[out["Gear Type"].isin(ACCEPTED_GEAR_TYPES)
              & out["Color"].isin(ALLOWED_COLORS)]
    if require_language:
        out = out[out["Language"].notna()]
    return out.reset_index(drop=True)


def merge_rare_languages(labeled, min_count=5, label="other"):
    """Merge languages with fewer than `min_count` labels into one category.

    Returns (new DataFrame, list of merged languages).
    """
    counts = labeled["Language"].value_counts()
    rare = counts[counts < min_count].index.tolist()
    out = labeled.copy()
    out.loc[out["Language"].isin(rare), "Language"] = label
    return out, rare


# ----------------------------------------------------------------------------
# 2. The model: P(Language | Gear Type, Color) with fallback
# ----------------------------------------------------------------------------

class LanguageModel:
    """P(Language | Gear Type, Color) estimated from labeled data.

    Small groups borrow strength from larger ones:
        P(lang | gear, color) = (cell counts + k * P(lang | gear))  / (n_cell + k)
        P(lang | gear)        = (gear counts + k * P(lang))         / (n_gear + k)
        P(lang)               = (overall counts + 1)                / (n + L)
    so a group with no data falls back to its gear type, and a gear type with
    no data falls back to the overall distribution. `k` is how many labeled
    pieces a group needs before its own data outweighs the fallback.

    Parameters
    ----------
    labeled : cleaned DataFrame with a Language for every row
    groups  : DataFrame of (Gear Type, Color) pairs to give probabilities for.
              Defaults to the pairs in `labeled`.
    k       : strength of the fallback (pseudo-count)
    """

    def __init__(self, labeled, groups=None, k=2.0):
        self.k = float(k)
        self.languages = sorted(labeled["Language"].unique())
        if groups is None:
            groups = labeled[GROUP]
        self.groups = (pd.concat([groups[GROUP], labeled[GROUP]])
                       .drop_duplicates().sort_values(GROUP).reset_index(drop=True))
        self.gears = sorted(self.groups["Gear Type"].unique())

        # integer codes
        self._group_index = {tuple(r): i for i, r in enumerate(self.groups.itertuples(index=False))}
        gear_index = {g: i for i, g in enumerate(self.gears)}
        self.group_gear = self.groups["Gear Type"].map(gear_index).to_numpy()

        self._lang_index = {l: i for i, l in enumerate(self.languages)}
        self.row_group = self.group_codes(labeled)
        self.row_lang = labeled["Language"].map(self._lang_index).to_numpy()

    # -- helpers --------------------------------------------------------------
    def group_codes(self, df):
        return np.array([self._group_index[(g, c)] for g, c in zip(df["Gear Type"], df["Color"])],
                        dtype=int)

    def _counts(self, rows):
        """Count matrices from the labeled rows with indices `rows`."""
        G, L = len(self.groups), len(self.languages)
        cell = np.bincount(self.row_group[rows] * L + self.row_lang[rows],
                           minlength=G * L).reshape(G, L).astype(float)
        gear = np.zeros((len(self.gears), L))
        np.add.at(gear, self.group_gear, cell)
        return cell, gear, cell.sum(axis=0)

    def _shrink(self, cell, gear, overall):
        L = len(self.languages)
        p0 = (overall + 1) / (overall.sum() + L)
        pg = (gear + self.k * p0) / (gear.sum(axis=1, keepdims=True) + self.k)
        return (cell + self.k * pg[self.group_gear]) / (cell.sum(axis=1, keepdims=True) + self.k)

    # -- public API -----------------------------------------------------------
    def probs(self):
        """Point estimate: array of shape (groups, languages)."""
        return self._shrink(*self._counts(np.arange(len(self.row_lang))))

    def probs_table(self):
        """Point estimate as a readable DataFrame with labeled-piece counts."""
        table = pd.DataFrame(self.probs(), columns=self.languages,
                             index=pd.MultiIndex.from_frame(self.groups))
        table.insert(0, "n labeled", np.bincount(self.row_group, minlength=len(self.groups)))
        return table

    def sample_probs(self, rng, method="dirichlet"):
        """One random draw of the probabilities, reflecting how much data there is.

        method = "fixed"     -> no redraw (point estimate)
                 "bootstrap" -> resample the labeled pieces with replacement
                 "dirichlet" -> Bayesian draw at each level of the fallback
        """
        n = len(self.row_lang)
        if method == "fixed":
            return self.probs()
        if method == "bootstrap":
            return self._shrink(*self._counts(rng.integers(0, n, n)))
        if method == "dirichlet":
            cell, gear, overall = self._counts(np.arange(n))
            p0 = rng.dirichlet(overall + 1)
            pg = _dirichlet_rows(rng, gear + self.k * p0)
            return _dirichlet_rows(rng, cell + self.k * pg[self.group_gear])
        raise ValueError(f"unknown method: {method}")


def _dirichlet_rows(rng, alpha):
    """Independent Dirichlet draw for each row of `alpha`."""
    g = rng.gamma(alpha)
    return g / g.sum(axis=1, keepdims=True)


# ----------------------------------------------------------------------------
# 3. Simulation
# ----------------------------------------------------------------------------

def _align_known(master, languages):
    """Known master languages, with any language the model doesn't use -> 'other'."""
    known = master["Language"].dropna()
    if "other" in languages:
        known = known.where(known.isin(languages), "other")
    return known[known.isin(languages)]


def fill_missing(labeled, master, method="fixed", k=2.0, seed=None):
    """ONE random fill-in of the missing languages (like the original project).

    Returns the master data with Language filled and a `Simulated` column.
    """
    rng = np.random.default_rng(seed)
    out = master.copy()
    missing = out["Language"].isna()
    model = LanguageModel(labeled, out.loc[missing, GROUP], k=k)
    P = model.sample_probs(rng, method)[model.group_codes(out[missing])]
    u = rng.random(len(P))
    draws = (P.cumsum(axis=1) < u[:, None]).sum(axis=1)
    draws = np.minimum(draws, len(model.languages) - 1)
    out["Simulated"] = missing
    out.loc[missing, "Language"] = np.array(model.languages)[draws]
    return out


def run_monte_carlo(labeled, master, n_runs=10_000, method="dirichlet", k=2.0, seed=381):
    """Repeat the fill-in `n_runs` times.

    Each run: draw the probabilities (method), then draw a language for every
    master piece with a missing language. Pieces whose language is known keep it.

    Returns a DataFrame with one row per run and one column per language,
    giving that language's share of all (cleaned) master pieces in that run.
    """
    rng = np.random.default_rng(seed)
    missing = master[master["Language"].isna()]
    model = LanguageModel(labeled, missing[GROUP], k=k)
    L = len(model.languages)

    n_missing = np.bincount(model.group_codes(missing), minlength=len(model.groups))
    known = (_align_known(master, model.languages).value_counts()
             .reindex(model.languages, fill_value=0).to_numpy())

    shares = np.empty((n_runs, L))
    for r in range(n_runs):
        P = model.sample_probs(rng, method)
        simulated = rng.multinomial(n_missing, P).sum(axis=0)
        total = simulated + known
        shares[r] = total / total.sum()
    return pd.DataFrame(shares, columns=model.languages)


def to_countries(results, mapping=LANG_TO_COUNTRY):
    """Turn per-language results into per-country results."""
    return results.T.groupby(lambda lang: mapping.get(lang, "Other")).sum().T


def summarize(results, level=0.95):
    """Mean and central `level` interval for each column, sorted by mean."""
    a = (1 - level) / 2
    out = pd.DataFrame({
        "mean": results.mean(),
        f"{a:.1%}": results.quantile(a),
        f"{1 - a:.1%}": results.quantile(1 - a),
        "std": results.std(),
    })
    return out.sort_values("mean", ascending=False)


def running_estimate(results, column):
    """Running mean and standard error of one column, for a convergence plot."""
    x = results[column].to_numpy()
    n = np.arange(1, len(x) + 1)
    mean = np.cumsum(x) / n
    var = np.cumsum(x ** 2) / n - mean ** 2
    se = np.sqrt(np.maximum(var, 0) / n)
    return pd.DataFrame({"n": n, "mean": mean, "se": se})


# ----------------------------------------------------------------------------
# 4. Validation
# ----------------------------------------------------------------------------

def cross_validate(labeled, n_folds=5, n_repeats=20, k=2.0, seed=381):
    """k-fold cross-validation on the labeled data.

    Each held-out piece is predicted by a model that never saw it. Scores:
      top_accuracy   - the most likely language is the true one
      draw_accuracy  - expected accuracy of a random draw (what the simulation does)
      log_loss       - -log P(true language); lower is better
    for the model and two baselines:
      always_majority - always guess the most common training language
      overall         - draw from the overall distribution, ignoring gear/color

    Returns (per-fold scores DataFrame, predicted vs actual language counts).
    """
    rng = np.random.default_rng(seed)
    n = len(labeled)
    rows, pred_counts = [], []
    for rep in range(n_repeats):
        folds = np.array_split(rng.permutation(n), n_folds)
        for f, test in enumerate(folds):
            train = labeled.drop(labeled.index[test])
            test_df = labeled.iloc[test]
            model = LanguageModel(train, labeled[GROUP], k=k)
            langs = np.array(model.languages)

            P = model.probs()[model.group_codes(test_df)]
            known = test_df["Language"].isin(langs).to_numpy()   # skip langs unseen in training
            truth = pd.Series(test_df["Language"]).map(model._lang_index).to_numpy()
            P, truth = P[known], truth[known].astype(int)
            p_true = P[np.arange(len(truth)), truth]

            overall = train["Language"].value_counts(normalize=True).reindex(langs, fill_value=0).to_numpy()
            p_true_base = overall[truth]
            majority = overall.argmax()

            rows += [
                {"repeat": rep, "fold": f, "method": "model",
                 "top_accuracy": (P.argmax(axis=1) == truth).mean(),
                 "draw_accuracy": p_true.mean(),
                 "log_loss": -np.log(p_true).mean()},
                {"repeat": rep, "fold": f, "method": "overall",
                 "top_accuracy": (majority == truth).mean(),
                 "draw_accuracy": p_true_base.mean(),
                 "log_loss": -np.log(np.maximum(p_true_base, 1e-12)).mean()},
                {"repeat": rep, "fold": f, "method": "always_majority",
                 "top_accuracy": (majority == truth).mean(),
                 "draw_accuracy": (majority == truth).mean(),
                 "log_loss": np.nan},
            ]
            pred_counts.append(pd.DataFrame({
                "predicted": pd.Series(P.sum(axis=0), index=langs),
                "actual": pd.Series(np.bincount(truth, minlength=len(langs)), index=langs),
            }))
    scores = pd.DataFrame(rows)
    counts = pd.concat(pred_counts).groupby(level=0).sum() / n_repeats
    return scores, counts


# ----------------------------------------------------------------------------
# Plots (ported from the original main.py)
# ----------------------------------------------------------------------------

def _stacked_bar(ax, counts, title, color_map=None):
    rel = (counts / counts.sum() * 100).sort_values(ascending=False)
    bottom = 0
    for i, (label, pct) in enumerate(rel.items()):
        color = color_map.get(label, f"C{i}") if color_map else f"C{i}"
        ax.bar(0, pct, bottom=bottom, color=color, edgecolor="grey", linewidth=0.3,
               label=f"{label} ({pct:.1f}%)")
        bottom += pct
    ax.set_ylim(0, 100)
    ax.set_ylabel("Relative frequency (%)")
    ax.set_title(title)
    ax.set_xticks([])
    ax.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=8)


def plot_distributions(labeled):
    """Stacked bars of country (via language), gear type and color."""
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    _stacked_bar(axes[0], labeled["Language"].map(LANG_TO_COUNTRY).fillna("Other").value_counts(),
                 "Debris by country (language proxy)")
    _stacked_bar(axes[1], labeled["Gear Type"].value_counts(), "Debris by gear type")
    _stacked_bar(axes[2], labeled["Color"].value_counts(), "Debris by color", COLOR_MAP)
    fig.tight_layout()
    return fig


def plot_language_by_group(labeled):
    """Horizontal stacked bars: language proportions within each gear/color group."""
    pivot = pd.crosstab([labeled["Gear Type"], labeled["Color"]], labeled["Language"])
    n = pivot.sum(axis=1)
    props = pivot.div(n, axis=0).sort_index()
    labels = [f"{g} / {c} (n={n[(g, c)]})" for g, c in props.index]
    fig, ax = plt.subplots(figsize=(10, max(4, len(props) * 0.4)))
    left = np.zeros(len(props))
    for lang in props.columns:
        ax.barh(labels, props[lang] * 100, left=left, label=lang)
        left += props[lang].to_numpy() * 100
    ax.set_xlabel("Proportion (%)")
    ax.set_title("Language proportions by gear type and color")
    ax.legend(title="Language", bbox_to_anchor=(1.05, 1), loc="upper left")
    fig.tight_layout()
    return fig
