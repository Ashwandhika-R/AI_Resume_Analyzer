"""
job_matcher.py
Core matching engine: combines TF-IDF cosine similarity (semantic/text
match) with explicit skill overlap (skill match) into a single, explainable
Overall Match Score (0-100).

Scoring formula (documented, deterministic, no randomness):
    Overall Match = 0.5 * Skill Match + 0.5 * Semantic Match

Skill Match  = (# required+preferred skills found in resume) / (# total role skills) * 100
Semantic Match = TF-IDF cosine similarity(resume_text, role_text) * 100
"""

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

JOB_ROLES_PATH = "data/job_roles.csv"


def load_job_roles(path: str = JOB_ROLES_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["required_skills_list"] = df["required_skills"].fillna("").apply(
        lambda s: [x.strip() for x in s.split(";") if x.strip()]
    )
    df["preferred_skills_list"] = df["preferred_skills"].fillna("").apply(
        lambda s: [x.strip() for x in s.split(";") if x.strip()]
    )
    return df


def _skill_match_score(resume_skills: list, role_skills: list) -> float:
    if not role_skills:
        return 0.0
    resume_skills_lower = {s.lower() for s in resume_skills}
    role_skills_lower = [s.lower() for s in role_skills]
    matched = [s for s in role_skills_lower if s in resume_skills_lower]
    return (len(matched) / len(role_skills_lower)) * 100


def _semantic_match_score(resume_text: str, role_text: str) -> float:
    if not resume_text.strip() or not role_text.strip():
        return 0.0
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        tfidf_matrix = vectorizer.fit_transform([resume_text, role_text])
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return float(similarity) * 100
    except ValueError:
        # e.g. empty vocabulary after stop-word removal
        return 0.0


def match_resume_to_role(resume_text: str, resume_skills: list, role_row: pd.Series) -> dict:
    all_role_skills = list(dict.fromkeys(
        role_row["required_skills_list"] + role_row["preferred_skills_list"]
    ))
    role_text = " ".join(all_role_skills) + " " + str(role_row.get("description", ""))

    skill_score = _skill_match_score(resume_skills, all_role_skills)
    semantic_score = _semantic_match_score(resume_text, role_text)
    overall = round(0.5 * skill_score + 0.5 * semantic_score, 1)

    resume_skills_lower = {s.lower() for s in resume_skills}
    matching_skills = [s for s in all_role_skills if s.lower() in resume_skills_lower]
    missing_skills = [s for s in all_role_skills if s.lower() not in resume_skills_lower]

    return {
        "job_role": role_row["job_role"],
        "category": role_row.get("category", ""),
        "description": role_row.get("description", ""),
        "skill_match": round(skill_score, 1),
        "semantic_match": round(semantic_score, 1),
        "overall_match": overall,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "required_skills": role_row["required_skills_list"],
        "preferred_skills": role_row["preferred_skills_list"],
    }


def rank_all_roles(resume_text: str, resume_skills: list, roles_df: pd.DataFrame = None) -> list:
    if roles_df is None:
        roles_df = load_job_roles()

    results = [
        match_resume_to_role(resume_text, resume_skills, row)
        for _, row in roles_df.iterrows()
    ]
    results.sort(key=lambda r: r["overall_match"], reverse=True)
    return results


def match_against_custom_description(resume_text: str, resume_skills: list,
                                      job_description: str) -> dict:
    """
    Compares a resume against a free-text job description pasted by the user
    (Job Description Analyzer feature). Skill overlap is computed by
    checking which known resume skills appear as words in the description.
    """
    from skill_extractor import load_skill_dictionary, extract_skills

    skill_df = load_skill_dictionary()
    jd_skills_by_cat = extract_skills(job_description, skill_df)
    jd_skills = jd_skills_by_cat.get("_all", [])

    skill_score = _skill_match_score(resume_skills, jd_skills) if jd_skills else 0.0
    semantic_score = _semantic_match_score(resume_text, job_description)
    overall = round(0.5 * skill_score + 0.5 * semantic_score, 1)

    resume_skills_lower = {s.lower() for s in resume_skills}
    matching_skills = [s for s in jd_skills if s.lower() in resume_skills_lower]
    missing_skills = [s for s in jd_skills if s.lower() not in resume_skills_lower]

    return {
        "skill_match": round(skill_score, 1),
        "semantic_match": round(semantic_score, 1),
        "overall_match": overall,
        "jd_skills_detected": jd_skills,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
    }


def compute_resume_health_score(resume_text: str, resume_skills: list,
                                 sections_found: dict, best_match_score: float) -> dict:
    """
    Resume Health Score out of 100. Documented, deterministic breakdown:
      - Skills coverage        : 25 pts (scaled from number of distinct skills, capped at 20 skills)
      - Resume completeness    : 25 pts (scaled from sections detected out of 8)
      - Job relevance          : 25 pts (scaled from best role match score)
      - Content depth          : 25 pts (scaled from word count, capped at 400 words)
    This is an ESTIMATED analytical score, not a recruiter decision.
    """
    from utils import word_count, clamp

    num_skills = len(resume_skills)
    skills_component = clamp((num_skills / 20) * 25, 0, 25)

    sections_detected = sum(1 for v in sections_found.values() if v)
    completeness_component = clamp((sections_detected / 8) * 25, 0, 25)

    relevance_component = clamp((best_match_score / 100) * 25, 0, 25)

    wc = word_count(resume_text)
    depth_component = clamp((wc / 400) * 25, 0, 25)

    total = round(skills_component + completeness_component + relevance_component + depth_component, 1)

    return {
        "total_score": total,
        "skills_component": round(skills_component, 1),
        "completeness_component": round(completeness_component, 1),
        "relevance_component": round(relevance_component, 1),
        "depth_component": round(depth_component, 1),
        "sections_detected": sections_detected,
        "num_skills": num_skills,
        "word_count": wc,
    }
