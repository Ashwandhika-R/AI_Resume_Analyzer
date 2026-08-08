"""
skill_trends.py
Curated, manually-defined "market awareness" insight showing which skills
appear most frequently across the job-role dataset, and how a candidate's
detected skills line up with that demand. Fully static/transparent data —
no external API or live scraping involved, so it always works offline.
"""

import pandas as pd
from collections import Counter


def compute_skill_demand(roles_df: pd.DataFrame) -> pd.DataFrame:
    """
    Counts how many job roles list each skill as required or preferred,
    across the whole job_roles.csv dataset. Higher count = more
    cross-role demand.
    """
    counter = Counter()
    for _, row in roles_df.iterrows():
        for skill in row.get("required_skills_list", []) + row.get("preferred_skills_list", []):
            counter[skill] += 1

    demand_df = pd.DataFrame(
        [{"skill": s, "roles_requiring": c} for s, c in counter.items()]
    ).sort_values("roles_requiring", ascending=False).reset_index(drop=True)
    return demand_df


def match_candidate_to_demand(resume_skills: list, demand_df: pd.DataFrame, top_n: int = 10) -> dict:
    """
    Returns the top in-demand skills across the dataset, split into
    which ones the candidate already has vs. still needs.
    """
    resume_skills_lower = {s.lower() for s in resume_skills}
    top_demand = demand_df.head(top_n)

    has = []
    missing = []
    for _, row in top_demand.iterrows():
        entry = {"skill": row["skill"], "roles_requiring": int(row["roles_requiring"])}
        if row["skill"].lower() in resume_skills_lower:
            has.append(entry)
        else:
            missing.append(entry)

    return {"top_demand": top_demand, "has": has, "missing": missing}
