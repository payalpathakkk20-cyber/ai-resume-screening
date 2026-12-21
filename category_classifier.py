import re

# ==========================================================
# ASVORA AI RESUME SCREENING
# IT SKILL-BASED RESUME CLASSIFICATION
# ==========================================================

CATEGORY_SKILLS = {

    # ---------------- PYTHON FULL STACK ----------------

    "Python Full Stack Developer": [
        # Programming
        "python", "oops", "object oriented programming",

        # Backend
        "django", "flask", "fastapi", "rest api",
        "restful api", "api development",
        "backend development", "microservices",

        # Frontend
        "html", "html5", "css", "css3",
        "javascript", "typescript", "react",
        "bootstrap", "tailwind css", "jquery",
        "responsive web design", "frontend development",

        # Database
        "mysql", "postgresql", "sqlite",
        "mongodb", "database management",

        # Tools
        "git", "github", "postman",
        "json", "ajax", "web development"
    ],

    # ---------------- JAVA FULL STACK ----------------

    "Java Full Stack Developer": [
        # Programming
        "java", "core java", "advanced java",
        "oops", "object oriented programming",

        # Backend
        "spring", "spring boot", "spring framework",
        "hibernate", "servlets", "jsp",
        "jdbc", "jpa", "rest api",
        "microservices", "maven", "gradle",

        # Frontend
        "html", "html5", "css", "css3",
        "javascript", "typescript", "react",
        "angular", "bootstrap", "jquery",
        "tailwind css", "responsive web design",

        # Database
        "mysql", "postgresql", "oracle",
        "mongodb", "sql",

        # Tools
        "git", "github", "postman",
        "json", "tomcat", "web development"
    ],

    # ---------------- MERN STACK ----------------

    "MERN Stack Developer": [
        # Frontend
        "html", "css", "javascript", "typescript",
        "react", "redux", "react router",
        "bootstrap", "tailwind css",

        # Backend
        "node.js", "nodejs", "express.js",
        "express", "rest api", "restful api",
        "jwt", "authentication", "authorization",

        # Database
        "mongodb", "mongoose",

        # Tools
        "npm", "git", "github",
        "postman", "json", "webpack",
        "web development"
    ],

    # ---------------- MEAN STACK ----------------

    "MEAN Stack Developer": [
        # Frontend
        "html", "css", "javascript", "typescript",
        "angular", "angular cli", "rxjs",
        "bootstrap", "tailwind css",

        # Backend
        "node.js", "nodejs", "express.js",
        "express", "rest api", "restful api",
        "jwt", "authentication", "authorization",

        # Database
        "mongodb", "mongoose",

        # Tools
        "npm", "git", "github",
        "postman", "json", "web development"
    ],

    # ---------------- DATA ANALYST ----------------

    "Data Analyst": [
        "sql", "mysql", "postgresql",
        "oracle", "excel", "advanced excel",
        "vlookup", "hlookup", "xlookup",
        "pivot table", "power query",
        "power bi", "dax", "tableau",
        "looker studio", "python", "pandas",
        "numpy", "matplotlib", "seaborn",
        "data visualization", "data cleaning",
        "data analysis", "data transformation",
        "data modeling", "statistics",
        "descriptive statistics", "data reporting",
        "business intelligence", "kpi",
        "dashboard development", "eda",
        "exploratory data analysis"
    ],

    # ---------------- DATA SCIENTIST ----------------

    "Data Scientist": [
        "python", "r programming", "sql",
        "pandas", "numpy", "scipy",
        "scikit-learn", "machine learning",
        "supervised learning", "unsupervised learning",
        "regression", "classification",
        "clustering", "decision tree",
        "random forest", "xgboost",
        "gradient boosting", "feature engineering",
        "feature selection", "model evaluation",
        "cross validation", "statistics",
        "probability", "hypothesis testing",
        "matplotlib", "seaborn", "plotly",
        "jupyter notebook", "eda",
        "exploratory data analysis",
        "predictive modeling", "time series analysis"
    ],

    # ---------------- DATA ENGINEER ----------------

    "Data Engineer": [
        "python", "sql", "pyspark",
        "apache spark", "hadoop", "hive",
        "kafka", "airflow", "etl",
        "elt", "data pipeline",
        "data warehousing", "snowflake",
        "databricks", "dbt",
        "aws glue", "azure data factory",
        "google bigquery", "redshift",
        "postgresql", "mysql",
        "data lake", "data lakehouse",
        "distributed computing",
        "apache flink", "data integration"
    ],

    # ---------------- AI / ML ENGINEER ----------------

    "AI/ML Engineer": [
        "python", "machine learning",
        "deep learning", "tensorflow",
        "pytorch", "keras", "scikit-learn",
        "natural language processing", "nlp",
        "computer vision", "opencv",
        "generative ai", "large language models",
        "llm", "transformers", "hugging face",
        "langchain", "llamaindex",
        "prompt engineering", "rag",
        "retrieval augmented generation",
        "neural networks", "cnn", "rnn",
        "lstm", "model deployment",
        "mlops", "mlflow", "vector database",
        "embeddings", "fine tuning",
        "reinforcement learning"
    ],

    # ---------------- CYBERSECURITY ----------------

    "Cybersecurity Analyst": [
        # Security Fundamentals
        "cybersecurity", "information security",
        "network security", "application security",
        "endpoint security", "cloud security",
        "data security", "security operations",
        "security architecture",

        # Ethical Hacking and Testing
        "ethical hacking", "penetration testing",
        "vulnerability assessment",
        "vulnerability management",
        "security auditing", "security testing",
        "web application security",
        "owasp", "owasp top 10",
        "bug bounty", "red teaming",
        "blue teaming",

        # Network and Protocols
        "tcp/ip", "dns", "dhcp",
        "http", "https", "firewall",
        "vpn", "ids", "ips",
        "network monitoring", "packet analysis",
        "wireshark", "nmap",
        "network scanning",

        # Security Tools
        "kali linux", "metasploit",
        "burp suite", "nessus",
        "openvas", "nikto",
        "john the ripper", "hashcat",
        "aircrack-ng", "sqlmap",
        "snort", "suricata",

        # SIEM and Monitoring
        "siem", "splunk", "qradar",
        "microsoft sentinel", "elastic security",
        "log analysis", "security monitoring",
        "incident response", "threat detection",
        "threat intelligence",
        "security information and event management",

        # Operating Systems and Scripting
        "linux", "windows server",
        "powershell", "bash",
        "python", "shell scripting",

        # Identity and Access Management
        "iam", "identity access management",
        "multi factor authentication",
        "mfa", "access control",
        "privileged access management",
        "encryption", "cryptography",
        "public key infrastructure", "pki",
        "ssl", "tls",

        # Governance and Compliance
        "iso 27001", "nist",
        "gdpr", "pci dss",
        "risk assessment", "security compliance",
        "digital forensics", "malware analysis",
        "phishing analysis", "incident management"
    ],

    # ---------------- CLOUD ENGINEER ----------------

    "Cloud Engineer": [
        "aws", "amazon web services",
        "microsoft azure", "azure",
        "google cloud", "gcp",
        "cloud computing", "cloud architecture",
        "cloud infrastructure",
        "ec2", "s3", "lambda",
        "azure virtual machines",
        "azure functions", "cloud storage",
        "iam", "vpc", "load balancing",
        "auto scaling", "cloud networking",
        "cloud security", "serverless",
        "kubernetes", "docker",
        "terraform", "cloud deployment"
    ],

    # ---------------- DEVOPS ENGINEER ----------------

    "DevOps Engineer": [
        "docker", "kubernetes",
        "jenkins", "terraform",
        "ansible", "puppet", "chef",
        "ci/cd", "continuous integration",
        "continuous deployment",
        "continuous delivery",
        "linux", "bash", "shell scripting",
        "git", "github", "gitlab",
        "github actions", "gitlab ci",
        "aws", "azure", "gcp",
        "prometheus", "grafana",
        "monitoring", "deployment automation",
        "infrastructure as code",
        "helm", "argocd", "nginx"
    ],

    # ---------------- QA AUTOMATION ----------------

    "QA Automation Engineer": [
        "selenium", "automation testing",
        "manual testing", "software testing",
        "pytest", "junit", "testng",
        "cypress", "playwright",
        "robot framework", "appium",
        "api testing", "postman",
        "rest assured", "performance testing",
        "load testing", "jmeter",
        "bug tracking", "jira",
        "test cases", "test planning",
        "regression testing", "smoke testing",
        "functional testing", "agile testing",
        "python", "java", "javascript"
    ],

    # ---------------- SOFTWARE DEVELOPER ----------------

    "Software Developer": [
        "java", "python", "c++", "c#",
        "c programming", "javascript",
        "data structures", "algorithms",
        "object oriented programming",
        "oops", "software development",
        "software engineering",
        "design patterns", "debugging",
        "git", "github", "api development",
        "problem solving", "unit testing"
    ]
}


