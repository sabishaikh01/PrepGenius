from career import focus_topic
from database import get_db
from resume_review import has_term

# Stream-to-Topics Mapping
STREAM_TOPICS = {
    'IT & Computer Science': ['Quantitative Aptitude', 'Logical Reasoning', 'DBMS & SQL', 'Data Structures', 'Python & OOP'],
    'Management & Commerce (MBA)': ['Quantitative Aptitude', 'Logical Reasoning', 'Financial & Market Analysis', 'Business Strategy & Marketing', 'HR & Operations Management']
}

# Role-to-Topic Relevance Weights (0.0 to 1.0)
ROLE_WEIGHTS = {
    # IT Roles
    'Full Stack Developer': {'Python & OOP': 0.9, 'DBMS & SQL': 0.9, 'Data Structures': 0.8, 'Quantitative Aptitude': 0.7, 'Logical Reasoning': 0.7},
    'Software Engineer (SDE)': {'Data Structures': 1.0, 'Python & OOP': 0.9, 'DBMS & SQL': 0.8, 'Quantitative Aptitude': 0.8, 'Logical Reasoning': 0.8},
    'Data Analyst / AI Engineer': {'Python & OOP': 1.0, 'DBMS & SQL': 0.9, 'Quantitative Aptitude': 0.9, 'Logical Reasoning': 0.8, 'Data Structures': 0.6},
    # MBA / Management Roles
    'Financial Analyst': {'Financial & Market Analysis': 1.0, 'Quantitative Aptitude': 0.9, 'Business Strategy & Marketing': 0.8, 'Logical Reasoning': 0.8, 'HR & Operations Management': 0.6},
    'Marketing & Brand Manager': {'Business Strategy & Marketing': 1.0, 'Logical Reasoning': 0.8, 'Financial & Market Analysis': 0.7, 'Quantitative Aptitude': 0.7, 'HR & Operations Management': 0.7},
    'HR & Operations Manager': {'HR & Operations Management': 1.0, 'Business Strategy & Marketing': 0.8, 'Logical Reasoning': 0.8, 'Quantitative Aptitude': 0.7, 'Financial & Market Analysis': 0.6},
    'Management Consultant': {'Business Strategy & Marketing': 1.0, 'Financial & Market Analysis': 0.9, 'Logical Reasoning': 0.9, 'Quantitative Aptitude': 0.8, 'HR & Operations Management': 0.8},
}

# ATS Resume Keyword Benchmarks by Role
ROLE_KEYWORDS = {
    'Full Stack Developer': ['python', 'sql', 'html', 'css', 'javascript', 'flask', 'react', 'git', 'api', 'database', 'agile'],
    'Software Engineer (SDE)': ['data structures', 'algorithms', 'python', 'java', 'c++', 'oop', 'sql', 'git', 'problem solving', 'complexity'],
    'Data Analyst / AI Engineer': ['python', 'sql', 'pandas', 'machine learning', 'statistics', 'excel', 'visualization', 'data', 'model', 'analysis'],
    'Financial Analyst': ['financial modeling', 'valuation', 'excel', 'roi', 'balance sheet', 'forecasting', 'budgeting', 'accounting', 'risk', 'audit'],
    'Marketing & Brand Manager': ['market research', 'seo', 'campaign', 'branding', 'swot', 'customer acquisition', 'analytics', 'growth', 'strategy', 'sales'],
    'HR & Operations Manager': ['recruitment', 'kpi', 'six sigma', 'supply chain', 'talent', 'employee engagement', 'operations', 'lean', 'compliance', 'leadership'],
    'Management Consultant': ['strategy', 'stakeholder', 'kpi', 'roi', 'market entry', 'analysis', 'presentation', 'problem solving', 'cross-functional', 'leadership']
}

