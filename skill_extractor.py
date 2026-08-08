"""
skill_extractor.py
Loads the controlled skill dictionary and extracts skills present in a
resume using safe word-boundary regex matching (avoids false positives
like matching "r" inside "your").
"""

import re
import pandas as pd

SKILL_DICTIONARY_PATH = "data/skill_dictionary.csv"

# Categories displayed in a fixed, sensible order across the app
CATEGORY_ORDER = [
    "Programming", "Data", "Machine Learning", "Deep Learning", "NLP",
    "Computer Vision", "Cloud & Deployment", "Tools", "Soft Skills",
]


def _build_pattern(term: str) -> re.Pattern:
    """
    Builds a safe regex pattern for a skill/alias term.
    Uses word boundaries, but adapts for terms with special characters
    (C++, C#, .NET, Node.js) where \\b doesn't behave normally.
    """
    clean_term = term.strip()
    escaped = re.escape(clean_term)

    if len(clean_term) <= 1:
        # Single-letter skills (e.g. "R", "C") are highly prone to false
        # positives (e.g. "R-squared", "C-suite"). Require strict word
        # boundaries on BOTH sides, including hyphens, not just alnum.
        pattern = rf"(?<![A-Za-z0-9\-]){escaped}(?![A-Za-z0-9\-])"
    elif re.match(r"^[A-Za-z0-9]", clean_term) and re.match(r"[A-Za-z0-9]$", clean_term):
        pattern = rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
    else:
        # Terms ending/starting with special chars (C++, C#, .NET) — just
        # require a non-alphanumeric or boundary around them.
        pattern = rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z])"
    return re.compile(pattern, re.IGNORECASE)


def load_skill_dictionary(path: str = SKILL_DICTIONARY_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["aliases"] = df["aliases"].fillna("")
    return df


def extract_skills(resume_text: str, skill_df: pd.DataFrame = None) -> dict:
    """
    Returns a dict: {category: [skill1, skill2, ...]} of skills found in
    the resume text. Also returns a flat list under key '_all'.
    """
    if skill_df is None:
        skill_df = load_skill_dictionary()

    if not resume_text or not resume_text.strip():
        return {cat: [] for cat in CATEGORY_ORDER} | {"_all": []}

    found_by_category = {cat: [] for cat in CATEGORY_ORDER}
    all_found = []

    for _, row in skill_df.iterrows():
        skill_name = str(row["skill"]).strip()
        category = str(row["category"]).strip()
        aliases_raw = str(row["aliases"]).strip()
        candidate_terms = [skill_name]
        if aliases_raw:
            candidate_terms.extend([a.strip() for a in aliases_raw.split(";") if a.strip()])
            candidate_terms.extend([a.strip() for a in aliases_raw.split(",") if a.strip()])

        matched = False
        for term in candidate_terms:
            if not term:
                continue
            try:
                pattern = _build_pattern(term)
                if pattern.search(resume_text):
                    matched = True
                    break
            except re.error:
                continue

        if matched:
            if category not in found_by_category:
                found_by_category[category] = []
            found_by_category[category].append(skill_name)
            all_found.append(skill_name)

    found_by_category["_all"] = sorted(set(all_found))
    return found_by_category


def flatten_skills(skills_by_category: dict) -> list:
    return skills_by_category.get("_all", [])
