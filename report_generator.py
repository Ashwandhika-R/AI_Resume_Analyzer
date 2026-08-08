"""
report_generator.py
Builds a self-contained downloadable HTML career report summarizing the
resume analysis: health score, skills, top matches, roadmap, and the
Responsible AI disclaimer.
"""

from datetime import datetime
from utils import RESPONSIBLE_AI_DISCLAIMER, PROTECTED_ATTRIBUTES_NOTE


def _skills_html(skills_by_category: dict) -> str:
    blocks = []
    for category, skills in skills_by_category.items():
        if category == "_all" or not skills:
            continue
        chips = "".join(f"<span class='chip'>{s}</span>" for s in skills)
        blocks.append(f"<h4>{category}</h4><div class='chips'>{chips}</div>")
    return "".join(blocks) if blocks else "<p>No skills detected.</p>"


def _roadmap_html(roadmap: list) -> str:
    rows = "".join(
        f"<tr><td>{item['week']}</td><td>{item['focus']}</td><td>{item['detail']}</td></tr>"
        for item in roadmap
    )
    return f"<table><tr><th>Week</th><th>Focus</th><th>Detail</th></tr>{rows}</table>"


def _top_roles_html(ranked_roles: list, top_n: int = 3) -> str:
    rows = []
    medals = ["🥇 Best Match", "🥈 Strong Match", "🥉 Potential Match"]
    for i, role in enumerate(ranked_roles[:top_n]):
        label = medals[i] if i < len(medals) else f"Match #{i+1}"
        matching = ", ".join(role["matching_skills"]) or "None"
        missing = ", ".join(role["missing_skills"]) or "None"
        rows.append(
            f"<div class='role-card'><h4>{label}: {role['job_role']} — {role['overall_match']}%</h4>"
            f"<p><b>Matching skills:</b> {matching}</p>"
            f"<p><b>Missing skills:</b> {missing}</p></div>"
        )
    return "".join(rows)


