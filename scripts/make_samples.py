"""Creates the fictional resumes in `samples/`: `uv run python scripts/make_samples.py`.

Every person, company and contact detail is invented. `labels.csv` holds the relevance grade
each resume was written to match for the sample job description: 3 strong, 2 partial, 1 weak, 0 none.
"""

import csv
from io import BytesIO
from pathlib import Path

from docx import Document
from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).parent.parent / "samples"

JOB_DESCRIPTION = """Backend Developer (Python)

We are looking for a backend developer to build and maintain the services behind our logistics platform. You will
design REST APIs in Python, work with a relational database and help keep our services reliable in production.

Required skills
- Strong Python programming and experience with FastAPI, Django or Flask
- Designing and documenting REST APIs
- SQL and relational databases such as PostgreSQL or MySQL
- Writing automated tests
- Git and code review

Preferred skills
- Docker and deployment on AWS or another cloud platform
- Caching or message queues such as Redis or RabbitMQ
- Continuous integration pipelines

The role suits someone with one to three years of experience, or a graduate with solid project work.
"""

# file name: (grade, name, summary, experience and projects, skills, education)
RESUMES = {
    "aarav_mehta.pdf": (3, "Aarav Mehta", "Backend developer with two years of experience building web services.", [
        "Built and documented 25 REST endpoints in FastAPI for an order tracking product used by 40 retailers.",
        "Designed the PostgreSQL schema and reduced the slowest report query from 9 seconds to under 1 second.",
        "Wrote pytest suites that run in GitHub Actions on every pull request.",
        "Packaged services with Docker and deployed them on AWS ECS.",
    ], "Python, FastAPI, PostgreSQL, Redis, Docker, AWS, pytest, Git", "B.Tech Computer Science, 2024"),
    "diya_nair.docx": (3, "Diya Nair", "Software engineer working on server-side applications.", [
        "Develops the billing module of a subscription product in Django, including its public web API.",
        "Moved scheduled jobs to a RabbitMQ worker so that customer pages no longer wait for invoices.",
        "Maintains MySQL tables with 12 million rows and writes the migration scripts.",
        "Reviews code for a team of four and raised unit test coverage from 40 to 78 percent.",
    ], "Python, Django, MySQL, RabbitMQ, Linux, Git, Jenkins", "B.E. Information Technology, 2023"),
    "kabir_sethi.pdf": (3, "Kabir Sethi", "Recent graduate with strong server-side project work.", [
        "Created a hostel booking service with Flask and SQLAlchemy, with token login and rate limits.",
        "Published an OpenAPI description so a friend's mobile app could use the same service.",
        "Hosted the service on an EC2 machine behind Nginx, with a pipeline that tests and releases each change.",
        "Interned for three months, fixing defects in an inventory system that stores data in Postgres.",
    ], "Python, Flask, SQLAlchemy, SQL, Nginx, EC2, GitHub Actions", "B.Tech Information Technology, 2026"),
    "meera_iyer.docx": (2, "Meera Iyer", "Java developer who builds enterprise services.", [
        "Develops Spring Boot microservices that expose JSON over HTTP to a banking portal.",
        "Writes stored procedures and tunes indexes in Oracle Database.",
        "Runs JUnit tests in a Jenkins pipeline and ships containers to Kubernetes.",
    ], "Java, Spring Boot, Oracle, Kubernetes, Docker, JUnit, Git", "B.Tech Computer Science, 2023"),
    "rohan_das.pdf": (2, "Rohan Das", "Data engineer focused on reliable pipelines.", [
        "Writes Python jobs that load sales data from vendor files into a Redshift warehouse.",
        "Schedules and monitors 30 Airflow workflows and answers failures on a rota.",
        "Models tables in SQL for the reporting team and checks data quality with automated tests.",
    ], "Python, SQL, Airflow, AWS Redshift, Spark, Git", "B.Sc Statistics, 2022"),
    "sana_qureshi.docx": (2, "Sana Qureshi", "Full stack developer with a JavaScript background.", [
        "Built an events website with a Node.js and Express server and a React interface.",
        "Stored bookings in MongoDB and added a login with JSON web tokens.",
        "Learning Python through a small Flask project that shortens links.",
    ], "JavaScript, Node.js, Express, React, MongoDB, basic Python, Git", "BCA, 2025"),
    "tanvi_joshi.pdf": (1, "Tanvi Joshi", "Machine learning student interested in computer vision.", [
        "Trained an image classifier for leaf diseases in PyTorch and reached 91 percent test accuracy.",
        "Cleaned and labelled 8,000 photographs with two classmates.",
        "Presented the work at a college technical event.",
    ], "Python, PyTorch, OpenCV, NumPy, Jupyter", "B.Tech Artificial Intelligence, 2027"),
    "vikram_rao.docx": (1, "Vikram Rao", "Quality analyst for web products.", [
        "Writes Selenium test scripts in Java for a travel website.",
        "Checks API responses in Postman and reports defects in Jira.",
        "Prepares the release checklist and signs off each version.",
    ], "Selenium, Java, Postman, Jira, manual testing", "B.Sc Computer Science, 2022"),
    "ishita_bose.pdf": (0, "Ishita Bose", "Graphic designer for print and social media.", [
        "Designs brand identities, brochures and packaging for local businesses.",
        "Produces weekly social media artwork and short motion graphics.",
        "Manages print vendors and colour proofs.",
    ], "Photoshop, Illustrator, InDesign, After Effects, typography", "Bachelor of Design, 2021"),
    "nikhil_verma.docx": (0, "Nikhil Verma", "Accounts executive with experience in taxation.", [
        "Prepares monthly GST returns and reconciles vendor ledgers.",
        "Maintains books in Tally and supports the annual audit.",
        "Trains two junior staff members on invoice entry.",
    ], "Tally, GST, Excel, bookkeeping, auditing", "B.Com, 2020"),
}