# Company Eligibility & Readiness Benchmarks
COMPANY_BENCHMARKS = {
    'IT & Computer Science': [
        {'name': 'TCS Digital / Ninja', 'min_cgpa': 6.5, 'min_acc': 55, 'focus': 'Aptitude, Python/Java & DBMS'},
        {'name': 'Infosys Specialist Programmer', 'min_cgpa': 7.0, 'min_acc': 65, 'focus': 'Data Structures & Logical Reasoning'},
        {'name': 'Accenture / Cognizant', 'min_cgpa': 6.0, 'min_acc': 50, 'focus': 'Aptitude, OOP & Communication'},
        {'name': 'Amazon / Product SDE', 'min_cgpa': 8.0, 'min_acc': 80, 'focus': 'Advanced Data Structures & System Logic'}
    ],
    'Management & Commerce (MBA)': [
        {'name': 'Deloitte / KPMG Consulting', 'min_cgpa': 7.5, 'min_acc': 70, 'focus': 'Business Strategy, Case Studies & Aptitude'},
        {'name': 'HDFC / ICICI Management Trainee', 'min_cgpa': 6.5, 'min_acc': 60, 'focus': 'Financial Analysis & Customer Strategy'},
        {'name': 'EY / PwC Financial Advisory', 'min_cgpa': 7.0, 'min_acc': 65, 'focus': 'Financial Ratios, Audit & Logical Reasoning'},
        {'name': 'Amazon Operations / Category Manager', 'min_cgpa': 7.5, 'min_acc': 75, 'focus': 'HR & Operations, KPIs & Data Interpretation'}
    ]
}

def get_topics_for_stream(stream):
    return STREAM_TOPICS.get(stream, ['Quantitative Aptitude', 'Logical Reasoning'])

