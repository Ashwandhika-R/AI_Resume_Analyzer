# AI Resume Analyzer — Intelligent Resume & Career Intelligence Platform

> "Understand your resume. Discover your best-fit career path."

An AI/ML-based Streamlit application that analyzes a resume (PDF/DOCX/TXT), extracts skills, scores it against real job roles using TF-IDF + skill-overlap matching, and generates a personalized learning roadmap — all **without requiring any paid API**.

## Features

- PDF / DOCX / TXT resume upload with in-memory processing (nothing stored permanently)
- Skill extraction from a controlled dictionary of ~100 skills across 9 categories
- Resume Health Score (0–100) with gauge visualization
- Career Match Radar and Top 3 Career Matches (🥇🥈🥉) across 10 job roles
- Skill Gap Heatmap (🟢 Strong / 🟡 Partial / 🔴 Missing) for any target role
- Personalized, dynamic week-by-week Learning Roadmap
- Resume Section Analyzer (Contact, Summary, Education, Skills, Projects, Experience, Certifications, Achievements)
- Job Description Analyzer — paste any JD and compare it against your resume
- Resume Comparison Mode — compare two resumes side by side
- Downloadable HTML career report + JSON/CSV export
- Demo Mode — try the app instantly with a fictional sample resume
- **Version Comparison** — re-analyze an updated resume in the same session and see your Health Score / skill-count delta
- **Skill Trend Insight** — see the most cross-role in-demand skills across the dataset and how you match up
- **ATS Compatibility Check** — flags common Applicant Tracking System parsing pitfalls (missing headers, no email/phone, etc.)
- Fully Responsible-AI compliant (see below)

## Tech Stack

Python · Streamlit · Pandas · NumPy · Scikit-learn (TF-IDF + cosine similarity) · PyPDF · python-docx · Plotly · Regex

## Architecture

```
Resume → Text Extraction → Cleaning → Skill Extraction → TF-IDF Vectorization
→ Cosine Similarity + Skill Overlap → Skill Gap Analysis → Role Recommendation
→ Learning Roadmap → Streamlit Dashboard
```

![Architecture Diagram](architecture_diagram.png)

**Overall Match Score formula:**
`Overall Match = 0.5 × Skill Match + 0.5 × Semantic Match`
- *Skill Match* = (required + preferred role skills found in resume) / (total role skills) × 100
- *Semantic Match* = TF-IDF cosine similarity(resume text, role text) × 100

This is deterministic — the same resume always produces the same score, and scores change logically as skills/content change (no randomness).

## Folder Structure

```
ai_resume_analyzer/
├── app.py                    # Main Streamlit app (all pages/navigation)
├── resume_parser.py          # PDF/DOCX/TXT text extraction
├── text_cleaner.py           # Cleaning + section detection
├── skill_extractor.py        # Skill dictionary matching
├── job_matcher.py            # TF-IDF + skill overlap scoring
├── roadmap_generator.py      # Learning roadmap + resume suggestions + ATS check
├── skill_trends.py            # Skill Trend Insight (cross-role demand analysis)
├── report_generator.py       # Downloadable HTML report
├── demo_data.py               # Fictional demo resume
├── utils.py                   # Shared constants/helpers
├── requirements.txt
├── .gitignore
├── .env.example                # Placeholder for optional future LLM key (not required to run)
├── README.md
├── VIVA_GUIDE.md              # Viva Q&A + demo presentation scripts
├── architecture_diagram.png    # Visual workflow diagram
├── data/
│   ├── job_roles.csv          # 10 job roles with required/preferred skills
│   └── skill_dictionary.csv   # ~100 skills across 9 categories
├── sample_resumes/            # 3 fictional test resumes (Data Analyst / ML Engineer / NLP Engineer)
├── reports/                    # (generated reports are downloaded, not auto-saved here)
└── tests/
    ├── test_cases.csv          # 10 documented test cases
    └── resume_ABC_results.csv  # Real pipeline results for the 3 sample resumes
```

## Installation (Windows + VS Code, from zero)

### Step 1 — Install Python
Download Python 3.10+ from python.org and install it. During install, **check "Add Python to PATH"**.

