# AI Resume Analyzer — Viva Preparation Guide

## Architecture (say this out loud during viva)

```
Resume → Text Extraction (PyPDF/python-docx) → Cleaning (regex, preserve tokens like C++)
→ Skill Extraction (controlled dictionary, ~100 skills) → TF-IDF Vectorization
→ Cosine Similarity + Skill Overlap → Skill Gap Analysis → Role Recommendation (ranked)
→ Learning Roadmap (rule-based) → Streamlit Dashboard
```

## 20+ Viva Questions & Answers

**1. How do you extract text from a resume?**
For PDFs I use `pypdf`'s `PdfReader`, reading `page.extract_text()` for every page. For DOCX I use `python-docx`, reading every paragraph and table cell. Both run entirely in memory — no file is saved to disk.

**2. What is TF-IDF?**
Term Frequency–Inverse Document Frequency. It scores how important a word is to a document relative to a collection of documents — common words across everything get a low weight, distinctive words get a high weight.

**3. What does cosine similarity measure?**
The cosine of the angle between two vectors. For text, it measures how similar the *direction* of two TF-IDF vectors is, regardless of document length — 1 means identical direction, 0 means no overlap.

**4. Why can keyword matching miss relevant skills?**
Because it only catches exact terms. Someone could write "sklearn" instead of "scikit-learn," or describe a skill in a full sentence without naming it directly. That's why I built an alias system and combine it with TF-IDF semantic matching.

**5. When should you use Sentence Transformers?**
When you need true semantic understanding — e.g. matching "built predictive models" to "machine learning" even with zero shared words. TF-IDF can't do that because it only looks at word overlap, not meaning.

**6. Why should protected attributes be excluded?**
To keep the tool fair and legally sound. Using gender, age, religion, etc. in a scoring system risks discriminatory outcomes and violates responsible-AI and equal-opportunity principles. My skill dictionary and matcher only ever look at job-related content.

**7. How is the match score calculated?**
`Overall Match = 0.5 × Skill Match + 0.5 × Semantic Match`. Skill Match is the percentage of a role's required+preferred skills found in the resume. Semantic Match is TF-IDF cosine similarity between resume text and role text, scaled to 0-100.

**8. What are the limitations of this project?**
It's dictionary-based, so unlisted niche tools won't be detected; TF-IDF captures word overlap, not deep understanding; and a well-written resume with unconventional formatting might score lower on "completeness" than it deserves.

**9. What is cosine similarity's range and why not just use Euclidean distance?**
Range is 0 to 1 for non-negative vectors like TF-IDF. Cosine similarity ignores magnitude/length differences (a long resume vs a short JD), which Euclidean distance would penalize unfairly.

**10. Why did you combine skill overlap AND TF-IDF instead of just one?**
Skill overlap is precise but rigid — it only catches exact dictionary terms. TF-IDF is more flexible and captures broader text similarity but can be noisy. Combining both balances precision and recall.

**11. How does your app handle a corrupted or scanned PDF?**
`extract_text_from_pdf` catches exceptions per-page and continues; if no text is extracted overall, it raises a friendly `ResumeParsingError` telling the user the PDF may be a scanned image without a text layer.

**12. Why use Pandas here?**
To load and manipulate the job roles and skill dictionary CSVs, and to build clean tables (DataFrames) for the ranked-role and skill-gap displays in Streamlit.

**13. What role does Scikit-learn play?**
It provides `TfidfVectorizer` to convert resume/role text into TF-IDF vectors and `cosine_similarity` to compare them.

**14. How is the Resume Health Score computed?**
Four equally-weighted components (25 points each): Skills Coverage (scaled up to 20 detected skills), Completeness (sections detected out of 8), Job Relevance (best role match score), and Content Depth (word count, capped at 400 words).

**15. Why is the Health Score capped/scaled rather than open-ended?**
To keep it interpretable and bounded 0-100, and to prevent one factor (e.g. an extremely long resume) from dominating the score.

**16. How do you prevent false-positive skill matches (e.g. matching "R" inside "your")?**
I use regex word-boundary patterns, with an even stricter boundary (including hyphens) for single-letter skills like "R" or "C" to avoid matching inside words like "R-squared."

