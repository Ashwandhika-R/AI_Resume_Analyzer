"""
app.py
AI Resume Analyzer — Intelligent Resume & Career Intelligence Platform
Main Streamlit entry point. Run with: streamlit run app.py
"""

import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import (
    APP_NAME, TAGLINE, RESPONSIBLE_AI_DISCLAIMER, PROTECTED_ATTRIBUTES_NOTE,
    MAX_FILE_SIZE_MB, MIN_RESUME_WORDS, is_allowed_file, word_count,
)
from resume_parser import parse_resume, ResumeParsingError
from text_cleaner import clean_text, normalize_for_matching, detect_sections
from skill_extractor import load_skill_dictionary, extract_skills, CATEGORY_ORDER
from job_matcher import (
    load_job_roles, rank_all_roles, match_against_custom_description,
    compute_resume_health_score,
)
from roadmap_generator import generate_roadmap, generate_resume_suggestions, check_ats_compatibility
from report_generator import generate_html_report, generate_pdf_report
from demo_data import DEMO_RESUME_TEXT, DEMO_FILENAME
from skill_trends import compute_skill_demand, match_candidate_to_demand

# --------------------------------------------------------------------------
# PAGE CONFIG & GLOBAL STYLE
# --------------------------------------------------------------------------

st.set_page_config(
    page_title=APP_NAME,
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
.stApp {
    background: linear-gradient(160deg, #0b1224 0%, #0f1b33 100%);
    color: #e2e8f0;
}
.glass-card {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
    padding: 22px 26px;
    margin-bottom: 18px;
    backdrop-filter: blur(6px);
}
.header-title {
    font-size: 2.4rem;
    font-weight: 800;
    background: linear-gradient(90deg, #38bdf8, #818cf8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0;
}
.header-tagline {
    color: #94a3b8;
    font-size: 1.05rem;
    margin-top: 2px;
}
.chip {
    display: inline-block;
    background: rgba(56, 189, 248, 0.12);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.35);
    padding: 5px 12px;
    border-radius: 20px;
    margin: 4px;
    font-size: 0.85rem;
}
.role-card {
    background: rgba(255,255,255,0.05);
    border-left: 4px solid #38bdf8;
    border-radius: 10px;
    padding: 14px 18px;
    margin-bottom: 14px;
}
.disclaimer-box {
    background: rgba(251, 191, 36, 0.08);
    border: 1px solid rgba(251, 191, 36, 0.3);
    border-radius: 12px;
    padding: 14px 18px;
    font-size: 0.85rem;
    color: #fcd34d;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# --------------------------------------------------------------------------
# CACHED DATA LOADERS
# --------------------------------------------------------------------------

@st.cache_data
def get_skill_dictionary():
    return load_skill_dictionary()


@st.cache_data
def get_job_roles():
    return load_job_roles()


# --------------------------------------------------------------------------
# SESSION STATE INIT
# --------------------------------------------------------------------------

for key, default in {
    "resume_raw_text": None,
    "resume_clean_text": None,
    "resume_filename": None,
    "skills_by_category": None,
    "sections_found": None,
    "ranked_roles": None,
    "health_score": None,
    "is_demo": False,
    "previous_health_score": None,
    "previous_filename": None,
    "previous_num_skills": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# --------------------------------------------------------------------------
# CORE ANALYSIS PIPELINE
# --------------------------------------------------------------------------

def run_analysis(filename: str, raw_text: str):
    """Runs the full analysis pipeline and stores results in session_state."""
    # Snapshot the previous analysis (if any) so we can show improvement deltas
    if st.session_state.ranked_roles is not None:
        st.session_state.previous_health_score = st.session_state.health_score
        st.session_state.previous_filename = st.session_state.resume_filename
        st.session_state.previous_num_skills = len(
            st.session_state.skills_by_category.get("_all", [])
        ) if st.session_state.skills_by_category else None

    cleaned = clean_text(raw_text)
    skill_df = get_skill_dictionary()
    skills_by_category = extract_skills(cleaned, skill_df)
    sections_found = detect_sections(raw_text)

    roles_df = get_job_roles()
    all_skills_flat = skills_by_category.get("_all", [])
    matching_text = normalize_for_matching(raw_text)
    ranked_roles = rank_all_roles(matching_text, all_skills_flat, roles_df)

    best_score = ranked_roles[0]["overall_match"] if ranked_roles else 0
    health_score = compute_resume_health_score(
        raw_text, all_skills_flat, sections_found, best_score
    )

    st.session_state.resume_raw_text = raw_text
    st.session_state.resume_clean_text = cleaned
    st.session_state.resume_filename = filename
    st.session_state.skills_by_category = skills_by_category
    st.session_state.sections_found = sections_found
    st.session_state.ranked_roles = ranked_roles
    st.session_state.health_score = health_score


def has_analysis() -> bool:
    return st.session_state.ranked_roles is not None


# --------------------------------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------------------------------

st.sidebar.markdown("## AI Resume Analyzer")
st.sidebar.caption(TAGLINE)

PAGES = [
    "🏠 Home",
    "📄 Resume Analyzer",
    "🎯 Career Match",
    "🧠 Skill Intelligence",
    "📊 Analytics",
    "🗺️ Learning Roadmap",
    "📝 Job Description Match",
    "🆚 Resume Comparison",
    "📥 Reports",
    "ℹ️ About",
]
if "_pending_nav" in st.session_state:
    st.session_state["nav_page"] = st.session_state.pop("_pending_nav")

if "nav_page" not in st.session_state:
    st.session_state.nav_page = PAGES[0]

page = st.sidebar.radio("Navigate", PAGES, key="nav_page", label_visibility="collapsed")

st.sidebar.markdown("---")
if has_analysis():
    st.sidebar.success(f"Loaded: {st.session_state.resume_filename}")
else:
    st.sidebar.info("No resume analyzed yet. Go to Resume Analyzer.")


# --------------------------------------------------------------------------
# PAGE: HOME
# --------------------------------------------------------------------------

def render_home():
    st.markdown('<p class="header-title">AI Resume Analyzer</p>', unsafe_allow_html=True)
    st.markdown('<p class="header-tagline">AI-Powered Resume & Career Intelligence — '
                'turn your resume into your career roadmap.</p>', unsafe_allow_html=True)
    st.write("")

    cols = st.columns(4)
    feature_blurbs = [
        ("📄 Resume Analysis", "Upload a PDF/DOCX resume and get an instant health score."),
        ("🎯 Career Matching", "See how you rank against 10 real-world AI/tech job roles."),
        ("🧠 Skill Intelligence", "Skills grouped into clear categories with gap analysis."),
        ("🚀 Learning Roadmap", "A dynamic, week-by-week plan built from your skill gaps."),
    ]
    for col, (title, desc) in zip(cols, feature_blurbs):
        with col:
            st.markdown(f"<div class='glass-card'><h4>{title}</h4><p style='color:#94a3b8;font-size:0.9rem'>{desc}</p></div>",
                        unsafe_allow_html=True)

    st.markdown("### Get started")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("➡️ Go to Resume Analyzer", use_container_width=True):
            st.session_state["_pending_nav"] = "📄 Resume Analyzer"
            st.rerun()
    with c2:
        if st.button("🎬 Try Demo Resume", use_container_width=True):
            run_analysis(DEMO_FILENAME, DEMO_RESUME_TEXT)
            st.session_state.is_demo = True
            st.success("Demo resume loaded! Explore the other tabs from the sidebar.")

    st.markdown(f"<div class='disclaimer-box'>⚠️ {RESPONSIBLE_AI_DISCLAIMER}</div>", unsafe_allow_html=True)


# --------------------------------------------------------------------------
# PAGE: RESUME ANALYZER
# --------------------------------------------------------------------------

def render_resume_analyzer():
    st.header("📄 Resume Analyzer")
    st.caption("Upload a PDF or DOCX resume. Nothing is stored permanently — "
               "processing happens in memory for this session only.")

    tab1, tab2 = st.tabs(["Upload Resume", "Try Demo Resume"])

    with tab1:
        uploaded = st.file_uploader("Upload your resume", type=["pdf", "docx", "txt"])
        if uploaded is not None:
            if not is_allowed_file(uploaded.name):
                st.error("Unsupported file type. Please upload a PDF, DOCX, or TXT file.")
            elif uploaded.size > MAX_FILE_SIZE_MB * 1024 * 1024:
                st.error(f"File too large. Please upload a file under {MAX_FILE_SIZE_MB} MB.")
            else:
                try:
                    with st.spinner("Extracting and analyzing your resume..."):
                        raw_text = parse_resume(uploaded.name, uploaded.getvalue())
                        if word_count(raw_text) < MIN_RESUME_WORDS:
                            st.warning(
                                "This resume contains very little extractable text. "
                                "Results may be limited. If this is a scanned PDF, try "
                                "uploading a text-based version instead."
                            )
                        run_analysis(uploaded.name, raw_text)
                        st.session_state.is_demo = False
                    st.success(f"Analysis complete for **{uploaded.name}**!")
                except ResumeParsingError as e:
                    st.error(f"Could not process this file: {e}")

    with tab2:
        st.write("No resume handy? Load a fictional sample resume to explore every feature.")
        if st.button("🎬 Load Demo Resume", key="demo_btn_2"):
            run_analysis(DEMO_FILENAME, DEMO_RESUME_TEXT)
            st.session_state.is_demo = True
            st.success("Demo resume loaded!")

    if has_analysis():
        st.markdown("---")
        if st.session_state.is_demo:
            st.info("📌 You are viewing results for the **demo (fictional) resume**.")

        health = st.session_state.health_score
        col1, col2, col3 = st.columns([1.2, 1, 1])
        with col1:
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=health["total_score"],
                title={"text": "Resume Health Score"},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": "#38bdf8"},
                    "steps": [
                        {"range": [0, 40], "color": "#7f1d1d"},
                        {"range": [40, 70], "color": "#78350f"},
                        {"range": [70, 100], "color": "#14532d"},
                    ],
                },
            ))
            fig.update_layout(height=280, margin=dict(t=40, b=10, l=10, r=10),
                              paper_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            st.metric("Skills Detected", health["num_skills"])
            st.metric("Sections Found", f"{health['sections_detected']} / 8")
        with col3:
            st.metric("Word Count", health["word_count"])

        best_role = st.session_state.ranked_roles[0]
        st.markdown(
            f"**🏆 Top Role Match:** {best_role['job_role']} — {best_role['overall_match']}% match"
        )

        st.caption("Resume Health Score is an estimated analytical score based on skills, "
                   "completeness, job relevance, and content depth — not a recruiter decision.")

        if st.session_state.previous_health_score is not None:
            prev = st.session_state.previous_health_score
            curr = health
            score_delta = round(curr["total_score"] - prev["total_score"], 1)
            skills_delta = curr["num_skills"] - (st.session_state.previous_num_skills or 0)
            st.markdown("---")
            st.subheader("🔁 Version Comparison")
            st.caption(f"Comparing this analysis against your previous upload in this "
                      f"session: **{st.session_state.previous_filename}**")
            vc1, vc2 = st.columns(2)
            with vc1:
                st.metric("Health Score Change", f"{curr['total_score']}",
                         delta=f"{score_delta:+.1f} vs previous")
            with vc2:
                st.metric("Skills Detected Change", f"{curr['num_skills']}",
                         delta=f"{skills_delta:+d} vs previous")

        st.subheader("📋 Resume Structure")
        sec_cols = st.columns(4)
        for i, (section, found) in enumerate(st.session_state.sections_found.items()):
            icon = "✅" if found else "⚠️"
            with sec_cols[i % 4]:
                st.write(f"{icon} {section}")


# --------------------------------------------------------------------------
# PAGE: CAREER MATCH
# --------------------------------------------------------------------------

def render_career_match():
    st.header("🎯 Career Match")
    if not has_analysis():
        st.warning("Please analyze a resume first (Resume Analyzer tab, or Try Demo Resume).")
        return

    ranked = st.session_state.ranked_roles
    medals = ["🥇 Best Match", "🥈 Strong Match", "🥉 Potential Match"]

    st.subheader("Top 3 Career Matches")
    for i, role in enumerate(ranked[:3]):
        label = medals[i] if i < len(medals) else f"Match #{i+1}"
        with st.container():
            st.markdown(f"<div class='role-card'>", unsafe_allow_html=True)
            st.markdown(f"#### {label}: {role['job_role']} — {role['overall_match']}%")
            st.caption(role["description"])
            c1, c2 = st.columns(2)
            with c1:
                st.write("**✅ Matching skills**")
                st.write(", ".join(role["matching_skills"]) or "None detected")
            with c2:
                st.write("**❌ Missing skills**")
                st.write(", ".join(role["missing_skills"]) or "None — full coverage!")
            with st.expander("How this score was calculated"):
                st.write(f"Skill Match: {role['skill_match']}% &nbsp;|&nbsp; "
                        f"Semantic/Text Match: {role['semantic_match']}% &nbsp;|&nbsp; "
                        f"Overall Match: {role['overall_match']}%")
                st.caption("Overall Match = 0.5 × Skill Match + 0.5 × Semantic Match "
                          "(TF-IDF cosine similarity). Scores change logically as your "
                          "skills/resume content change — nothing here is random.")
            st.markdown("</div>", unsafe_allow_html=True)

    st.subheader("All Roles Ranked")
    df = pd.DataFrame([
        {
            "Job Role": r["job_role"],
            "Overall Match %": r["overall_match"],
            "Skill Match %": r["skill_match"],
            "Semantic Match %": r["semantic_match"],
            "Category": r["category"],
        } for r in ranked
    ])
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Career Match Radar")
    top_roles = ranked[:6]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=[r["overall_match"] for r in top_roles] + [top_roles[0]["overall_match"]],
        theta=[r["job_role"] for r in top_roles] + [top_roles[0]["job_role"]],
        fill="toself", name="Match %", line_color="#38bdf8",
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False, height=460,
        paper_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0",
    )
    st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------
# PAGE: SKILL INTELLIGENCE
# --------------------------------------------------------------------------

def render_skill_intelligence():
    st.header("🧠 Skill Intelligence")
    if not has_analysis():
        st.warning("Please analyze a resume first (Resume Analyzer tab, or Try Demo Resume).")
        return

    skills_by_cat = st.session_state.skills_by_category
    total = len(skills_by_cat.get("_all", []))
    st.metric("Total Distinct Skills Detected", total)

    for category in CATEGORY_ORDER:
        skills = skills_by_cat.get(category, [])
        if not skills:
            continue
        st.markdown(f"**{category}**")
        chips_html = "".join(f"<span class='chip'>{s}</span>" for s in skills)
        st.markdown(f"<div>{chips_html}</div>", unsafe_allow_html=True)
        st.write("")

    st.markdown("---")
    st.subheader("🔥 Skill Gap Heatmap")
    st.caption("Select a target role to see which of its important skills are strong, "
               "partial, or missing in your resume. Keyword absence does not necessarily "
               "mean lack of ability — this is a guide, not a judgment.")

    roles_df = get_job_roles()
    role_names = roles_df["job_role"].tolist()
    selected_role = st.selectbox("Target role", role_names, key="heatmap_role")

    role_result = next((r for r in st.session_state.ranked_roles if r["job_role"] == selected_role), None)
    if role_result:
        all_role_skills = list(dict.fromkeys(role_result["required_skills"] + role_result["preferred_skills"]))
        resume_skills_lower = {s.lower() for s in skills_by_cat.get("_all", [])}
        rows = []
        for skill in all_role_skills:
            if skill.lower() in resume_skills_lower:
                status = "🟢 Strong"
            elif skill in role_result.get("preferred_skills", []):
                status = "🟡 Partial (preferred, not detected)"
            else:
                status = "🔴 Missing (required)"
            rows.append({"Skill": skill, "Status": status})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# --------------------------------------------------------------------------
# PAGE: ANALYTICS
# --------------------------------------------------------------------------

def render_analytics():
    st.header("📊 Analytics")
    if not has_analysis():
        st.warning("Please analyze a resume first (Resume Analyzer tab, or Try Demo Resume).")
        return

    ranked = st.session_state.ranked_roles
    skills_by_cat = st.session_state.skills_by_category

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Match Score by Role")
        df = pd.DataFrame([{"Role": r["job_role"], "Match %": r["overall_match"]} for r in ranked])
        fig = go.Figure(go.Bar(x=df["Match %"], y=df["Role"], orientation="h",
                                marker_color="#38bdf8"))
        fig.update_layout(height=420, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          font_color="#e2e8f0", xaxis=dict(range=[0, 100]))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Skills by Category")
        cat_counts = {cat: len(skills_by_cat.get(cat, [])) for cat in CATEGORY_ORDER
                      if skills_by_cat.get(cat)}
        if cat_counts:
            fig2 = go.Figure(go.Pie(labels=list(cat_counts.keys()), values=list(cat_counts.values()),
                                    hole=0.45))
            fig2.update_layout(height=420, paper_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0")
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No skills detected to chart yet.")

    st.subheader("Resume Health Score Breakdown")
    health = st.session_state.health_score
    breakdown_df = pd.DataFrame([
        {"Component": "Skills Coverage", "Points": health["skills_component"], "Max": 25},
        {"Component": "Completeness", "Points": health["completeness_component"], "Max": 25},
        {"Component": "Job Relevance", "Points": health["relevance_component"], "Max": 25},
        {"Component": "Content Depth", "Points": health["depth_component"], "Max": 25},
    ])
    st.dataframe(breakdown_df, use_container_width=True, hide_index=True)


# --------------------------------------------------------------------------
# PAGE: LEARNING ROADMAP
# --------------------------------------------------------------------------

def render_learning_roadmap():
    st.header("🗺️ Learning Roadmap")
    if not has_analysis():
        st.warning("Please analyze a resume first (Resume Analyzer tab, or Try Demo Resume).")
        return

    roles_df = get_job_roles()
    role_names = roles_df["job_role"].tolist()
    selected_role = st.selectbox("Choose a target role for your roadmap", role_names, key="roadmap_role")

    role_result = next((r for r in st.session_state.ranked_roles if r["job_role"] == selected_role), None)
    if role_result:
        st.metric("Current Match for this role", f"{role_result['overall_match']}%")
        roadmap = generate_roadmap(role_result["missing_skills"], selected_role)

        for item in roadmap:
            with st.expander(f"{item['week']}: {item['focus']}", expanded=False):
                st.write(item["detail"])

        st.markdown("---")
        st.subheader("✍️ Resume Improvement Suggestions")
        skills_flat = st.session_state.skills_by_category.get("_all", [])
        num_projects = st.session_state.resume_raw_text.lower().count("project")
        suggestions = generate_resume_suggestions(
            st.session_state.sections_found, len(skills_flat), num_projects,
            st.session_state.resume_raw_text
        )
        for s in suggestions:
            st.write(f"- {s}")

        st.markdown("---")
        st.subheader("🤖 ATS Compatibility Check")
        st.caption("Checks your resume text for common Applicant Tracking System (ATS) "
                   "parsing pitfalls — this is a heuristic check, not a guarantee.")
        ats_result = check_ats_compatibility(
            st.session_state.sections_found, st.session_state.resume_raw_text, len(skills_flat)
        )
        st.metric("ATS Compatibility Score", f"{ats_result['ats_score']} / 100")
        for issue in ats_result["issues"]:
            st.write(f"- {issue}")

        st.markdown("---")
        st.subheader("📈 Skill Trend Insight")
        st.caption("Shows the most cross-role in-demand skills across this app's 10-role "
                   "dataset, and how your resume lines up. This is curated, static data — "
                   "not a live market feed.")
        roles_df_trends = get_job_roles()
        demand_df = compute_skill_demand(roles_df_trends)
        trend_result = match_candidate_to_demand(skills_flat, demand_df, top_n=10)
        c1, c2 = st.columns(2)
        with c1:
            st.write("**✅ In-demand skills you already have**")
            if trend_result["has"]:
                for item in trend_result["has"]:
                    st.write(f"- {item['skill']} (needed by {item['roles_requiring']} of 10 roles)")
            else:
                st.write("None of the top in-demand skills detected yet.")
        with c2:
            st.write("**🎯 High-demand skills you're missing**")
            if trend_result["missing"]:
                for item in trend_result["missing"]:
                    st.write(f"- {item['skill']} (needed by {item['roles_requiring']} of 10 roles)")
            else:
                st.write("You cover all top in-demand skills!")


# --------------------------------------------------------------------------
# PAGE: JOB DESCRIPTION MATCH
# --------------------------------------------------------------------------

def render_jd_match():
    st.header("📝 Job Description Match")
    st.caption("Paste any custom job description to compare it against your resume — "
               "works entirely offline, no API required.")

    if not has_analysis():
        st.warning("Please analyze a resume first (Resume Analyzer tab, or Try Demo Resume).")
        return

    jd_text = st.text_area("Paste a job description here", height=220,
                            placeholder="e.g. We are looking for a Machine Learning Engineer "
                                        "with experience in Python, TensorFlow, Docker...")

    if st.button("Compare Resume to Job Description"):
        if not jd_text.strip():
            st.warning("Please paste a job description first.")
        else:
            skills_flat = st.session_state.skills_by_category.get("_all", [])
            matching_text = normalize_for_matching(st.session_state.resume_raw_text)
            result = match_against_custom_description(matching_text, skills_flat, jd_text)

            st.metric("Overall Match", f"{result['overall_match']}%")
            c1, c2 = st.columns(2)
            with c1:
                st.metric("Skill Match", f"{result['skill_match']}%")
            with c2:
                st.metric("Semantic Match", f"{result['semantic_match']}%")

            st.write("**✅ Matching skills:**", ", ".join(result["matching_skills"]) or "None detected")
            st.write("**❌ Missing skills:**", ", ".join(result["missing_skills"]) or "None — full coverage!")

            if result["missing_skills"]:
                st.subheader("Suggested focus areas")
                for skill in result["missing_skills"][:5]:
                    st.write(f"- Consider highlighting or learning **{skill}**.")


# --------------------------------------------------------------------------
# PAGE: RESUME COMPARISON
# --------------------------------------------------------------------------

def render_resume_comparison():
    st.header("🆚 Resume Comparison")
    st.caption("Upload two resumes to compare their job-role compatibility side by side. "
               "Comparison is based only on job-related information.")

    col1, col2 = st.columns(2)
    with col1:
        file_a = st.file_uploader("Resume A", type=["pdf", "docx", "txt"], key="resume_a")
    with col2:
        file_b = st.file_uploader("Resume B", type=["pdf", "docx", "txt"], key="resume_b")

    if file_a and file_b:
        if st.button("Compare Resumes"):
            try:
                skill_df = get_skill_dictionary()
                roles_df = get_job_roles()

                text_a = parse_resume(file_a.name, file_a.getvalue())
                text_b = parse_resume(file_b.name, file_b.getvalue())

                skills_a = extract_skills(clean_text(text_a), skill_df).get("_all", [])
                skills_b = extract_skills(clean_text(text_b), skill_df).get("_all", [])

                ranked_a = rank_all_roles(normalize_for_matching(text_a), skills_a, roles_df)
                ranked_b = rank_all_roles(normalize_for_matching(text_b), skills_b, roles_df)

                c1, c2 = st.columns(2)
                with c1:
                    st.subheader(f"📄 {file_a.name}")
                    st.metric("Skills Detected", len(skills_a))
                    st.metric("Top Role", f"{ranked_a[0]['job_role']} ({ranked_a[0]['overall_match']}%)")
                with c2:
                    st.subheader(f"📄 {file_b.name}")
                    st.metric("Skills Detected", len(skills_b))
                    st.metric("Top Role", f"{ranked_b[0]['job_role']} ({ranked_b[0]['overall_match']}%)")

                st.subheader("Side-by-Side Role Match")
                df = pd.DataFrame([
                    {"Job Role": r_a["job_role"],
                     f"{file_a.name} %": r_a["overall_match"],
                     f"{file_b.name} %": next(r["overall_match"] for r in ranked_b if r["job_role"] == r_a["job_role"])}
                    for r_a in ranked_a
                ])
                st.dataframe(df, use_container_width=True, hide_index=True)

                st.subheader("Skill Set Comparison")
                only_a = sorted(set(skills_a) - set(skills_b))
                only_b = sorted(set(skills_b) - set(skills_a))
                common = sorted(set(skills_a) & set(skills_b))
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.write(f"**Only in {file_a.name}**")
                    st.write(", ".join(only_a) or "None")
                with c2:
                    st.write("**Common skills**")
                    st.write(", ".join(common) or "None")
                with c3:
                    st.write(f"**Only in {file_b.name}**")
                    st.write(", ".join(only_b) or "None")

            except ResumeParsingError as e:
                st.error(f"Could not process one of the files: {e}")


# --------------------------------------------------------------------------
# PAGE: REPORTS
# --------------------------------------------------------------------------

def render_reports():
    st.header("📥 Reports")
    if not has_analysis():
        st.warning("Please analyze a resume first (Resume Analyzer tab, or Try Demo Resume).")
        return

    roles_df = get_job_roles()
    role_names = roles_df["job_role"].tolist()
    selected_role = st.selectbox("Select a target role to include in the report", role_names, key="report_role")
    role_result = next((r for r in st.session_state.ranked_roles if r["job_role"] == selected_role), None)
    roadmap = generate_roadmap(role_result["missing_skills"], selected_role) if role_result else []

    skills_flat = st.session_state.skills_by_category.get("_all", [])
    num_projects = st.session_state.resume_raw_text.lower().count("project")
    suggestions = generate_resume_suggestions(st.session_state.sections_found, len(skills_flat), num_projects, st.session_state.resume_raw_text)

    html_report = generate_html_report(
        st.session_state.resume_filename,
        st.session_state.health_score,
        st.session_state.skills_by_category,
        st.session_state.ranked_roles,
        role_result,
        roadmap,
        suggestions,
    )
    pdf_report = generate_pdf_report(
        st.session_state.resume_filename,
        st.session_state.health_score,
        st.session_state.skills_by_category,
        st.session_state.ranked_roles,
        role_result,
        roadmap,
        suggestions,
    )

    rc1, rc2 = st.columns(2)
    with rc1:
        st.download_button(
            "⬇️ Download Career Report (HTML)",
            data=html_report,
            file_name="ai_resume_analyzer_report.html",
            mime="text/html",
            use_container_width=True,
        )
    with rc2:
        st.download_button(
            "⬇️ Download Career Report (PDF)",
            data=pdf_report,
            file_name="ai_resume_analyzer_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    st.markdown("---")
    st.subheader("Export Raw Data")
    c1, c2 = st.columns(2)
    with c1:
        skills_json = json.dumps(st.session_state.skills_by_category, indent=2)
        st.download_button("⬇️ Download Skills (JSON)", data=skills_json,
                          file_name="skills.json", mime="application/json",
                          use_container_width=True)
    with c2:
        roles_df_export = pd.DataFrame([
            {"Job Role": r["job_role"], "Overall Match %": r["overall_match"],
             "Skill Match %": r["skill_match"], "Semantic Match %": r["semantic_match"]}
            for r in st.session_state.ranked_roles
        ])
        st.download_button("⬇️ Download Role Matches (CSV)",
                          data=roles_df_export.to_csv(index=False),
                          file_name="role_matches.csv", mime="text/csv",
                          use_container_width=True)

    st.markdown(f"<div class='disclaimer-box'>⚠️ {RESPONSIBLE_AI_DISCLAIMER}</div>", unsafe_allow_html=True)


# --------------------------------------------------------------------------
# PAGE: ABOUT
# --------------------------------------------------------------------------

def render_about():
    st.header("ℹ️ About AI Resume Analyzer")
    st.markdown("""
**AI Resume Analyzer** is an educational AI/ML project that analyzes a resume and
compares it against a curated set of tech job roles using explainable,
deterministic NLP techniques — no paid API required.

### Tech Stack
Python, Streamlit, Pandas, NumPy, Scikit-learn, PyPDF, python-docx, Plotly, Regex.

### How Matching Works
Overall Match = 0.5 × Skill Match (skill-dictionary overlap) +
0.5 × Semantic Match (TF-IDF cosine similarity between resume and role text).

### Responsible AI
""")
    st.markdown(f"<div class='disclaimer-box'>⚠️ {RESPONSIBLE_AI_DISCLAIMER}<br><br>{PROTECTED_ATTRIBUTES_NOTE}</div>",
                unsafe_allow_html=True)

    st.markdown("""
### Limitations
- Skill detection relies on a controlled dictionary — very niche or newly-named
  tools may not be recognized.
- Keyword absence does not prove lack of ability; always pair this tool with
  human judgment.
- This is a guidance tool, not an automated hiring/rejection system.
""")


# --------------------------------------------------------------------------
# ROUTER
# --------------------------------------------------------------------------

active_page = page

if active_page == "🏠 Home":
    render_home()
elif active_page == "📄 Resume Analyzer":
    render_resume_analyzer()
elif active_page == "🎯 Career Match":
    render_career_match()
elif active_page == "🧠 Skill Intelligence":
    render_skill_intelligence()
elif active_page == "📊 Analytics":
    render_analytics()
elif active_page == "🗺️ Learning Roadmap":
    render_learning_roadmap()
elif active_page == "📝 Job Description Match":
    render_jd_match()
elif active_page == "🆚 Resume Comparison":
    render_resume_comparison()
elif active_page == "📥 Reports":
    render_reports()
elif active_page == "ℹ️ About":
    render_about()