def contact_line(name: str) -> str:
    first, last = name.lower().split()
    return f"{first}.{last}@example.com | +91 98765 43210 | linkedin.com/in/{first}-{last}-sample"


def write_pdf(path: Path, name: str, parts: tuple) -> None:
    summary, work, skills, education = parts
    styles = getSampleStyleSheet()
    story = [Paragraph(name, styles["Title"]), Paragraph(contact_line(name), styles["Normal"])]
    sections = [("Summary", [summary]), ("Experience and Projects", [f"• {w}" for w in work])]
    sections += [("Skills", [skills]), ("Education", [education])]
    for heading, lines in sections:
        story += [Spacer(1, 10), Paragraph(heading, styles["Heading2"])]
        story += [Paragraph(line, styles["Normal"]) for line in lines]
    SimpleDocTemplate(str(path), pagesize=A4, title="Sample resume", invariant=1).build(story)


def write_docx(path: Path, name: str, parts: tuple) -> None:
    summary, work, skills, education = parts
    document = Document()
    document.add_heading(name, 0)
    document.add_paragraph(contact_line(name))
    document.add_heading("Summary", 1)
    document.add_paragraph(summary)
    document.add_heading("Experience and Projects", 1)
    for line in work:
        document.add_paragraph(line, style="List Bullet")
    document.add_heading("Skills", 1)
    document.add_paragraph(skills)
    document.add_heading("Education", 1)
    document.add_paragraph(education)
    document.save(path)


def write_scanned_pdf(path: Path) -> None:
    """A page that is only a picture, so it has no text layer."""
    page = Image.new("RGB", (1240, 1754), "white")
    ImageDraw.Draw(page).text((120, 120), "Scanned resume (picture only)", fill="black", font_size=48)
    buffer = BytesIO()
    page.save(buffer, "PNG")
    canvas = Canvas(str(path), pagesize=A4, invariant=1)
    canvas.drawImage(ImageReader(buffer), 0, 0, *A4)
    canvas.save()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "job_description.txt").write_text(JOB_DESCRIPTION, encoding="utf-8")
    for file_name, (_, name, *parts) in RESUMES.items():
        writer = write_pdf if file_name.endswith(".pdf") else write_docx
        writer(OUT / file_name, name, parts)
    (OUT / "aarav_mehta_copy.pdf").write_bytes((OUT / "aarav_mehta.pdf").read_bytes())
    write_scanned_pdf(OUT / "scanned_resume.pdf")
    with (OUT / "labels.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file", "grade"])
        writer.writerows((file_name, values[0]) for file_name, values in RESUMES.items())


if __name__ == "__main__":
    main()