def generate_html_report(candidate_filename: str, health_score: dict,
                          skills_by_category: dict, ranked_roles: list,
                          target_role_result: dict, roadmap: list,
                          suggestions: list) -> str:
    generated_on = datetime.now().strftime("%Y-%m-%d %H:%M")
    suggestions_html = "".join(f"<li>{s}</li>" for s in suggestions)

    target_section = ""
    if target_role_result:
        matching = ", ".join(target_role_result.get("matching_skills", [])) or "None"
        missing = ", ".join(target_role_result.get("missing_skills", [])) or "None"
        target_section = f"""
        <h3>Target Role: {target_role_result.get('job_role', '')}</h3>
        <p><b>Overall Match:</b> {target_role_result.get('overall_match', 0)}%
           (Skill Match: {target_role_result.get('skill_match', 0)}%,
            Semantic Match: {target_role_result.get('semantic_match', 0)}%)</p>
        <p><b>Matching skills:</b> {matching}</p>
        <p><b>Missing skills:</b> {missing}</p>
        """

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>AI Resume Analyzer — Career Report</title>
<style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; background:#0f172a; color:#e2e8f0; padding:30px; }}
    h1 {{ color:#38bdf8; }}
    h2, h3, h4 {{ color:#7dd3fc; }}
    .card {{ background:#1e293b; border-radius:12px; padding:20px; margin-bottom:20px; }}
    .chip {{ display:inline-block; background:#334155; color:#e2e8f0; padding:4px 10px;
             border-radius:20px; margin:3px; font-size:13px; }}
    table {{ width:100%; border-collapse:collapse; margin-top:10px; }}
    th, td {{ border:1px solid #334155; padding:8px; text-align:left; font-size:13px; }}
    th {{ background:#334155; }}
    .role-card {{ background:#111c33; border-left:4px solid #38bdf8; padding:10px 15px; margin-bottom:10px; border-radius:6px; }}
    .disclaimer {{ font-size:12px; color:#94a3b8; border-top:1px solid #334155; padding-top:15px; margin-top:30px; }}
</style>
</head>
<body>
    <h1>AI Resume Analyzer — Career Intelligence Report</h1>
    <p>Candidate file: <b>{candidate_filename}</b> &nbsp;|&nbsp; Generated on: {generated_on}</p>

    <div class="card">
        <h2>Resume Health Score: {health_score.get('total_score', 0)} / 100</h2>
        <p>Skills coverage: {health_score.get('skills_component', 0)}/25 &nbsp;|&nbsp;
           Completeness: {health_score.get('completeness_component', 0)}/25 &nbsp;|&nbsp;
           Job relevance: {health_score.get('relevance_component', 0)}/25 &nbsp;|&nbsp;
           Content depth: {health_score.get('depth_component', 0)}/25</p>
        <p style="font-size:12px;color:#94a3b8;">This is an estimated analytical score, not a recruiter decision.</p>
    </div>

    <div class="card">
        <h2>Extracted Skills</h2>
        {_skills_html(skills_by_category)}
    </div>

    <div class="card">
        <h2>Top Career Matches</h2>
        {_top_roles_html(ranked_roles)}
    </div>

    <div class="card">
        {target_section}
    </div>

    <div class="card">
        <h2>Personalized Learning Roadmap</h2>
        {_roadmap_html(roadmap)}
    </div>

    <div class="card">
        <h2>Resume Improvement Suggestions</h2>
        <ul>{suggestions_html}</ul>
    </div>

    <div class="disclaimer">
        <p><b>Responsible AI Disclaimer:</b> {RESPONSIBLE_AI_DISCLAIMER}</p>
        <p>{PROTECTED_ATTRIBUTES_NOTE}</p>
    </div>
</body>
</html>"""
    return html


def generate_pdf_report(candidate_filename: str, health_score: dict,
                         skills_by_category: dict, ranked_roles: list,
                         target_role_result: dict, roadmap: list,
                         suggestions: list) -> bytes:
    """
    Builds a downloadable PDF version of the career report using fpdf2.
    Kept intentionally simple/text-based (no external HTML-to-PDF engine)
    so it has no extra system dependencies beyond fpdf2.
    """
    from fpdf import FPDF
    from datetime import datetime

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    def _ascii_safe(text):
        replacements = {
            "\u2014": "-", "\u2013": "-", "\u2018": "'", "\u2019": "'",
            "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u2022": "-",
        }
        for src, dst in replacements.items():
            text = text.replace(src, dst)
        return text.encode("latin-1", errors="replace").decode("latin-1")

    def h1(text):
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, _ascii_safe(text), new_x="LMARGIN", new_y="NEXT")

    def h2(text):
        pdf.set_font("Helvetica", "B", 12)
        pdf.ln(2)
        pdf.cell(0, 8, _ascii_safe(text), new_x="LMARGIN", new_y="NEXT")

    def body(text):
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 6, _ascii_safe(text), new_x="LMARGIN", new_y="NEXT")

    h1("AI Resume Analyzer - Career Intelligence Report")
    body(f"Candidate file: {candidate_filename}")
    body(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    h2(f"Resume Health Score: {health_score.get('total_score', 0)} / 100")
    body(
        f"Skills coverage: {health_score.get('skills_component', 0)}/25 | "
        f"Completeness: {health_score.get('completeness_component', 0)}/25 | "
        f"Job relevance: {health_score.get('relevance_component', 0)}/25 | "
        f"Content depth: {health_score.get('depth_component', 0)}/25"
    )
    body("This is an estimated analytical score, not a recruiter decision.")

    h2("Extracted Skills")
    for category, skills in skills_by_category.items():
        if category == "_all" or not skills:
            continue
        body(f"{category}: {', '.join(skills)}")

    h2("Top Career Matches")
    medals = ["1st (Best Match)", "2nd (Strong Match)", "3rd (Potential Match)"]
    for i, role in enumerate(ranked_roles[:3]):
        label = medals[i] if i < len(medals) else f"Match #{i+1}"
        body(f"{label}: {role['job_role']} - {role['overall_match']}%")
        body(f"  Matching skills: {', '.join(role['matching_skills']) or 'None'}")
        body(f"  Missing skills: {', '.join(role['missing_skills']) or 'None'}")

    if target_role_result:
        h2(f"Target Role: {target_role_result.get('job_role', '')}")
        body(f"Overall Match: {target_role_result.get('overall_match', 0)}% "
             f"(Skill: {target_role_result.get('skill_match', 0)}%, "
             f"Semantic: {target_role_result.get('semantic_match', 0)}%)")
        body(f"Matching skills: {', '.join(target_role_result.get('matching_skills', [])) or 'None'}")
        body(f"Missing skills: {', '.join(target_role_result.get('missing_skills', [])) or 'None'}")

    h2("Personalized Learning Roadmap")
    for item in roadmap:
        body(f"{item['week']}: {item['focus']} - {item['detail']}")

    h2("Resume Improvement Suggestions")
    for s in suggestions:
        body(f"- {s}")

    h2("Responsible AI Disclaimer")
    body(RESPONSIBLE_AI_DISCLAIMER)
    body(PROTECTED_ATTRIBUTES_NOTE)

    return bytes(pdf.output())