**17. How does the Learning Roadmap get generated?**
It's rule-based, not random: missing skills for the selected role are grouped into weekly chunks of two, in the order they appear in the role's skill list, ending with a portfolio-project week.

**18. What is @st.cache_data used for?**
To cache the loading of the skill dictionary and job roles CSVs so they aren't re-read from disk on every Streamlit rerun, improving performance.

**19. How would you extend this project with an LLM?**
I'd add an optional, clearly-labeled module using a `.env`-stored API key (Gemini/Groq) purely for generating natural-language feedback text — the core scoring logic would remain deterministic and would still work without any key.

**20. Why Streamlit instead of Flask/Django for the UI?**
Streamlit lets you build an interactive, chart-rich dashboard with pure Python — no separate HTML/CSS/JS frontend needed — which is ideal for a fast, demo-ready data/ML project.

**21. How do you ensure the score changes logically, not randomly?**
There is no random number generation anywhere in the scoring pipeline. Every score is a deterministic function of the extracted skills and text — the same resume input always produces the same output.

**22. What is the ATS Compatibility Check and why did you add it?**
It's a heuristic check for common Applicant Tracking System parsing pitfalls — missing email/phone, missing standard section headers like Skills/Experience, too few detectable skills, or unusually short/long content. Many real resumes get filtered out by ATS software before a human ever sees them, so this gives students a practical, well-known industry concept to reason about.

**23. How is the Skill Trend Insight computed — is it live data?**
No — it's fully static and transparent. I count how many of the 10 roles in `job_roles.csv` require each skill, rank them by that count, and show which top in-demand skills the candidate already has vs. is missing. It's a manually curated dataset, not a live market feed, which keeps it explainable and reproducible.

**24. How does Version Comparison work across two uploads?**
The app keeps the previous analysis in Streamlit's session state. When a new resume is analyzed in the same session, it snapshots the old Health Score and skill count before overwriting them, then displays the delta (e.g. "+8.3 vs previous") using `st.metric`'s built-in delta indicator.

## Demo Presentation Scripts

### 30-second explanation
"AI Resume Analyzer is a resume analyzer I built in Streamlit. You upload a resume, it extracts your skills using a controlled dictionary, then scores you against 10 real job roles using TF-IDF and skill overlap — no paid API needed. It gives you a health score, your top 3 career matches, missing skills, and a personalized learning roadmap."

### 1-minute explanation
"AI Resume Analyzer takes a PDF or DOCX resume, extracts the text with PyPDF or python-docx, and cleans it while preserving technical terms like C++ or .NET. It then matches detected skills against a dictionary of about 100 technical skills across categories like Programming, ML, and Cloud. For scoring, I combine two things: exact skill overlap with a role's required skills, and TF-IDF cosine similarity between the resume and the role description — averaged into one Overall Match score. The dashboard shows a Resume Health Score, a career-match radar chart, a skill-gap heatmap for any target role, and a dynamic learning roadmap built from your missing skills. Everything is explainable — no black-box scoring — and it deliberately excludes any protected personal attributes."

### 3-minute explanation
"AI Resume Analyzer solves a real problem: students and job-seekers often don't know how well their resume actually matches a role they're targeting. My pipeline starts with resume upload — PDF, DOCX, or TXT — parsed entirely in memory, nothing is stored permanently. I extract text, clean it with regex while protecting technical tokens like C++ and scikit-learn from being mangled, then run it through a skill extractor that checks against a controlled dictionary of around 100 skills across nine categories, using word-boundary regex matching and alias handling — so 'sklearn' correctly maps to 'scikit-learn' — while avoiding false positives on things like single letters.

For matching, I load a dataset of 10 job roles, each with required and preferred skills. Each role gets an Overall Match score that's half skill-overlap percentage and half TF-IDF cosine similarity between the resume text and the role's description — both are transparent, non-random, and shown to the user with a full breakdown.

Beyond the minimum requirements, I added a Resume Health Score with a gauge chart, a career-match radar, a skill-gap heatmap that marks each skill Strong/Partial/Missing, a Job Description Analyzer so users can paste any custom JD, a resume-comparison mode for two resumes side by side, and a downloadable HTML report. I also built in Responsible AI throughout — the system never uses protected attributes, and every score comes with a disclaimer that it's guidance, not a hiring decision. The whole thing runs locally with `streamlit run app.py` and needs no paid API key."
