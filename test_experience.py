

from modules.resume_parser import extract_experience_months

test_cases = [
    "1 month experience",
    "1 month of experience",
    "6 months internship",
    "Experience: 1 month",
    "1 year 3 months experience",
    "2.5 years experience",
    "Work Experience: Jan 2025 - Feb 2025"
]

for resume_text in test_cases:
    months = extract_experience_months(resume_text)
    print(f"{resume_text} => {months} months")
