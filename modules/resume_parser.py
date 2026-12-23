import re
from datetime import datetime
from io import BytesIO
import fitz
from docx import Document

# This is a starter vocabulary. Expand it for the roles your application supports.
SKILL_VOCABULARY = [
    "python", "sql", "mysql", "postgresql", "excel", "power bi", "tableau",
    "statistics", "data analysis", "data visualization", "machine learning",
    "deep learning", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch",
    "nlp", "aws", "azure", "communication", "project management", "java",
    "c++", "html", "css", "javascript", "git", "docker"
]

INDIAN_CITIES = {
    city.strip().casefold(): city.strip()
    for city in """
        Agra|Ahmedabad|Aizawl|Ajmer|Akola|Aligarh|Allahabad|Ambala|Amravati|
        Amritsar|Anand|Asansol|Aurangabad|Ayodhya|Bareilly|Bathinda|Belgaum|
        Bengaluru|Bhilai|Bhopal|Bhubaneswar|Bikaner|Bilaspur|Bokaro|
        Chandigarh|Chennai|Coimbatore|Cuttack|Dehradun|Delhi|New Delhi|
        Dhanbad|Dhule|Dibrugarh|Durgapur|Erode|Faridabad|Firozabad|
        Gandhinagar|Gaya|Ghaziabad|Gorakhpur|Greater Noida|Guntur|Gurgaon|
        Gurugram|Gwalior|Haridwar|Hisar|Hubli|Hyderabad|Imphal|Indore|
        Jabalpur|Jaipur|Jalandhar|Jalgaon|Jalna|Jammu|Jamnagar|Jamshedpur|
        Jhansi|Jodhpur|Kakinada|Kalyan|Kanpur|Kochi|Kolhapur|Kolkata|
        Kollam|Kota|Kozhikode|Kurnool|Lucknow|Ludhiana|Madurai|Mangalore|
        Mandsaur|Mathura|Meerut|Moradabad|Mumbai|Mysore|Mysuru|Nagpur|
        Nanded|Nashik|Navi Mumbai|Nellore|Noida|Panaji|Panipat|Panvel|
        Patiala|Patna|Pimpri-Chinchwad|Pimpri Chinchwad|Pondicherry|
        Puducherry|Pune|Raipur|Rajkot|Ranchi|Rourkela|Saharanpur|Salem|
        Sambalpur|Sangli|Satara|Satna|Shillong|Shimla|Siliguri|Solapur|
        Srinagar|Surat|Thane|Thiruvananthapuram|Thrissur|Tiruchirappalli|
        Tirunelveli|Udaipur|Ujjain|Vadodara|Varanasi|Vijayawada|
        Visakhapatnam|Warangal|Wardha|Yavatmal|Pandharpur|Mohali|Moga|
        Muktsar|Pathankot|Hoshiarpur|Batala|Mansa|Rohtak|Karnal|
        Kurukshetra|Sonipat|Chhatrapati Sambhajinagar|
        Chhatrapati Sambhaji Nagar|Ahmednagar|Ahilyanagar|Osmanabad|
        Dharashiv|Beed|Parbhani|Latur|Nandurbar|Chandrapur|Bhandara|
        Gondia|Washim|Hingoli|Gadchiroli|Baramati|Sangamner|Shirdi|Miraj|
        Ichalkaranji|Ulhasnagar|Vasai-Virar|Mira-Bhayandar|Kharagpur|
        Haldia|Berhampur|Jharsuguda|Bhadrak|Puri|Balasore|Jorhat|Silchar|
        Tezpur|Tinsukia|Sagar|Rewa|Ratlam|Dewas|Neemuch|Chhindwara|Khandwa|
        Burhanpur|Betul|Mhow|Shivpuri|Morena|Sehore|
        Sahibzada Ajit Singh Nagar
    """.split("|")
    if city.strip()
}
INDIAN_CITY_PATTERN = re.compile(
    r"(?<![A-Za-z])(?:"
    + "|".join(
        re.escape(city)
        for city in sorted(INDIAN_CITIES.values(), key=len, reverse=True)
    )
    + r")(?![A-Za-z])",
    re.IGNORECASE
)

def extract_text(uploaded_file):
    raw = uploaded_file.getvalue()
    name = uploaded_file.name.lower()

    if name.endswith(".pdf"):
        doc = fitz.open(stream=raw, filetype="pdf")
        return "\n".join(page.get_text("text") for page in doc)

    if name.endswith(".docx"):
        document = Document(BytesIO(raw))
        chunks = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                chunks.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(chunks)

    raise ValueError("Unsupported file type. Upload PDF or DOCX.")

