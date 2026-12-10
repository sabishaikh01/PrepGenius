"""Local, evidence-based editing prompts for English-language resumes."""
import re


SECTION_NAMES = {
    "Education": ("education", "academic background", "academic qualifications", "academic details", "qualifications"),
    "Skills": ("skills", "technical skills", "key skills", "core competencies", "skills and tools", "technologies"),
    "Experience": ("experience", "professional experience", "work experience", "employment history", "internships", "internship experience", "work history"),
    "Projects": ("projects", "academic projects", "personal projects", "selected projects", "relevant projects"),
    "Certifications": ("certifications", "certificates", "certifications and training", "training and certifications", "courses and certifications"),
    "Achievements": ("achievements", "awards", "honors and awards", "extracurricular activities"),
}
HEADINGS = {alias: section for section, aliases in SECTION_NAMES.items() for alias in aliases}
WEAK_START = re.compile(r"^(?:i\s+)?(?:responsible for|helped with|worked on|assisted with|participated in|involved in)\b", re.I)
ACTION_START = re.compile(r"^(?:i\s+)?(?:built|created|developed|designed|analy[sz]ed|implemented|organized|led|managed|automated|tested|coordinated|researched|delivered)\b", re.I)
EVIDENCE = re.compile(r"\b(?:reduced|increased|saved|enabled|resulting|improved|adopted|launched)\b|\d\s*%|\b\d+\s+(?:users|hours|records|students|teams|reports|customers|tests|members)\b", re.I)
EXTRA_SKILLS = ("communication", "project management", "power bi", "tableau", "typescript", "c#", "aws", "docker", "kubernetes", "swift", "kotlin", "figma", "autocad", "patient care", "teaching", "lesson planning")


def has_term(text, term):
    pattern = re.escape(term).replace(r"\ ", r"[\s-]+")
    return re.search(r"(?<!\w)" + pattern + r"(?!\w)", text, re.I) is not None


def review_resume(text, role, missing, job_text, role_keywords):
    sections = set()
    examples = {}
    for raw in text.splitlines():
        line = raw.strip().lstrip("•●▪*-– ").strip()
        label = line[:100].partition(":")[0].casefold().strip().replace(" & ", " and ")
        section = HEADINGS.get(label)
        if section:
            sections.add(section)
        elif 4 <= len(line.split(None, 4)) and len(line) <= 400:
            if WEAK_START.match(line):
                examples.setdefault("ownership", line)
            elif ACTION_START.match(line) and not EVIDENCE.search(line):
                examples.setdefault("outcome", line)

    edits = []
    if "Projects" not in sections and "Experience" not in sections:
        edits.append(("Show evidence of your work", f"Add a Projects or Experience heading. Choose one assignment, internship, or volunteer project relevant to {role}. Describe what you did, how you did it, and who used the result."))
    if "Certifications" in sections and "Projects" not in sections:
        edits.append(("Connect a course to a project", "Choose one certification and describe something you actually made or practiced during it. For an app-development course, name the feature you implemented and how you tested it."))
    if "Education" not in sections:
        edits.append(("Make your education easy to find", "Use an Education heading for your degree, institution, and graduation date (or expected date)."))
    if "Skills" not in sections:
        edits.append(("Group your relevant skills", "Add a Skills heading. List tools or methods you can demonstrate, and use one of them in a project or experience bullet."))
    if missing:
        edits.append(("Support a role keyword with an example", f"Review these terms for {role}: {', '.join(missing[:3])}. If one reflects your experience, describe where you applied it and what you produced."))
    if not edits:
        edits.append(("Lead with your strongest evidence", f"Move the project or experience that best demonstrates your fit for {role} to the top of its section. Lead with your contribution and its outcome."))

    rewrites = []
    if "ownership" in examples:
        rewrites.append((examples["ownership"], "What did you personally contribute?", "[Action you took] [specific task] using [tool or method], helping [person or team] achieve [observable result]."))
    if "outcome" in examples:
        rewrites.append((examples["outcome"], "What changed because of this work?", "[What you built or delivered] for [audience]. It helped them [specific outcome you can explain]."))

    job_match = None
    if job_text.strip():
        terms = sorted({term for group in role_keywords.values() for term in group}.union(EXTRA_SKILLS))
        requested = [term for term in terms if has_term(job_text, term)]
        present = [term for term in requested if has_term(text, term)]
        job_match = {"found": present, "missing": [term for term in requested if term not in present]}
    return {"edits": edits, "rewrites": rewrites, "job_match": job_match}