# ==========================================================
# TEXT NORMALIZATION
# ==========================================================

def normalize_text(text):
    text = str(text).lower()

    text = re.sub(
        r'[^a-z0-9+#./ -]',
        ' ',
        text
    )

    return re.sub(r'\s+', ' ', text).strip()


# ==========================================================
# ACCURATE SKILL MATCHING
# ==========================================================

def has_skill(text, skill):

    skill = normalize_text(skill)

    # Flexible spaces between words
    skill_pattern = re.escape(skill).replace(r'\ ', r'\s+')

    pattern = (
        r'(?<![a-z0-9])'
        + skill_pattern
        + r'(?![a-z0-9])'
    )

    return bool(re.search(pattern, text))


# ==========================================================
# FULL STACK VALIDATION
# ==========================================================

def validate_full_stack(text, backend_skills, frontend_skills):

    backend_found = any(
        has_skill(text, skill)
        for skill in backend_skills
    )

    frontend_found = any(
        has_skill(text, skill)
        for skill in frontend_skills
    )

    return backend_found and frontend_found


# ==========================================================
# MAIN RESUME CLASSIFIER
# ==========================================================

def classify_resume(resume_text):

    text = normalize_text(resume_text)

    scores = {}
    matched_skills = {}

    # Match skills for every category
    for category, skills in CATEGORY_SKILLS.items():

        matches = []

        for skill in skills:

            if has_skill(text, skill):
                matches.append(skill)

        scores[category] = len(matches)
        matched_skills[category] = matches

    # ---------------- PYTHON FULL STACK VALIDATION ----------------

    python_backend = [
        "python", "django", "flask", "fastapi"
    ]

    python_frontend = [
        "html", "css", "javascript",
        "react", "angular", "vue.js"
    ]

    if not validate_full_stack(
        text, python_backend, python_frontend
    ):
        scores["Python Full Stack Developer"] = 0

    # ---------------- JAVA FULL STACK VALIDATION ----------------

    java_backend = [
        "java", "spring boot",
        "spring framework", "hibernate",
        "servlets", "jsp"
    ]

    java_frontend = [
        "html", "css", "javascript",
        "react", "angular"
    ]

    if not validate_full_stack(
        text, java_backend, java_frontend
    ):
        scores["Java Full Stack Developer"] = 0

    # ---------------- MERN STACK VALIDATION ----------------

    mern_required = [
        ["mongodb"],
        ["express", "express.js"],
        ["react"],
        ["node.js", "nodejs"]
    ]

    mern_valid = all(
        any(has_skill(text, skill) for skill in group)
        for group in mern_required
    )

    if not mern_valid:
        scores["MERN Stack Developer"] = 0

    # ---------------- MEAN STACK VALIDATION ----------------

    mean_required = [
        ["mongodb"],
        ["express", "express.js"],
        ["angular"],
        ["node.js", "nodejs"]
    ]

    mean_valid = all(
        any(has_skill(text, skill) for skill in group)
        for group in mean_required
    )

    if not mean_valid:
        scores["MEAN Stack Developer"] = 0

    # ---------------- PRIMARY CATEGORY ----------------

    sorted_categories = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    highest_score = sorted_categories[0][1]

    if highest_score < 2:

        primary_category = "Other IT Profiles"

    else:

        primary_category = sorted_categories[0][0]

    # ---------------- SECONDARY CATEGORIES ----------------

    secondary_categories = [
        category
        for category, score in sorted_categories
        if score >= 2 and category != primary_category
    ]

    category_skills = CATEGORY_SKILLS.get(primary_category, [])
    primary_matched_skills = matched_skills.get(primary_category, [])
    category_missing_skills = [
        skill
        for skill in category_skills
        if skill not in primary_matched_skills
    ]

    return {
        "primary_category": primary_category,

        "secondary_categories": secondary_categories[:3],

        "matched_skills": primary_matched_skills,

        "category_skills": category_skills,

        "category_missing_skills": category_missing_skills,

        "category_scores": scores
    }
