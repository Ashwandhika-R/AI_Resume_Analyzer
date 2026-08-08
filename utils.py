"""
utils.py
Shared constants, disclaimers, and small helper functions used across AI Resume Analyzer.
"""

import re

APP_NAME = "AI Resume Analyzer"
TAGLINE = "Understand your resume. Discover your best-fit career path."

RESPONSIBLE_AI_DISCLAIMER = (
    "AI Resume Analyzer provides analytical guidance based on job-related resume "
    "information. Match scores are estimates and should not be used as "
    "automatic hiring or rejection decisions. Missing keywords do not "
    "necessarily mean missing ability."
)

PROTECTED_ATTRIBUTES_NOTE = (
    "This system never uses gender, age, religion, nationality, photographs, "
    "marital status, disability, or other protected characteristics in any "
    "scoring or recommendation logic. Only job-related resume content "
    "(skills, projects, education, experience) is analyzed."
)

MAX_FILE_SIZE_MB = 10
MIN_RESUME_WORDS = 30  # below this we warn the resume text looks too sparse

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def is_allowed_file(filename: str) -> bool:
    filename = (filename or "").lower()
    return any(filename.endswith(ext) for ext in ALLOWED_EXTENSIONS)


def word_count(text: str) -> int:
    if not text:
        return 0
    return len(re.findall(r"\b\w[\w\+\#\.]*\b", text))


def safe_round(value, digits=1):
    try:
        return round(float(value), digits)
    except (TypeError, ValueError):
        return 0.0


def clamp(value, low=0, high=100):
    return max(low, min(high, value))