def generate_recommendations(user_id, stream, target_role):
    conn = get_db()
    recommendations = []
    topics = get_topics_for_stream(stream)
    default_weights = ROLE_WEIGHTS.get(target_role, {t: 1.0 if t == focus_topic(target_role) else 0.8 for t in topics})

    for topic in topics:
        attempts = conn.execute(
            'SELECT total_score, max_score FROM AssessmentAttempts WHERE user_id = ? AND topic = ?',
            (user_id, topic)
        ).fetchall()

        role_rel = default_weights.get(topic, 0.75)

        if not attempts:
            accuracy = None
            skill_gap = 0.75
            practice_need = 1.0
            level = "Diagnostic"
            reason = f"No baseline recorded for {topic}. Take a diagnostic quiz to calibrate your {target_role} plan."
        else:
            total_correct = sum(a['total_score'] for a in attempts)
            total_qs = sum(a['max_score'] for a in attempts)
            accuracy = round((total_correct / total_qs) * 100, 1) if total_qs > 0 else 0.0
            skill_gap = round(1.0 - (accuracy / 100.0), 2)
            practice_need = round(max(0.2, 1.0 - (len(attempts) * 0.2)), 2)

            if accuracy < 50:
                level = "Easy / Foundational"
                reason = f"Accuracy is {accuracy}% (< 50%). Focus on foundational concepts and core examples."
            elif accuracy <= 75:
                level = "Medium / Guided"
                reason = f"Accuracy is {accuracy}% (50%–75%). Practice medium-difficulty scenarios for consistency."
            else:
                level = "Hard / Advanced"
                reason = f"Strong accuracy ({accuracy}% > 75%). Ready for advanced company-level challenges."

        priority_score = round((0.50 * skill_gap) + (0.30 * role_rel) + (0.20 * practice_need), 3)
        resource = conn.execute('SELECT * FROM Resources WHERE topic = ? LIMIT 1', (topic,)).fetchone()

        recommendations.append({
            'topic': topic,
            'accuracy': accuracy,
            'level': level,
            'priority_score': priority_score,
            'reason': reason,
            'resource_title': resource['title'] if resource else 'Domain Study Guide',
            'resource_url': resource['resource_url'] if resource else '#',
            'resource_id': resource['resource_id'] if resource else None
        })

    recommendations.sort(key=lambda x: x['priority_score'], reverse=True)

    conn.execute('DELETE FROM Recommendations WHERE user_id = ?', (user_id,))
    for rec in recommendations:
        conn.execute('''
            INSERT INTO Recommendations (user_id, topic, priority_score, reason, resource_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, rec['topic'], rec['priority_score'], rec['reason'], rec['resource_id']))
    conn.commit()
    conn.close()
    return recommendations

def analyze_resume_ats(resume_text, target_role):
    keywords = ROLE_KEYWORDS.get(target_role, ['project', 'team', 'communication', 'analysis', 'experience', 'improved'])
    matched = [kw for kw in keywords if has_term(resume_text, kw)]
    missing = [kw for kw in keywords if kw not in matched]
    score = round((len(matched) / len(keywords)) * 100) if keywords else 0
    return score, matched, missing

def evaluate_company_readiness(stream, cgpa, avg_accuracy):
    companies = COMPANY_BENCHMARKS.get(stream, [])
    results = []
    for comp in companies:
        cgpa_ok = cgpa >= comp['min_cgpa']
        acc_ok = avg_accuracy >= comp['min_acc']
        if cgpa_ok and acc_ok:
            status = 'Eligible & Interview Ready'
        elif cgpa_ok and not acc_ok:
            status = f"CGPA Eligible (Need {comp['min_acc']}%+ Test Accuracy)"
        else:
            status = f"Requires {comp['min_cgpa']}+ CGPA"
        results.append({
            'name': comp['name'],
            'min_cgpa': comp['min_cgpa'],
            'min_acc': comp['min_acc'],
            'focus': comp['focus'],
            'status': status,
            'ready': (cgpa_ok and acc_ok)
        })
    return results

def evaluate_interview_response(question_key, answer_text):
    rubrics = {
        'intro': {
            'keywords': ['degree', 'project', 'skills', 'internship', 'problem', 'team', 'goal', 'leadership', 'experience'],
            'ideal_hint': 'Use the Present-Past-Future formula: current degree/skills, key projects/internships, and target career goal.'
        },
        'oop': {
            'keywords': ['encapsulation', 'inheritance', 'polymorphism', 'abstraction', 'class', 'object', 'reusability', 'security'],
            'ideal_hint': 'Define all four OOP pillars and give a concrete software example.'
        },
        'mba_case': {
            'keywords': ['customer', 'revenue', 'cost', 'market', 'roi', 'swot', 'retention', 'competitor', 'data', 'strategy'],
            'ideal_hint': 'Analyze customer churn, pricing/value proposition, marketing channels, and measurable ROI.'
        },
        'dbms': {
            'keywords': ['acid', 'atomicity', 'consistency', 'isolation', 'durability', 'primary key', 'normalization', 'index'],
            'ideal_hint': 'Explain ACID properties and how 3NF removes data redundancy.'
        }
    }
    rubric = rubrics.get(question_key, rubrics['intro'])
    words = answer_text.lower().split()
    word_count = len(words)

    matched = [kw for kw in rubric['keywords'] if kw in answer_text.lower()]
    relevance_score = min(40, int((len(matched) / max(3, len(rubric['keywords']) * 0.45)) * 40))
    structure_score = 30 if word_count >= 25 else (15 if word_count >= 10 else 5)
    clarity_score = 30 if ('.' in answer_text and word_count >= 15) else 15

    total_score = min(100, relevance_score + structure_score + clarity_score)
    missing = [kw for kw in rubric['keywords'][:4] if kw not in matched]

    feedback = (
        f"Score: {total_score}/100 (Relevance: {relevance_score}/40, Structure: {structure_score}/30, Clarity: {clarity_score}/30). "
        f"Concepts detected: {', '.join(matched) if matched else 'None'}. "
        f"{'Missing key terms: ' + ', '.join(missing) + '. ' if missing else ''}"
        f"Coach Tip: {rubric['ideal_hint']}"
    )
    return total_score, feedback
