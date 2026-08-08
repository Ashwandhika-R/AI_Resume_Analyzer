"""
roadmap_generator.py
Generates a simple, dynamic week-by-week learning roadmap based on the
missing skills for a selected target role. Rule-based (no randomness):
missing skills are ordered by their appearance in the role's skill list,
grouped into weekly chunks, with a final portfolio-project week.
"""

import re


def generate_roadmap(missing_skills: list, role_name: str = "") -> list:
    """
    Returns a list of dicts: [{"week": "Week 1", "focus": "...", "detail": "..."}]
    """
    if not missing_skills:
        return [{
            "week": "Week 1",
            "focus": "Portfolio Project",
            "detail": (
                f"Great news — your resume already covers the key skills for "
                f"{role_name or 'this role'}. Use this week to build one more "
                f"portfolio project that showcases these skills together."
            ),
        }]

    roadmap = []
    week_num = 1

    # Group missing skills into chunks of up to 2 per week for a realistic pace
    chunk_size = 2
    chunks = [missing_skills[i:i + chunk_size] for i in range(0, len(missing_skills), chunk_size)]

    for chunk in chunks:
        focus = " & ".join(chunk)
        roadmap.append({
            "week": f"Week {week_num}",
            "focus": focus,
            "detail": (
                f"Learn the fundamentals of {focus} through a short course or "
                f"official documentation, then complete one hands-on exercise "
                f"using each skill."
            ),
        })
        week_num += 1

    # Always end with a capstone/portfolio week
    roadmap.append({
        "week": f"Week {week_num}",
        "focus": "Portfolio Project",
        "detail": (
            f"Build one small end-to-end project for {role_name or 'your target role'} "
            f"that combines the newly learned skills above with what your resume "
            f"already demonstrates, then add it to your GitHub/portfolio."
        ),
    })

    return roadmap


def generate_resume_suggestions(sections_found: dict, num_skills: int,
                                 num_projects_detected: int, raw_text: str = "") -> list:
    """
    Rule-based, constructive resume improvement suggestions.
    Never invents information — only reacts to what was/was not detected.
    """
    suggestions = []

    if not sections_found.get("Summary", False):
        suggestions.append(
            "Add a short 2-3 line professional summary at the top highlighting your focus area."
        )
    if not sections_found.get("Projects", False):
        suggestions.append(
            "Add a dedicated Projects section — recruiters scan for this section specifically."
        )
    if not sections_found.get("Certifications", False):
        suggestions.append(
            "List relevant certifications (e.g. NPTEL, Coursera, IBM) if you have completed any."
        )
    if not sections_found.get("Experience", False):
        suggestions.append(
            "If you have internships or part-time roles, add an Experience section — "
            "even short ones add credibility."
        )
    if num_skills < 15:
        suggestions.append(
            "Your resume lists relatively few detectable technical skills. Consider adding "
            "a clear Skills section listing the tools and technologies you've used."
        )
    if num_projects_detected == 0:
        suggestions.append(
            "No clear project keywords were detected. Describe 1-2 projects with the "
            "technologies used and a measurable outcome (e.g. accuracy, users, time saved)."
        )

    has_numbers = bool(re.search(r"\d+(\.\d+)?%|\b\d{2,}\b", raw_text or ""))
    if not has_numbers:
        suggestions.append(
            "Add quantified outcomes (e.g. '99% accuracy', 'reduced time by 40%') to make "
            "your project/experience bullet points more measurable."
        )
    if len(raw_text or "") < 1500:
        suggestions.append(
            "Your resume content is on the shorter side — consider expanding project "
            "descriptions with the problem, approach, and result for each."
        )

    if not suggestions:
        suggestions.append(
            "Your resume already covers the core sections well. Focus on quantifying "
            "outcomes (numbers, percentages, impact) in your project/experience bullet points."
        )

    return suggestions


