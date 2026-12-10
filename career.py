import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STREAMS = json.loads((ROOT / "career_catalog.json").read_text(encoding="utf-8"))
COURSES = json.loads((ROOT / "course_catalog.json").read_text(encoding="utf-8"))
COURSE_OPTIONS = json.loads((ROOT / "static" / "course_options.json").read_text(encoding="utf-8"))
for topic, course in COURSES.items():
    course["alternatives"] = COURSE_OPTIONS[topic]
ROLES = sorted({role for group in STREAMS.values() for role in group["roles"]})


def academic_error(stream, degree, role):
    if stream not in STREAMS:
        return "Choose an academic stream from the list."
    if degree not in STREAMS[stream]["degrees"]:
        return "Choose a degree listed for your academic stream."
    if not 2 <= len(role) <= 80 or not any(c.isalpha() for c in role) or not role.isprintable():
        return "Enter a placement role between 2 and 80 characters."
    return None


def focus_topic(role):
    for pattern, topic in [
        ("human resources|hr |talent|operations|supply chain", "HR & Operations Management"),
        ("market|brand|sales|product manager|consultant", "Business Strategy & Marketing"),
        ("financ|account|investment", "Financial & Market Analysis"),
        ("database|data analyst|business analyst", "DBMS & SQL"),
        ("software|developer|devops|cloud|mobile", "Data Structures"),
        ("ai engineer|data scientist|qa engineer", "Python & OOP"),
        ("analyst|scientist|engineer|research|statistic|quality", "Quantitative Aptitude"),
    ]:
        if re.search(pattern, role, re.I):
            return topic
    return "Logical Reasoning"


def recommended_topic(stream, role):
    topic = focus_topic(role)
    if role in STREAMS.get(stream, {}).get("roles", []):
        for skill, course in COURSES.items():
            if course.get("stream") == stream:
                return skill
    return topic
