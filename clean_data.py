"""
clean_data.py

Cleans the raw debris data once and saves clean copies for the notebook.

    python3 clean_data.py

Reads:   subset_data.csv   (246 pieces I labeled with their language)
         master_data.csv   (full dataset, language mostly missing)
Writes:  subset_clean.csv  (only pieces with an identifiable language)
         master_clean.csv  (missing languages kept as blanks, to be simulated)

Rerun this whenever the raw files or the cleaning rules change.
"""

import numpy as np
import pandas as pd

ACCEPTED_LANGUAGES = ["english", "chinese", "mandarin", "japanese", "korean",
                      "spanish", "vietnamese", "greek"]
ACCEPTED_GEAR_TYPES = ["buoy", "float", "line", "hard plastic", "metal"]
ALLOWED_COLORS = ["multi", "black", "orange", "blue", "white", "green", "red",
                  "yellow", "grey", "clear", "silver", "rust", "pink"]

# Text that names a script, not a language; removed before matching.
SCRIPT_ONLY_TEXT = ["arabic numbers", "arabic number", "latin style letters",
                    "latin letters", "?", "/", " ", "(", ")", ","]


def parse_language(value):
    """First accepted language in a raw Language entry, or NaN if there is none.

    'English/Arabic numbers' -> 'english'
    'Arabic numbers/Chinese' -> 'chinese'
    'Arabic numbers'         -> NaN (script only)
    """
    if not isinstance(value, str):
        return np.nan
    text = value.lower()
    for sub in SCRIPT_ONLY_TEXT:
        text = text.replace(sub, "")
    found = [(text.find(lang), lang) for lang in ACCEPTED_LANGUAGES if lang in text]
    if not found:
        return np.nan
    lang = min(found)[1]                      # earliest language in the entry
    return "chinese" if lang == "mandarin" else lang


def clean(df, require_language):
    """Same cleaning for both files.

    require_language=True  -> keep only pieces with an identifiable language (subset)
    require_language=False -> also keep pieces with a missing language (master)
    """
    out = df[["ID Name", "Sample Name", "Gear Type", "Color", "Language"]].copy()
    out["Gear Type"] = out["Gear Type"].str.lower().str.strip()
    out["Color"] = out["Color"].str.lower().str.strip()
    out["Language"] = out["Language"].apply(parse_language)
    out["Location"] = out["Sample Name"].str.extract(r"^([A-Za-z]+)")[0].str.upper()
    out = out[out["Gear Type"].isin(ACCEPTED_GEAR_TYPES) & out["Color"].isin(ALLOWED_COLORS)]
    if require_language:
        out = out[out["Language"].notna()]
    return out.reset_index(drop=True)


if __name__ == "__main__":
    subset_raw = pd.read_csv("subset_data.csv")
    master_raw = pd.read_csv("master_data.csv")

    subset = clean(subset_raw, require_language=True)
    master = clean(master_raw, require_language=False)
    subset.to_csv("subset_clean.csv", index=False)
    master.to_csv("master_clean.csv", index=False)

    has_language = subset_raw["Language"].apply(parse_language).notna()
    print(f"Subset: {len(subset_raw)} pieces")
    print(f"  identifiable language:  {has_language.sum()}")
    print(f"  script only:            {(~has_language).sum()}")
    print(f"  usable -> subset_clean.csv: {len(subset)}")
    print(f"Master: {len(master_raw)} pieces")
    print(f"  after cleaning -> master_clean.csv: {len(master)}")
    print(f"  missing a language (to simulate):   {master['Language'].isna().sum()}")