def check_ats_compatibility(sections_found: dict, raw_text: str, num_skills: int) -> dict:
    """
    Heuristic ATS (Applicant Tracking System) compatibility check based
    purely on extracted text. Deliberately strict/conservative — a perfect
    100 should be rare, since real ATS parsers fail on many subtle issues
    that plain text extraction alone can hint at (missing links, weak
    formatting, non-actionable bullets, table/column artifacts, etc.).
    Returns a dict with a 0-95 ats_score (capped, see note below) and a
    list of flagged issues (or passed checks if none are found).
    """
    import re
    issues = []
    passed = []
    points = 100

    text = raw_text or ""

    # 1. Contact info
    has_email = bool(re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text))
    has_phone = bool(re.search(r"(\+?\d[\d\-\s]{8,}\d)", text))
    if not has_email:
        issues.append("No email address detected — ATS systems and recruiters may not be able to contact you.")
        points -= 15
    else:
        passed.append("Email address detected.")
    if not has_phone:
        issues.append("No phone number detected — add one in a standard, plain-text format.")
        points -= 10
    else:
        passed.append("Phone number detected.")

    # 2. Standard section headers
    standard_headers = ["Education", "Skills", "Experience", "Projects"]
    missing_headers = [h for h in standard_headers if not sections_found.get(h, False)]
    if missing_headers:
        issues.append(
            f"Missing standard ATS-friendly section headers: {', '.join(missing_headers)}. "
            f"ATS parsers rely on clear headers like 'Skills' or 'Experience' to categorize content."
        )
        points -= 8 * len(missing_headers)
    else:
        passed.append("All standard section headers (Education, Skills, Experience, Projects) detected.")

    # 3. Skill keyword density
    if num_skills < 10:
        issues.append(
            "Very few machine-readable skills detected — ATS keyword matching may rank this "
            "resume low. Add an explicit Skills section with plain-text tool names."
        )
        points -= 15
    elif num_skills < 18:
        issues.append(
            "Skill keyword count is moderate — listing a few more relevant tools/technologies "
            "could improve ATS keyword matching."
        )
        points -= 5
    else:
        passed.append(f"Strong skill keyword density ({num_skills} distinct skills detected).")

    # 4. Content length
    wc = len(re.findall(r"\b\w[\w\+\#\.]*\b", text))
    if wc < 150:
        issues.append("Resume content is quite short — ATS systems may score it as incomplete.")
        points -= 10
    elif wc > 1200:
        issues.append("Resume content is very long — consider trimming to 1-2 pages for both ATS and recruiter readability.")
        points -= 5
    else:
        passed.append("Resume length falls within a typical, ATS-friendly range.")

    # 5. Professional profile links (LinkedIn/GitHub/portfolio)
    has_linkedin = bool(re.search(r"linkedin\.com", text, re.IGNORECASE))
    has_github = bool(re.search(r"github\.com", text, re.IGNORECASE))
    if not (has_linkedin or has_github):
        issues.append(
            "No LinkedIn or GitHub profile link detected — adding one gives ATS systems and "
            "recruiters an easy way to verify your work."
        )
        points -= 8
    else:
        passed.append("Professional profile link (LinkedIn/GitHub) detected.")

    # 6. Action-verb usage at the start of bullet-style lines
    action_verbs = [
        "built", "developed", "designed", "implemented", "created", "led",
        "managed", "improved", "analyzed", "automated", "deployed",
        "optimized", "researched", "collaborated", "achieved", "reduced",
        "increased", "trained",
    ]
    lines = [ln.strip() for ln in re.split(r"[\n\.]", text) if ln.strip()]
    bullet_like = [ln for ln in lines if len(ln.split()) >= 4][:30]  # sample of sentence-like lines
    if bullet_like:
        action_led = sum(
            1 for ln in bullet_like
            if ln.split()[0].lower().rstrip(",:;") in action_verbs
        )
        action_ratio = action_led / len(bullet_like)
        if action_ratio < 0.15:
            issues.append(
                "Few bullet points appear to start with strong action verbs (e.g. 'Built', "
                "'Developed', 'Led'). Rewriting project/experience bullets to start with an "
                "action verb improves both ATS parsing and recruiter readability."
            )
            points -= 7
        else:
            passed.append("Good use of action-verb-led bullet points detected.")

    # 7. Bullet/list structure presence (rough proxy: repeated short lines or dash/number markers)
    has_bullet_markers = bool(re.search(r"(^|\n)\s*[-•▪●\u2022]", raw_text or ""))
    if not has_bullet_markers and wc > 200:
        issues.append(
            "No clear bullet-point markers detected in a resume of this length — dense "
            "paragraphs can be harder for ATS systems (and recruiters) to parse than bullets."
        )
        points -= 5

    if not issues:
        issues = ["No major ATS red flags detected across the checks above."] + [f"✓ {p}" for p in passed]
    else:
        issues = issues + [f"✓ {p}" for p in passed]

    # Cap: never show a perfect, unearned 100 — a genuinely strong resume
    # still tops out at 95, since text-only analysis can't verify true
    # ATS-parseability (fonts, columns, embedded objects, etc.).
    points = max(0, min(95, points))
    return {"ats_score": points, "issues": issues}
