#!/usr/bin/env python3
"""Generate an ATS-optimized one-page ML Engineer CV as PDF."""

from datetime import datetime

from fpdf import FPDF
import os
import tomllib

CAREER_TOML = os.path.join(os.path.dirname(__file__), "..", "content", "career.toml")
PROJECTS_TOML = os.path.join(os.path.dirname(__file__), "..", "content", "projects.toml")


def load_career():
    """Read the shared career content (also used by scripts/sync_content.py)."""
    with open(CAREER_TOML, "rb") as f:
        return tomllib.load(f).get("entry", [])


def load_projects():
    """Read the shared project content (also used by scripts/sync_content.py)."""
    with open(PROJECTS_TOML, "rb") as f:
        return tomllib.load(f).get("project", [])

OUTPUT = os.path.join(os.path.dirname(__file__), "..", "docs", "Rui_Pinto_ML_Engineer_CV.pdf")


class CV(FPDF):
    def __init__(self):
        super().__init__("P", "mm", "A4")
        # Pin metadata so regeneration is byte-identical (CI diff check).
        self.set_creation_date(datetime(2026, 1, 1, 0, 0, 0))
        self.set_auto_page_break(auto=True, margin=10)
        self.add_page()
        self.l_margin = 15
        self.r_margin = 15
        self.page_w = 210 - self.l_margin - self.r_margin
        self.set_margins(self.l_margin, 10, self.r_margin)

    def section_title(self, title):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(33, 33, 33)
        self.cell(self.page_w, 6, title.upper(), new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(33, 33, 33)
        self.line(self.l_margin, self.get_y(), 210 - self.r_margin, self.get_y())
        self.ln(2)

    def bullet(self, text, indent=3):
        self.set_x(self.l_margin + indent)
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(60, 60, 60)
        bw = self.page_w - indent
        self.cell(3.5, 4.2, "-")
        self.multi_cell(bw - 3.5, 4.2, text)

    def body_text(self, text, bold=False, size=9):
        style = "B" if bold else ""
        self.set_font("Helvetica", style, size)
        self.set_text_color(60, 60, 60)
        self.multi_cell(self.page_w, 4.2, text)


cv = CV()

# -- HEADER --
cv.set_font("Helvetica", "B", 20)
cv.set_text_color(18, 18, 18)
cv.cell(cv.page_w, 8, "RUI PINTO", new_x="LMARGIN", new_y="NEXT")

cv.set_font("Helvetica", "", 10)
cv.set_text_color(80, 80, 80)
cv.cell(cv.page_w, 5.5, "Data Scientist & Machine Learning Engineer", new_x="LMARGIN", new_y="NEXT")

cv.set_font("Helvetica", "", 8)
cv.set_text_color(110, 110, 110)
cv.cell(cv.page_w, 5, "Lisbon, Portugal", new_x="LMARGIN", new_y="NEXT")

cv.ln(2)

cv.set_font("Helvetica", "", 7.5)
cv.set_text_color(50, 110, 200)
cv.cell(46, 5, "ruifspinto@gmail.com", link="mailto:ruifspinto@gmail.com")
cv.set_text_color(150, 150, 150)
cv.cell(6, 5, "|")
cv.set_text_color(50, 110, 200)
cv.cell(38, 5, "github.com/RuiFSP", link="https://github.com/RuiFSP")
cv.set_text_color(150, 150, 150)
cv.cell(6, 5, "|")
cv.set_text_color(50, 110, 200)
cv.cell(50, 5, "linkedin.com/in/ruifspinto", link="https://linkedin.com/in/ruifspinto")
cv.set_text_color(150, 150, 150)
cv.cell(6, 5, "|")
cv.set_text_color(50, 110, 200)
cv.cell(cv.page_w - 146, 5, "ruifsp.github.io/RuiFSP", link="https://ruifsp.github.io/RuiFSP", new_x="LMARGIN", new_y="NEXT")
cv.set_text_color(60, 60, 60)

cv.ln(2.5)

# -- PROFESSIONAL SUMMARY --
cv.section_title("Professional Summary")
cv.body_text(
    "Machine Learning Engineer delivering production ML systems across retail, finance, "
    "public sector, and automotive. End-to-end expertise from data pipelines and forecasting "
    "models to LLM/RAG applications and MLOps deployment on AWS, GCP, and Azure. MBA and "
    "Lean Six Sigma Black Belt - translating technical execution into business outcomes."
)

cv.ln(2)

# -- CORE COMPETENCIES --
cv.section_title("Core Competencies")

competencies = [
    # TFT: listed as an acronym here (fully named in the Tech Consultant
    # bullet below). It is a forecasting architecture, not an LLM — listing
    # it under LLMs & AI read wrong to any ML reviewer.
    "ML Engineering: Python, SQL, scikit-learn, XGBoost, TensorFlow, PyTorch, TFT, FastAPI, Streamlit",
    "MLOps & Pipelines: MLflow, Prefect, Dagster, Docker, Terraform, GitHub Actions, Kedro",
    "Cloud & Data: AWS SageMaker, GCP (BigQuery, Spanner, ADK, Cloud Run), Azure Databricks",
    "LLMs & AI: RAG pipelines, Google ADK, LangChain, NER, MCP",
]
for comp in competencies:
    cv.set_font("Helvetica", "", 8.5)
    cv.set_text_color(60, 60, 60)
    cv.cell(3.5, 4.5, "-")
    cv.cell(cv.page_w - 3.5, 4.5, comp, new_x="LMARGIN", new_y="NEXT")

cv.ln(1.5)

# -- EXPERIENCE --
# Rendered from content/career.toml (shared with the site's Career section).
# Spacing rules below are uniform: heading -> 1mm, role title -> 1mm,
# end of entry -> 1.5mm. The previous hand-tuned per-section values varied
# by +/-0.5mm; net height change is about -0.5mm (verified: still 1 page).
career = load_career()
cv.section_title("Experience")

cv_entries = [e for e in career if e.get("cv")]
for i, entry in enumerate(cv_entries):
    if i > 0:
        cv.ln(1.5)
    cv.set_font("Helvetica", "B", 9)
    cv.set_text_color(33, 33, 33)
    cv.cell(cv.page_w, 4.5, entry["cv_heading"], new_x="LMARGIN", new_y="NEXT")
    cv.ln(1)
    if entry.get("cv_text"):
        cv.set_font("Helvetica", "", 8)
        cv.set_text_color(100, 100, 100)
        cv.multi_cell(cv.page_w, 4.2, entry["cv_text"])
    else:
        for j, role in enumerate(entry.get("roles", [])):
            if j > 0:
                cv.ln(1)
            cv.set_font("Helvetica", "I", 8)
            cv.set_text_color(100, 100, 100)
            cv.cell(cv.page_w, 4.5,
                    f'{role["title"]}  |  {role["dates"]}',
                    new_x="LMARGIN", new_y="NEXT")
            cv.ln(1)
            for b in role.get("bullets", []):
                cv.bullet(b)

cv.ln(2.5)

# -- FEATURED PROJECTS --
# Rendered from content/projects.toml (cv = true entries) — URLs and project
# selection can no longer drift from the README/site.
cv.section_title("Featured Projects")

cv_projects = [p for p in load_projects() if p.get("cv")]
if not cv_projects:
    raise SystemExit("error: no projects with cv = true in content/projects.toml")
for p in cv_projects:
    url = p.get("url") or f"https://github.com/RuiFSP/{p['name']}"
    cv.set_font("Helvetica", "B", 8.5)
    cv.set_text_color(33, 33, 33)
    cv.cell(cv.page_w, 4.2, p["cv_title"], new_x="LMARGIN", new_y="NEXT")
    cv.set_font("Helvetica", "I", 7.5)
    cv.set_text_color(100, 100, 100)
    cv.cell(cv.page_w, 4.0, p["cv_stack"], link=url, new_x="LMARGIN", new_y="NEXT")

cv.ln(1)

# -- EDUCATION --
cv.section_title("Education")

edu = [
    ("Data Science & AI Bootcamp", "Le Wagon, 2023"),
    ("Full Stack Developer Bootcamp", "Code for All_, 2022"),
    ("Lean Six Sigma Black Belt", "ASQ, 2014"),
    ("MBA, Business Administration", "ISEG, 2013"),
    ("MSc, Mechanical Engineering", "Instituto Superior Tecnico (IST), 2007"),
]
for title, detail in edu:
    cv.set_font("Helvetica", "B", 8.5)
    cv.set_text_color(33, 33, 33)
    cv.cell(3.5, 4.5, "-")
    cv.cell(62, 4.5, title)
    cv.set_font("Helvetica", "", 8)
    cv.set_text_color(100, 100, 100)
    cv.cell(cv.page_w - 65.5, 4.5, detail, new_x="LMARGIN", new_y="NEXT")

cv.ln(1.5)
cv.set_draw_color(180, 180, 180)
cv.line(cv.l_margin, cv.get_y(), 210 - cv.r_margin, cv.get_y())
cv.ln(2.5)
cv.set_font("Helvetica", "", 7.5)
cv.set_text_color(120, 120, 120)
cv.cell(cv.page_w, 4, "Languages: Portuguese (native)  |  English (full professional)", new_x="LMARGIN", new_y="NEXT")

cv.output(OUTPUT)
print(f"PDF generated: {OUTPUT}")