### Step 2 — Create the project folder
Create a folder named `ai_resume_analyzer` anywhere (e.g. Desktop) and place all these files inside it exactly as shown in the folder structure above.

### Step 3 — Open in VS Code
Open VS Code → File → Open Folder → select `ai_resume_analyzer`.

### Step 4 — Create a virtual environment
Open VS Code's terminal (`` Ctrl+` ``) and run:
```bash
python -m venv venv
```

**Activate it:**
- PowerShell: `venv\Scripts\Activate.ps1`
- Command Prompt: `venv\Scripts\activate.bat`

If PowerShell blocks the script, run once as admin:
`Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

### Step 5 — Install requirements
```bash
pip install -r requirements.txt
```

### Step 6 — Run the app
```bash
streamlit run app.py
```

### Step 7 — What you should see
A browser tab opens automatically at `http://localhost:8501` showing the AI Resume Analyzer dark-themed dashboard with a sidebar navigation.

### Step 8 — Test with Demo Mode
Click **"Try Demo Resume"** on the Home page or Resume Analyzer page — no upload needed.

### Step 9 — Test with a PDF
Go to Resume Analyzer → Upload Resume → choose any text-based PDF resume.

### Step 10 — Test with a DOCX
Same tab, choose a `.docx` resume file instead.

## Common Errors & Fixes

| Error | Fix |
|---|---|
| `'streamlit' is not recognized` | Activate your venv first, or run `python -m streamlit run app.py` |
| `'python' is not recognized` | Reinstall Python and check "Add to PATH", then restart the terminal |
| `'pip' is not recognized` | Run `python -m pip install -r requirements.txt` instead |
| `ModuleNotFoundError: No module named 'X'` | Run `pip install X` (make sure venv is activated) |
| PDF extraction error / "no extractable text" | The PDF is likely a scanned image with no text layer — export/save it as a text-based PDF |
| DOCX extraction error | Ensure the file is a real `.docx` (not a renamed `.doc`) |
| Plotly chart not rendering | Run `pip install --upgrade plotly` |
| Permission errors creating venv | Run VS Code terminal as Administrator, or choose a folder outside OneDrive/Program Files |
| `venv` activation fails in PowerShell | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once |
| "Port 8501 already in use" | Run `streamlit run app.py --server.port 8502` |
| `pip install` fails / times out | Check your internet connection, or run `pip install -r requirements.txt --timeout 100` |

## Testing

See `tests/test_cases.csv` for 10 documented test cases covering PDF/DOCX upload, empty/invalid files, role-specific resumes, missing-skill resumes, custom job descriptions, and demo mode.

`tests/resume_ABC_results.csv` contains real results from running the 3 fictional sample resumes in `sample_resumes/` (Data Analyst / ML Engineer / NLP Engineer profiles) through the actual matching pipeline, including an honest note on one near-tie result (Data Analyst vs Business Intelligence Analyst) caused by the two roles sharing very similar required skills in the dataset.

## Responsible AI

> AI Resume Analyzer provides analytical guidance based on job-related resume information. Match scores are estimates and should not be used as automatic hiring or rejection decisions.

- Never uses gender, age, religion, nationality, photographs, marital status, disability, or other protected characteristics for scoring.
- Only evaluates job-related content: skills, projects, education, experience.
- Missing keywords do not necessarily mean missing ability — this is explicitly stated throughout the app.
- Uploaded resumes are processed in memory for the session only; nothing is written to permanent storage.

## Limitations

- Skill detection is dictionary-based; very new or niche tool names may not be recognized.
- TF-IDF captures lexical/semantic overlap, not true understanding of resume content.
- A resume with strong content but unconventional formatting may score lower on "completeness."
- This tool supports career guidance decisions — it does not replace human judgment or a career counselor.

## Future Enhancements

- Optional Sentence-Transformers-based semantic matching for deeper similarity scoring
- Optional LLM-powered resume feedback (Gemini/Groq/OpenAI) behind a `.env` key, fully optional
- FastAPI backend + Docker deployment for production use
- User accounts to save report history

## Author

*(add your name, college, and course details here)*

## License

This project is provided for educational purposes as part of an academic minor/major project submission.