def extract_email(text):
    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return match.group(0) if match else ""

def extract_phone(text):
    # Heuristic for common phone formats; verify against the source resume.
    matches = re.findall(r"(?:\+?\d[\d\s().-]{8,}\d)", text)
    for value in matches:
        digits = re.sub(r"\D", "", value)
        if 10 <= len(digits) <= 13:
            return value.strip()
    return ""


def extract_city(text):
    lines = text.splitlines()
    header_lines = lines[:60]
    city_label = re.compile(
        r"^\s*(?:current\s+)?city\s*[:\-]\s*(?P<value>.*?)\s*$",
        re.IGNORECASE
    )
    current_location_label = re.compile(
        r"^\s*current\s+location\s*[:\-]\s*(?P<value>.*?)\s*$",
        re.IGNORECASE
    )
    location_label = re.compile(
        r"^\s*location\s*[:\-]\s*(?P<value>.*?)\s*$",
        re.IGNORECASE
    )
    address_label = re.compile(
        r"^\s*(?:(?:permanent|residential|present|current|mailing)\s+)?"
        r"(?:address|residence)\s*[:\-]\s*(?P<value>.*?)\s*$",
        re.IGNORECASE
    )
    states_and_uts = (
        "Andaman and Nicobar Islands", "Andhra Pradesh", "Arunachal Pradesh",
        "Dadra and Nagar Haveli and Daman and Diu", "Himachal Pradesh",
        "Jammu and Kashmir", "Madhya Pradesh", "Uttar Pradesh",
        "West Bengal", "Tamil Nadu", "Chhattisgarh", "Uttarakhand",
        "Maharashtra", "Karnataka", "Telangana", "Rajasthan", "Gujarat",
        "Haryana", "Jharkhand", "Meghalaya", "Mizoram", "Nagaland",
        "Manipur", "Tripura", "Sikkim", "Punjab", "Kerala", "Bihar",
        "Odisha", "Assam", "Goa", "Chandigarh", "Delhi", "Ladakh",
        "Lakshadweep", "Puducherry"
    )
    state_abbreviations = (
        "AN", "AP", "AR", "AS", "BR", "CH", "CG", "DD", "DL", "DN",
        "GA", "GJ", "HR", "HP", "JK", "JH", "KA", "KL", "LD", "MP",
        "MH", "MN", "ML", "MZ", "NL", "OD", "PB", "PY", "RJ", "SK",
        "TN", "TS", "TR", "UP", "UK", "WB"
    )
    state_names = sorted(
        states_and_uts + state_abbreviations,
        key=len,
        reverse=True
    )
    state_name_values = {name.casefold() for name in state_names}
    state_pattern = re.compile(
        r"(?<![A-Za-z])(?:" + "|".join(re.escape(state) for state in state_names)
        + r")(?![A-Za-z])",
        re.IGNORECASE
    )
    postal_code_pattern = re.compile(r"\b[1-9]\d{5}\b")
    non_city_values = {
        "remote", "hybrid", "on-site", "onsite", "india", "work from home"
    }
    non_city_words = {
        "ai", "ml", "track", "record", "resume", "profile", "career",
        "objective", "summary", "education", "experience", "skill",
        "skills", "project", "projects", "engineer", "engineering",
        "developer", "analyst", "scientist", "consultant", "manager",
        "intern", "internship", "company", "employment", "work"
    }

    def clean_city(value):
        city = re.sub(r"\b(?:city|location|address|residence)\s*[:\-]\s*", "", value, flags=re.IGNORECASE)
        city = re.sub(r"\b\d{5,6}\b.*$", "", city).strip(" \t,.;:-")
        city = re.sub(r"^(?:near|at|dist\.?|district)\s+", "", city, flags=re.IGNORECASE)
        words = set(re.findall(r"[a-z]+", city.casefold()))
        if (
            not city
            or city.casefold() in non_city_values
            or city.casefold() in state_name_values
            or re.search(r"[/\\@]", city)
            or len(city) > 60
            or len(words) > 4
            or words & non_city_words
            or extract_skills(city)
        ):
            return ""
        return INDIAN_CITIES.get(city.casefold(), "")

    def city_mentioned_in(value):
        match = INDIAN_CITY_PATTERN.search(value)
        if match:
            return INDIAN_CITIES.get(match.group(0).casefold(), "")
        return ""

    def city_before_state(value):
        for state_match in state_pattern.finditer(value):
            preceding = value[:state_match.start()]
            if not re.search(r"[,|;]", preceding):
                continue
            parts = [
                part.strip(" \t,.;:-")
                for part in re.split(r"[,|;]", preceding)
                if part.strip(" \t,.;:-")
            ]
            if parts:
                return clean_city(parts[-1])
        return ""

    def address_city(value):
        city = city_before_state(value)
        if city:
            return city
        city = city_mentioned_in(value)
        if city:
            return city

        without_postal_code = postal_code_pattern.sub("", value).strip(" \t,.;:-")
        parts = [
            part.strip(" \t,.;:-")
            for part in re.split(r"[,|;]", without_postal_code)
            if part.strip(" \t,.;:-")
        ]
        if not parts:
            return ""
        candidate = parts[-1]
        candidate = re.sub(r"^(?:flat|house|h\.?\s*no\.?|plot)\s*[\w/-]*\s*", "", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\b(?:road|rd|street|st|lane|nagar|colony)\b.*$", "", candidate, flags=re.IGNORECASE).strip()
        return clean_city(candidate)

    def labeled_value(lines, index, match):
        value = match.group("value").strip()
        if value:
            return value
        following_lines = [
            line.strip()
            for line in lines[index + 1:index + 4]
            if line.strip()
        ]
        return ", ".join(following_lines)

    for pattern in (city_label, current_location_label):
        for index, line in enumerate(lines):
            match = pattern.match(line)
            if match:
                value = labeled_value(lines, index, match)
                city = city_before_state(value) or clean_city(
                    re.split(r"[,|;]", value, maxsplit=1)[0]
                ) or city_mentioned_in(value)
                if city:
                    return city

    for index, line in enumerate(header_lines):
        match = location_label.match(line)
        if match:
            value = labeled_value(header_lines, index, match)
            city = city_before_state(value) or clean_city(
                re.split(r"[,|;]", value, maxsplit=1)[0]
            ) or city_mentioned_in(value)
            if city:
                return city

    labeled_addresses = []
    address_chunks = []
    for index, line in enumerate(lines):
        match = address_label.match(line)
        if match:
            labeled_addresses.append(labeled_value(lines, index, match))
        elif state_pattern.search(line) or postal_code_pattern.search(line):
            address_chunks.append(line)

    for chunk in labeled_addresses + address_chunks:
        city = address_city(chunk)
        if city:
            return city

    return ""


def extract_name(text):
    # Simple first-lines heuristic; may need human correction.
    for line in [x.strip() for x in text.splitlines() if x.strip()][:8]:
        clean = re.sub(r"[^A-Za-z .'-]", "", line).strip()
        words = clean.split()
        if 2 <= len(words) <= 4 and not any(
            term in clean.lower() for term in ["resume", "curriculum vitae", "profile", "email"]
        ):
            return clean
    return ""

def extract_skills(text):
    lower = text.lower()
    found = []
    for skill in SKILL_VOCABULARY:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            found.append(skill.title() if skill not in ["c++", "nlp", "aws", "html", "css", "sql"] else skill.upper())
    return sorted(set(found))

def extract_education(text):
    terms = ["B.E.", "B.Tech", "Bachelor", "B.Sc", "M.Sc", "M.Tech", "MBA", "Ph.D", "Diploma", "HSC", "SSC"]
    lower = text.lower()
    return [term for term in terms if term.lower() in lower]


_RESUME_SECTION_HEADINGS = {
    "project": ("projects",),
    "projects": ("projects",),
    "project work": ("projects",),
    "project experience": ("projects",),
    "project details": ("projects",),
    "academic project": ("projects",),
    "academic projects": ("projects",),
    "personal project": ("projects",),
    "personal projects": ("projects",),
    "professional project": ("projects",),
    "professional projects": ("projects",),
    "selected project": ("projects",),
    "selected projects": ("projects",),
    "key project": ("projects",),
    "key projects": ("projects",),
    "major project": ("projects",),
    "major projects": ("projects",),
    "internship": ("internships",),
    "internships": ("internships",),
    "internship experience": ("internships",),
    "internship experiences": ("internships",),
    "internship details": ("internships",),
    "experience": ("experience",),
    "work experience": ("experience",),
    "professional experience": ("experience",),
    "employment history": ("experience",),
    "work history": ("experience",),
    "career history": ("experience",),
    "projects and internships": ("projects", "internships"),
    "internships and projects": ("projects", "internships"),
    "projects and internship": ("projects", "internships"),
    "internship and projects": ("projects", "internships"),
    "summary": (),
    "professional summary": (),
    "profile": (),
    "career objective": (),
    "objective": (),
    "education": (),
    "education details": (),
    "academic background": (),
    "technical skills": (),
    "skills": (),
    "key skills": (),
    "certifications": (),
    "certificates": (),
    "achievements": (),
    "awards": (),
    "publications": (),
    "volunteer experience": (),
    "extracurricular activities": (),
    "languages": (),
    "personal details": (),
    "declaration": (),
    "references": (),
    "contact": (),
    "training": (),
    "courses": (),
    "interests": (),
    "hobbies": (),
    "additional information": (),
    "extra curricular activities": (),
}


def _normalize_resume_heading(value):
    heading = re.sub(r"^\s*\d+(?:\.\d+)*[.)]?\s*", "", value)
    heading = re.sub(r"^\s*[-*#•▪]+\s*", "", heading)
    heading = re.sub(r"[\s:|–—-]+$", "", heading).strip()
    return re.sub(r"\s+", " ", heading).casefold().replace("&", "and")


def _match_resume_section_heading(line):
    heading = _normalize_resume_heading(line)
    if heading in _RESUME_SECTION_HEADINGS:
        return _RESUME_SECTION_HEADINGS[heading], ""

    for delimiter in (":", "|"):
        if delimiter in line:
            possible_heading, _, inline_content = line.partition(delimiter)
            possible_heading = _normalize_resume_heading(possible_heading)
            if possible_heading in _RESUME_SECTION_HEADINGS:
                return (
                    _RESUME_SECTION_HEADINGS[possible_heading],
                    inline_content.strip(),
                )

    return None


def extract_project_and_internship_sections(text):
    sections = {
        "projects": [],
        "internships": [],
        "experience_with_internship": [],
    }
    active_categories = None
    active_lines = []

    def save_active_section():
        if active_categories is None:
            return

        content = "\n".join(active_lines).strip()
        if not content:
            return

        for category in ("projects", "internships"):
            if category in active_categories and content not in sections[category]:
                sections[category].append(content)

        if (
            "experience" in active_categories
            and re.search(r"\bintern(?:ships?|s|ed|ing)?\b", content, re.IGNORECASE)
            and content not in sections["experience_with_internship"]
        ):
            sections["experience_with_internship"].append(content)

    for line in text.splitlines():
        section_heading = _match_resume_section_heading(line)
        if section_heading is not None:
            save_active_section()
            active_categories, inline_content = section_heading
            active_lines = [inline_content] if inline_content else []
        elif active_categories is not None:
            active_lines.append(line.rstrip())

    save_active_section()
    return sections


def extract_experience_breakdown(text):
    lines = text.splitlines()
    active_categories = None
    active_type = None
    previous_lines = []
    intervals = {
        "internship": set(),
        "work": set(),
    }
    section_stated_months = {
        "internship": [],
        "work": [],
    }
    general_stated_months = {
        "internship": [],
        "work": [],
    }

    month_names = (
        r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|"
        r"may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
        r"sep(?:t(?:ember)?)?|oct(?:ober)?|"
        r"nov(?:ember)?|dec(?:ember)?"
    )
    range_separator = r"\s*(?:-|–|—|to|until)\s*"
    present = r"present|current|now"
    named_month_range = re.compile(
        rf"\b(?P<start_month>{month_names})\.?\s+"
        rf"(?P<start_year>\d{{4}}){range_separator}"
        rf"(?:(?P<end_month>{month_names})\.?\s+"
        rf"(?P<end_year>\d{{4}})|(?P<end_present>{present}))",
        re.IGNORECASE,
    )
    numeric_month_range = re.compile(
        rf"\b(?P<start_month>0?[1-9]|1[0-2])\s*[/.-]\s*"
        rf"(?P<start_year>\d{{4}}){range_separator}"
        rf"(?:(?P<end_month>0?[1-9]|1[0-2])\s*[/.-]\s*"
        rf"(?P<end_year>\d{{4}})|(?P<end_present>{present}))",
        re.IGNORECASE,
    )
    year_range = re.compile(
        rf"\b(?P<start_year>(?:19|20)\d{{2}}){range_separator}"
        rf"(?:(?P<end_year>(?:19|20)\d{{2}})|(?P<end_present>{present}))",
        re.IGNORECASE,
    )
    combined_duration = re.compile(
        r"\b(?P<years>\d+(?:\.\d+)?)(?P<years_plus>\+?)\s*"
        r"(?:years?|yrs?)"
        r"\s*(?:and\s*)?(?P<months>\d+)\s*(?:months?|mos?)\b",
        re.IGNORECASE,
    )
    month_duration = re.compile(
        r"\b(?P<months>\d+)(?P<months_plus>\+?)\s*(?:months?|mos?)\b",
        re.IGNORECASE,
    )
    year_duration = re.compile(
        r"\b(?P<years>\d+(?:\.\d+)?)(?P<years_plus>\+?)\s*"
        r"(?:years?|yrs?)\b",
        re.IGNORECASE,
    )
    internship_term = re.compile(
        r"\bintern(?:ships?|s|ed|ing)?\b",
        re.IGNORECASE,
    )
    work_term = re.compile(
        r"\b(?:experience|exp|employment|worked|working|employed|job|career)\b",
        re.IGNORECASE,
    )

    def store_interval(category, start_year, start_month, end_year, end_month):
        start = int(start_year) * 12 + int(start_month) - 1
        end = int(end_year) * 12 + int(end_month) - 1
        if start <= end and end - start < 600:
            intervals[category].add((start, end))

    def store_stated_duration(category, months, is_minimum):
        destination = (
            section_stated_months
            if active_type is not None
            else general_stated_months
        )
        destination[category].append((months, is_minimum))

    def duration_from_interval(matches, category, year_only=False):
        current_date = datetime.now()

        def month_number(value):
            try:
                return int(value)
            except ValueError:
                return datetime.strptime(value[:3].title(), "%b").month

        for match in matches:
            start_month = (
                month_number(match.group("start_month"))
                if not year_only
                else 1
            )
            start_year = int(match.group("start_year"))

            if match.group("end_present"):
                end_year = current_date.year
                end_month = current_date.month
            else:
                end_year = int(match.group("end_year"))
                end_month = (
                    month_number(match.group("end_month"))
                    if not year_only
                    else 12
                )

            store_interval(
                category,
                start_year,
                start_month,
                end_year,
                end_month,
            )

    def unique_interval_months(interval_values):
        ordered = sorted(interval_values)
        if not ordered:
            return 0

        total = 0
        start, end = ordered[0]
        for next_start, next_end in ordered[1:]:
            if next_start <= end:
                end = max(end, next_end)
            else:
                total += end - start + 1
                start, end = next_start, next_end
        return total + end - start + 1

    for line in lines:
        section_heading = _match_resume_section_heading(line)
        if section_heading is not None:
            active_categories, inline_content = section_heading
            if "internships" in active_categories:
                active_type = "internship"
            elif "experience" in active_categories:
                active_type = "work"
            else:
                active_type = None
            previous_lines = []
            if not inline_content:
                continue
            line = inline_content

        in_unrelated_section = (
            active_categories is not None
            and active_categories
            and not (
                "internships" in active_categories
                or "experience" in active_categories
            )
        )
        previous_context = " ".join(previous_lines[-2:])
        if in_unrelated_section:
            category = None
        elif internship_term.search(line):
            category = "internship"
        elif internship_term.search(previous_context):
            category = "internship"
        elif active_type == "internship":
            category = "internship"
        elif work_term.search(line):
            category = "work"
        elif active_type == "work":
            category = "work"
        elif work_term.search(previous_context):
            category = "work"
        else:
            category = None

        if category is not None:
            duration_from_interval(
                named_month_range.finditer(line),
                category,
            )
            duration_from_interval(
                numeric_month_range.finditer(line),
                category,
            )
            duration_from_interval(
                year_range.finditer(line),
                category,
                year_only=True,
            )

            combined_matches = list(combined_duration.finditer(line))
            remaining_line = line
            for match in reversed(combined_matches):
                months = round(float(match.group("years")) * 12)
                months += int(match.group("months"))
                store_stated_duration(
                    category,
                    months,
                    bool(match.group("years_plus")),
                )
                remaining_line = (
                    remaining_line[:match.start()]
                    + " "
                    + remaining_line[match.end():]
                )

            month_matches = list(month_duration.finditer(remaining_line))
            for match in month_matches:
                store_stated_duration(
                    category,
                    int(match.group("months")),
                    bool(match.group("months_plus")),
                )

            remaining_line = month_duration.sub(" ", remaining_line)
            for match in year_duration.finditer(remaining_line):
                store_stated_duration(
                    category,
                    round(float(match.group("years")) * 12),
                    bool(match.group("years_plus")),
                )

        previous_lines.append(line)

    category_months = {}
    category_is_minimum = {}
    for category in ("internship", "work"):
        if intervals[category]:
            category_months[category] = unique_interval_months(
                intervals[category]
            )
            category_is_minimum[category] = False
            continue

        durations = (
            section_stated_months[category]
            or general_stated_months[category]
        )
        category_months[category] = sum(
            months for months, _ in durations
        )
        category_is_minimum[category] = any(
            is_minimum for _, is_minimum in durations
        )

    all_intervals = intervals["internship"] | intervals["work"]
    total_months = unique_interval_months(all_intervals)
    total_months += sum(
        category_months[category]
        for category in ("internship", "work")
        if not intervals[category]
    )

    return {
        "internship_experience_months": category_months["internship"],
        "work_experience_months": category_months["work"],
        "internship_experience_is_minimum": (
            category_is_minimum["internship"]
        ),
        "work_experience_is_minimum": category_is_minimum["work"],
        "experience_months": total_months,
    }


def extract_experience_months(text):
    return extract_experience_breakdown(text)["experience_months"]


def extract_academic_scores(text):
    scores = []
    seen = set()
    number_pattern = r"\d{1,2}(?:\.\d+)?"
    cgpa_label = r"(?:c\.?\s*g\.?\s*p\.?\s*a\.?|g\.?\s*p\.?\s*a\.?|grade\s+point\s+average)"
    cgpa_prefix = re.compile(
        rf"(?<![a-z])(?P<label>{cgpa_label})(?![a-z])"
        rf"(?:\s*\([^)]{{0,40}}\))?"
        rf"(?:\s*(?:on|out\s+of)\s*10(?:\.0+)?)?"
        rf"\s*[:=\-]?\s*(?P<value>{number_pattern})"
        rf"(?:\s*(?:/|out\s+of)\s*(?P<maximum>{number_pattern}))?",
        re.IGNORECASE
    )
    cgpa_suffix = re.compile(
        rf"(?<![\d.])(?P<value>{number_pattern})"
        rf"(?:\s*(?:/|out\s+of)\s*(?P<maximum>{number_pattern}))?"
        rf"\s*(?P<label>{cgpa_label})(?![a-z])",
        re.IGNORECASE
    )
    level_patterns = [
        (
            "bachelor",
            re.compile(
                r"\b(?:bachelor(?:s|['’]s)?|undergraduate|"
                r"b\.?\s*e\.?|b\.?\s*tech|b\.?\s*sc|b\.?\s*com|"
                r"b\.?\s*ca|b\.?\s*a\.?|b\.?\s*arch|b\.?\s*pharm|"
                r"b\.?\s*des|b\.?\s*voc|bca|bba|bcom|barch|bpharm)\b",
                re.IGNORECASE
            )
        ),
        (
            "postgraduate",
            re.compile(
                r"\b(?:master(?:s|['’]s)?|postgraduate|m\.?\s*e\.?|"
                r"m\.?\s*tech|m\.?\s*sc|m\.?\s*com|mca|mba|ph\.?d)\b",
                re.IGNORECASE
            )
        ),
        (
            "hsc",
            re.compile(
                r"\b(?:h\.?\s*s\.?\s*c\.?|class\s*(?:12(?:th)?|xii)|"
                r"12th|higher secondary|senior secondary|intermediate|"
                r"plus\s*2)\b",
                re.IGNORECASE
            )
        ),
        (
            "ssc",
            re.compile(
                r"\b(?:s\.?\s*s\.?\s*c\.?|class\s*(?:10(?:th)?|x)|"
                r"10th|secondary school|matric(?:ulation)?)\b",
                re.IGNORECASE
            )
        ),
        (
            "school",
            re.compile(
                r"\bschool\b",
                re.IGNORECASE
            )
        ),
    ]
    percentage_label = re.compile(
        r"\b(?:percentage|percent(?:age)?|aggregate(?:\s+percentage)?|"
        r"marks\s+percentage)\b\s*(?:score|marks)?\s*[:=\-]?\s*"
        r"(\d{1,3}(?:\.\d+)?)",
        re.IGNORECASE
    )
    percentage_value = re.compile(
        r"(?<![\d.])(\d{1,3}(?:\.\d+)?)\s*(?:%|percent\b)",
        re.IGNORECASE
    )
    education_context = re.compile(
        r"\b(?:education|academic|school|college|university|degree|"
        r"bachelor|master|diploma|ssc|hsc|10th|12th|class\s*(?:10|12|x|xii)|"
        r"b\.?e\.?|b\.?tech|b\.?sc|m\.?e\.?|m\.?tech|m\.?sc|"
        r"bca|mca|mba|ph\.?d|higher secondary|senior secondary|"
        r"intermediate|matric(?:ulation)?)\b",
        re.IGNORECASE
    )
    lines = text.splitlines()
    line_starts = [0]
    line_starts.extend(match.end() for match in re.finditer(r"\n", text))

    def add_score(kind, value, level=None):
        value = round(float(value), 2)
        upper_limit = 100 if kind == "percentage" else 10
        if not 0 <= value <= upper_limit:
            return

        key = (kind, value, level)
        if key not in seen:
            score = {"kind": kind, "value": value}
            if kind == "cgpa":
                score["level"] = level or "unspecified"
            elif level:
                score["level"] = level
            scores.append(score)
            seen.add(key)

    def academic_level(start, end):
        score_line = max(
            index
            for index, line_start in enumerate(line_starts)
            if line_start <= start
        )
        score_line = min(score_line, len(lines) - 1)

        def line_level_matches(line_index):
            line = lines[line_index]
            line_start = line_starts[line_index]
            matches = []
            for priority, (level, pattern) in enumerate(level_patterns):
                matches.extend(
                    (
                        match.start(),
                        match.end(),
                        priority,
                        level
                    )
                    for match in pattern.finditer(line)
                )
            return line_start, matches

        score_line_start, same_line_matches = line_level_matches(score_line)
        if same_line_matches:
            return min(
                same_line_matches,
                key=lambda match: (
                    max(
                        0,
                        max(
                            score_line_start + match[0] - end,
                            start - (score_line_start + match[1])
                        )
                    ),
                    match[2]
                )
            )[3]

        for line_index in range(score_line - 1, max(-1, score_line - 3), -1):
            if (
                cgpa_prefix.search(lines[line_index])
                or cgpa_suffix.search(lines[line_index])
                or percentage_label.search(lines[line_index])
                or percentage_value.search(lines[line_index])
            ):
                break
            _, matches = line_level_matches(line_index)
            if matches:
                return min(
                    matches,
                    key=lambda match: (len(lines[line_index]) - match[1], match[2])
                )[3]

        return "unspecified"

    cgpa_matches = []
    for pattern in (cgpa_prefix, cgpa_suffix):
        for match in pattern.finditer(text):
            value = match.group("value")
            maximum = match.group("maximum")
            if pattern is cgpa_suffix:
                preceding_text = text[max(0, match.start("value") - 40):match.start("value")]
                if re.search(
                    r"(?:\b(?:class|standard|std|grade|year|semester|sem)\s*|"
                    r"/|\bout\s+of\s*)$",
                    preceding_text,
                    re.IGNORECASE
                ):
                    continue
            if maximum is None or float(maximum) == 10:
                cgpa_matches.append((match.start(), match.end(), value))

    for start, end, value in sorted(cgpa_matches):
        add_score("cgpa", value, academic_level(start, end))

    for line_index, line in enumerate(lines):
        line_start = line_starts[line_index]
        for match in percentage_label.finditer(line):
            start = line_start + match.start(1)
            end = line_start + match.end(1)
            level = academic_level(start, end)
            add_score(
                "percentage",
                match.group(1),
                level if level != "unspecified" else None
            )

        context_start = max(0, line_index - 2)
        nearby_text = "\n".join(lines[context_start:line_index + 1])
        if education_context.search(nearby_text):
            for match in percentage_value.finditer(line):
                start = line_start + match.start(1)
                end = line_start + match.end(1)
                level = academic_level(start, end)
                add_score(
                    "percentage",
                    match.group(1),
                    level if level != "unspecified" else None
                )

    return scores


def has_academic_score_in_range(
    scores,
    kind,
    lower,
    upper=None,
    lower_exclusive=False,
    upper_inclusive=False,
    level=None
):
    matching_scores = [
        score for score in scores or []
        if score.get("kind") == kind
    ]
    if level is not None:
        level_scores = [
            score for score in matching_scores
            if score.get("level") == level
        ]
        matching_scores = level_scores

    for score in matching_scores:
        value = score.get("value")
        if value is None:
            continue

        meets_lower = value > lower if lower_exclusive else value >= lower
        meets_upper = (
            upper is None
            or (value <= upper if upper_inclusive else value < upper)
        )
        if meets_lower and meets_upper:
            return True

    return False


def extract_experience_months(text):
    import re
    from datetime import datetime

    text = text.lower()
    values = []

    # Month names and abbreviations
    month_names = (
        r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|"
        r"may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
        r"sep(?:t(?:ember)?)?|oct(?:ober)?|"
        r"nov(?:ember)?|dec(?:ember)?"
    )

    def to_month_number(value):
        try:
            return datetime.strptime(value[:3].title(), "%b").month
        except ValueError:
            return None

    # 1. Combined experience: 1 year 6 months
    combined_pattern = (
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)"
        r"\s*(?:and\s*)?(\d+)\s*(?:months?|mos?)"
    )

    for match in re.finditer(combined_pattern, text):
        years = float(match.group(1))
        months = int(match.group(2))
        values.append(round(years * 12) + months)

    remaining_text = re.sub(combined_pattern, " ", text)

    # 2. Month-only experience
    month_patterns = [
        r"(\d+)\s*[- ]?\s*(?:months?|mos?)\s*"
        r"(?:of\s+)?(?:work\s+)?(?:experience|exp|internship|intern)\b",

        r"(?:experience|exp|internship|intern)\s*"
        r"(?:of\s*)?[:\-]?\s*(\d+)\s*[- ]?\s*(?:months?|mos?)\b",

        r"(?:worked|working|employed)\s+for\s+"
        r"(\d+)\s*[- ]?\s*(?:months?|mos?)\b"
    ]

    for pattern in month_patterns:
        for match in re.finditer(pattern, remaining_text):
            values.append(int(match.group(1)))

    # 3. Year-only experience
    year_patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*"
        r"(?:of\s+)?(?:work\s+)?(?:experience|exp)\b",

        r"(?:experience|exp)\s*[:\-]?\s*"
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\b"
    ]

    for pattern in year_patterns:
        for match in re.finditer(pattern, remaining_text):
            values.append(round(float(match.group(1)) * 12))

    # 4. Employment date ranges, such as Jan 2025 - Feb 2025
    date_pattern = (
        rf"\b({month_names})\.?\s+(\d{{4}})"
        rf"\s*(?:-|–|—|to|until)\s*"
        rf"({month_names})\.?\s+(\d{{4}})\b"
    )

    for line in text.splitlines():
        # Only consider lines mentioning work or employment
        if not re.search(
            r"experience|employment|internship|intern|worked|working|job|career",
            line
        ):
            continue

        for match in re.finditer(date_pattern, line):
            start_month = to_month_number(match.group(1))
            start_year = int(match.group(2))
            end_month = to_month_number(match.group(3))
            end_year = int(match.group(4))

            if start_month and end_month:
                duration = (
                    (end_year - start_year) * 12
                    + end_month - start_month + 1
                )

                if 1 <= duration <= 600:
                    values.append(duration)

    # Return the largest detected duration to avoid double counting
    return max(values) if values else 0


def parse_resume(uploaded_file):
    text = extract_text(uploaded_file)

    if not text.strip():
        raise ValueError("No selectable text found.")

    experience_breakdown = extract_experience_breakdown(text)
    experience_months = experience_breakdown["experience_months"]

    return {
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "city": extract_city(text),
        "skills": extract_skills(text),
        "education": extract_education(text),
        "academic_scores": extract_academic_scores(text),

        # Store total experience in months
        "experience_months": experience_months,
        "internship_experience_months": (
            experience_breakdown["internship_experience_months"]
        ),
        "work_experience_months": (
            experience_breakdown["work_experience_months"]
        ),
        "internship_experience_is_minimum": (
            experience_breakdown["internship_experience_is_minimum"]
        ),
        "work_experience_is_minimum": (
            experience_breakdown["work_experience_is_minimum"]
        ),

        # Keep years for your existing scoring module
        "experience_years": experience_months / 12,

        "resume_text": text
    }