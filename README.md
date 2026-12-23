# AI Resume Screening & Shortlisting Dashboard

A local Streamlit starter application. Upload multiple PDF/DOCX resumes, extract text and basic candidate fields, compare against a job description, review a transparent matching score, and export recruiter decisions.

## 1. Requirements
- Windows 10/11, macOS or Linux
- Python 3.10–3.12 recommended
- Internet connection for the first package installation

## 2. Create and activate a virtual environment (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell blocks activation, use Command Prompt:
```bat
.venv\Scripts\activate.bat
```

## 3. Install packages
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Run
```bash
python -m streamlit run app.py
```
Streamlit will print a local URL, usually http://localhost:8501. Open it in your browser.

The resume dashboard is the main page. Use **Log in** or **Sign up** in the top
header to open the account dialog; resume uploads are available after signing
in. Creating an account signs you in immediately. Accounts are saved in
`.streamlit/users.db` on the machine running the app, and passwords are stored
as salted PBKDF2 hashes. Use **Sign out** in the top header to end the session.

This built-in account store is intended for a local, single-machine app. For a
public or multi-user deployment, use a managed identity provider and secure
production database instead.

## 5. Test
After signing in, upload a few text-based PDF/DOCX resumes. Check each
candidate's extracted fields and the raw extracted text before trusting the
score.

Candidate profiles also show project and internship sections found in each
resume. Compare the extracted sections with the original resume, especially
when an internship is listed under work experience.
Experience durations are shown separately for internships and work, while
overlapping date ranges are counted only once in the overall experience total.

## Important limitations
- Name, phone, education and experience extraction use simple heuristics and can be wrong.
- Scanned/image-only PDFs need OCR (e.g. Tesseract) which is not included in this starter.
- TF-IDF similarity is a baseline text-overlap measure, not a sophisticated semantic model.
- The score is not a prediction of job performance. It must not automatically reject people.
- Do not score or filter candidates using protected or sensitive traits (such as age, gender, caste, religion, disability, photo or marital status).
- Store resumes securely, limit access, define a retention period, and obtain appropriate permission before processing personal data.
