import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = 'prepgenius.db'

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    # 1. Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS Users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 2. Expanded Multi-Stream StudentProfile table
    c.execute('''
        CREATE TABLE IF NOT EXISTS StudentProfile (
            profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            stream TEXT DEFAULT 'IT & Computer Science',
            degree TEXT DEFAULT 'MCA',
            branch TEXT DEFAULT 'Computer Applications',
            cgpa REAL DEFAULT 8.0,
            graduation_year INTEGER DEFAULT 2027,
            target_role TEXT DEFAULT 'Full Stack Developer',
            skills TEXT DEFAULT 'Python, SQL, HTML/CSS',
            interests TEXT DEFAULT 'Web Development, AI',
            FOREIGN KEY (user_id) REFERENCES Users(user_id)
        )
    ''')

    # 3. Multi-Stream Questions table
    c.execute('''
        CREATE TABLE IF NOT EXISTS Questions (
            question_id INTEGER PRIMARY KEY AUTOINCREMENT,
            stream TEXT NOT NULL,
            category TEXT NOT NULL,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            question_text TEXT NOT NULL,
            opt_a TEXT NOT NULL,
            opt_b TEXT NOT NULL,
            opt_c TEXT NOT NULL,
            opt_d TEXT NOT NULL,
            answer_key TEXT NOT NULL
        )
    ''')

    # 4. AssessmentAttempts & Responses
    c.execute('''
        CREATE TABLE IF NOT EXISTS AssessmentAttempts (
            attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            topic TEXT NOT NULL,
            total_score INTEGER NOT NULL,
            max_score INTEGER NOT NULL,
            completed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES Users(user_id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS Responses (
            response_id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            answer TEXT,
            is_correct INTEGER NOT NULL,
            FOREIGN KEY (attempt_id) REFERENCES AssessmentAttempts(attempt_id),
            FOREIGN KEY (question_id) REFERENCES Questions(question_id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS ResponseSnapshots (
            response_id INTEGER PRIMARY KEY,
            question_text TEXT NOT NULL,
            answer_key TEXT NOT NULL,
            FOREIGN KEY (response_id) REFERENCES Responses(response_id)
        )
    ''')

    # 5. Resources & Recommendations
    c.execute('''
        CREATE TABLE IF NOT EXISTS Resources (
            resource_id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            title TEXT NOT NULL,
            resource_url TEXT NOT NULL,
            resource_type TEXT NOT NULL
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS Recommendations (
            recommendation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            priority_score REAL NOT NULL,
            reason TEXT NOT NULL,
            resource_id INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES Users(user_id),
            FOREIGN KEY (resource_id) REFERENCES Resources(resource_id)
        )
    ''')

    # 6. Practical Submissions (Coding & Management Case Studies)
    c.execute('''
        CREATE TABLE IF NOT EXISTS PracticalSubmissions (
            sub_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            problem_title TEXT NOT NULL,
            submission_text TEXT NOT NULL,
            passed_tests INTEGER NOT NULL,
            total_tests INTEGER NOT NULL,
            submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 7. Interview & Resume ATS Logs
    c.execute('''
        CREATE TABLE IF NOT EXISTS InterviewSubmissions (
            int_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            response_text TEXT NOT NULL,
            score INTEGER NOT NULL,
            feedback TEXT NOT NULL,
            submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS ResumeScans (
            scan_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            ats_score INTEGER NOT NULL,
            matched_keywords TEXT,
            missing_keywords TEXT,
            scanned_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Seed Default Admin
    c.execute("SELECT * FROM Users WHERE email = 'admin@prepgenius.com'")
    if not c.fetchone():
        c.execute(
            "INSERT INTO Users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ('System Admin', 'admin@prepgenius.com', generate_password_hash('admin123'), 'admin')
        )

    # Seed Comprehensive Multi-Stream Question Bank (IT + MBA + Common Aptitude)
    c.execute("SELECT COUNT(*) FROM Questions")
    if c.fetchone()[0] == 0:
        sample_questions = [
            # COMMON: Quantitative Aptitude
            ('All', 'Aptitude', 'Quantitative Aptitude', 'Easy', 'A train 120m long passes a pole in 6 seconds. What is its speed in km/hr?', '60 km/hr', '72 km/hr', '54 km/hr', '80 km/hr', '72 km/hr'),
            ('All', 'Aptitude', 'Quantitative Aptitude', 'Medium', 'If the cost price of 15 articles equals the selling price of 12 articles, find the profit percentage.', '20%', '25%', '15%', '30%', '25%'),
            ('All', 'Aptitude', 'Quantitative Aptitude', 'Hard', 'A and B finish a task in 12 days, B and C in 15 days, C and A in 20 days. In how many days can A alone finish it?', '20 days', '30 days', '24 days', '40 days', '30 days'),
            # COMMON: Logical Reasoning
            ('All', 'Aptitude', 'Logical Reasoning', 'Easy', 'Find the next number in the series: 2, 6, 12, 20, 30, ?', '40', '42', '44', '36', '42'),
            ('All', 'Aptitude', 'Logical Reasoning', 'Medium', 'If CLOUD is coded as DMPVE, how is BRAIN coded?', 'CSBJO', 'CSBKO', 'CRBJO', 'DSBJO', 'CSBJO'),
            ('All', 'Aptitude', 'Logical Reasoning', 'Hard', 'Pointing to a photo, a man said, "He is the son of my mother\'s only son." Who is in the photo?', 'His brother', 'His son', 'His nephew', 'Himself', 'His son'),
            # IT STREAM: DBMS & SQL
            ('IT & Computer Science', 'Technical', 'DBMS & SQL', 'Easy', 'Which SQL command removes all records from a table without deleting its structure?', 'DROP', 'DELETE', 'TRUNCATE', 'REMOVE', 'TRUNCATE'),
            ('IT & Computer Science', 'Technical', 'DBMS & SQL', 'Medium', 'Which normal form eliminates transitive functional dependency?', '1NF', '2NF', '3NF', 'BCNF', '3NF'),
            ('IT & Computer Science', 'Technical', 'DBMS & SQL', 'Hard', 'Which isolation level prevents dirty and non-repeatable reads, but allows phantom reads?', 'Read Uncommitted', 'Read Committed', 'Repeatable Read', 'Serializable', 'Repeatable Read'),
            # IT STREAM: Data Structures
            ('IT & Computer Science', 'Technical', 'Data Structures', 'Easy', 'Which data structure follows the LIFO (Last In, First Out) principle?', 'Queue', 'Stack', 'Linked List', 'Tree', 'Stack'),
            ('IT & Computer Science', 'Technical', 'Data Structures', 'Medium', 'What is the worst-case time complexity of QuickSort?', 'O(n log n)', 'O(n)', 'O(n^2)', 'O(log n)', 'O(n^2)'),
            ('IT & Computer Science', 'Technical', 'Data Structures', 'Hard', 'Which traversal of a Binary Search Tree yields elements in sorted ascending order?', 'Preorder', 'Postorder', 'Inorder', 'Level-order', 'Inorder'),
            # IT STREAM: Python & OOP
            ('IT & Computer Science', 'Technical', 'Python & OOP', 'Easy', 'Which OOP concept allows a child class to provide a specific implementation of a parent method?', 'Encapsulation', 'Method Overriding', 'Abstraction', 'Data Hiding', 'Method Overriding'),
            ('IT & Computer Science', 'Technical', 'Python & OOP', 'Medium', 'What is the output of bool([]) in Python?', 'True', 'False', 'None', 'Error', 'False'),
            ('IT & Computer Science', 'Technical', 'Python & OOP', 'Hard', 'Which Python decorator defines a method bound to the class rather than an instance?', '@staticmethod', '@property', '@classmethod', '@abstractmethod', '@classmethod'),
            # MANAGEMENT / MBA STREAM: Financial & Market Analysis
            ('Management & Commerce (MBA)', 'Domain', 'Financial & Market Analysis', 'Easy', 'Which financial statement shows a company\'s assets, liabilities, and shareholders\' equity at a specific point in time?', 'Income Statement', 'Balance Sheet', 'Cash Flow Statement', 'Trial Balance', 'Balance Sheet'),
            ('Management & Commerce (MBA)', 'Domain', 'Financial & Market Analysis', 'Medium', 'What does ROI stand for in corporate finance and marketing evaluation?', 'Rate of Inflation', 'Return on Investment', 'Ratio of Income', 'Risk of Inventory', 'Return on Investment'),
            ('Management & Commerce (MBA)', 'Domain', 'Financial & Market Analysis', 'Hard', 'If Current Assets are ₹5,00,000 and Current Liabilities are ₹2,50,000, what is the Current Ratio?', '1.5 : 1', '2.0 : 1', '0.5 : 1', '2.5 : 1', '2.0 : 1'),
            # MANAGEMENT / MBA STREAM: Business Strategy & Marketing
            ('Management & Commerce (MBA)', 'Domain', 'Business Strategy & Marketing', 'Easy', 'What are the 4 Ps of the classic Marketing Mix?', 'Product, Price, Place, Promotion', 'People, Process, Profit, Plan', 'Price, Profit, Public, Product', 'Plan, Produce, Promote, Perform', 'Product, Price, Place, Promotion'),
            ('Management & Commerce (MBA)', 'Domain', 'Business Strategy & Marketing', 'Medium', 'In SWOT analysis, which two factors represent internal organizational attributes?', 'Strengths & Opportunities', 'Weaknesses & Threats', 'Strengths & Weaknesses', 'Opportunities & Threats', 'Strengths & Weaknesses'),
            ('Management & Commerce (MBA)', 'Domain', 'Business Strategy & Marketing', 'Hard', 'Which Porter\'s Five Forces factor measures the ease with which customers can switch to a competing product?', 'Supplier Power', 'Threat of New Entrants', 'Bargaining Power of Buyers', 'Industry Rivalry', 'Bargaining Power of Buyers'),
            # MANAGEMENT / MBA STREAM: HR & Operations Management
            ('Management & Commerce (MBA)', 'Domain', 'HR & Operations Management', 'Easy', 'What does KPI stand for in organizational performance management?', 'Key Process Integration', 'Key Performance Indicator', 'Knowledge Planning Index', 'Key Product Initiative', 'Key Performance Indicator'),
            ('Management & Commerce (MBA)', 'Domain', 'HR & Operations Management', 'Medium', 'Which inventory management methodology minimizes storage costs by receiving goods only as they are needed?', 'EOQ', 'Six Sigma', 'Just-In-Time (JIT)', 'FIFO', 'Just-In-Time (JIT)'),
            ('Management & Commerce (MBA)', 'Domain', 'HR & Operations Management', 'Hard', 'In Six Sigma quality management, what is the maximum number of defects allowed per million opportunities?', '3.4', '34', '0.34', '340', '3.4'),
        ]
        c.executemany('''
            INSERT INTO Questions (stream, category, topic, difficulty, question_text, opt_a, opt_b, opt_c, opt_d, answer_key)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_questions)

    # Seed Multi-Stream Learning Resources
    c.execute("SELECT COUNT(*) FROM Resources")
    if c.fetchone()[0] == 0:
        sample_resources = [
            ('Quantitative Aptitude', 'Quantitative Aptitude Formulas & Shortcuts', 'https://www.indiabix.com/aptitude/questions-and-answers/', 'Practice Portal'),
            ('Logical Reasoning', 'Logical Reasoning & Data Interpretation Guide', 'https://www.indiabix.com/logical-reasoning/questions-and-answers/', 'Practice Portal'),
            ('DBMS & SQL', 'SQL Joins, Normalization & ACID Properties', 'https://www.geeksforgeeks.org/dbms/', 'Study Guide'),
            ('Data Structures', 'Big-O Complexity & Data Structures Roadmap', 'https://www.geeksforgeeks.org/data-structures/', 'Interactive Tutorial'),
            ('Python & OOP', 'Python Object-Oriented Design Handbook', 'https://docs.python.org/3/tutorial/classes.html', 'Documentation'),
            ('Financial & Market Analysis', 'Corporate Finance, Ratios & Valuation Guide', 'https://www.investopedia.com/financial-term-dictionary-4769738', 'Finance Reference'),
            ('Business Strategy & Marketing', 'Harvard Business Review: Strategy & Marketing Frameworks', 'https://hbr.org/topic/subject/strategy', 'Case Study Hub'),
            ('HR & Operations Management', 'Lean Operations, Six Sigma & HR Analytics', 'https://www.shrm.org/topics-tools', 'Management Guide'),
        ]
        c.executemany('''
            INSERT INTO Resources (topic, title, resource_url, resource_type)
            VALUES (?, ?, ?, ?)
        ''', sample_resources)

    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Multi-Stream PrepGenius database initialized successfully!")
