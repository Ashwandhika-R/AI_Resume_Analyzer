"""
text_cleaner.py
Cleans raw extracted resume text while preserving technical tokens like
C++, C#, .NET, Node.js, scikit-learn, etc.
"""

import re

# Tokens that must never be damaged by cleaning/regex operations.
PROTECTED_TOKENS = [
    "C++", "C#", ".NET", "Node.js", "Next.js", "Vue.js", "React.js",
    "scikit-learn", "TensorFlow", "PyTorch", "Express.js", "ASP.NET",
    "D3.js", "Nuxt.js",
]


def _placeholder(i: int) -> str:
    return f"__PROTECTEDTOKEN{i}__"


def clean_text(raw_text: str) -> str:
    """
    Clean resume text: normalize whitespace, strip noisy symbols,
    lowercase for comparison purposes, but keep protected technical
    tokens intact.
    """
    if not raw_text:
        return ""

    text = raw_text

    # Step 1: protect special technical tokens by swapping them for placeholders
    protected_map = {}
    for idx, token in enumerate(PROTECTED_TOKENS):
        pattern = re.compile(re.escape(token), re.IGNORECASE)
        if pattern.search(text):
            ph = _placeholder(idx)
            protected_map[ph] = token
            text = pattern.sub(ph, text)

    # Step 2: remove non-printable / control characters
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", text)

    # Step 3: remove bullet/list noise characters
    text = re.sub(r"[•●▪◦‣∙·]", " ", text)

    # Step 4: collapse repeated punctuation noise (but keep single . , - / @ + #)
    text = re.sub(r"[_]{2,}", " ", text)
    text = re.sub(r"[=]{2,}", " ", text)
    text = re.sub(r"[-]{3,}", " ", text)

    # Step 5: collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()

    # Step 6: restore protected tokens
    for ph, token in protected_map.items():
        text = text.replace(ph, token)

    return text


def normalize_for_matching(text: str) -> str:
    """
    Lowercase + light normalization used specifically for TF-IDF / skill
    matching (does not need to preserve original casing, but still keeps
    the protected token *shape*, just lowercased safely).
    """
    cleaned = clean_text(text)
    return cleaned.lower()


def detect_sections(raw_text: str) -> dict:
    """
    Very lightweight resume-section detector based on common headings.
    Returns a dict of section_name -> bool (found or not).
    """
    text_lower = (raw_text or "").lower()

    section_keywords = {
        "Contact": ["email", "phone", "linkedin", "@"],
        "Summary": ["summary", "objective", "profile"],
        "Education": ["education", "b.tech", "bachelor", "degree", "university", "college"],
        "Skills": ["skills", "technical skills", "core competencies"],
        "Projects": ["projects", "project work"],
        "Experience": ["experience", "internship", "work history", "employment"],
        "Certifications": ["certification", "certificate", "nptel", "coursera"],
        "Achievements": ["achievement", "award", "honor", "accomplishment"],
    }

    found = {}
    for section, keywords in section_keywords.items():
        found[section] = any(kw in text_lower for kw in keywords)
    return found
