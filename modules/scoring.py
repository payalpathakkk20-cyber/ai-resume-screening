import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from category_classifier import has_skill, normalize_text

def score_candidate(candidate, required_skills, job_description, minimum_experience):
    candidate_skills = {s.lower() for s in candidate.get("skills", [])}
    required = {s.lower() for s in required_skills}
    resume_text = candidate.get("resume_text", "")
    normalized_resume_text = normalize_text(resume_text)

    matched = sorted(
        skill
        for skill in required
        if skill in candidate_skills or has_skill(normalized_resume_text, skill)
    )
    missing = sorted(required - candidate_skills)
    skill_score = (len(matched) / len(required) * 100) if required else 0.0

    years = float(candidate.get("experience_years", 0))
    if minimum_experience <= 0:
        experience_score = 100.0
    else:
        experience_score = min(years / minimum_experience, 1.0) * 100

    # TF-IDF similarity is a lightweight baseline, not a true understanding model.
    try:
        docs = [job_description or " ", resume_text[:30000] or " "]
        matrix = TfidfVectorizer(stop_words="english").fit_transform(docs)
        semantic_score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0] * 100)
    except ValueError:
        semantic_score = 0.0

    # Transparent weights: skills 60%, experience 25%, text similarity 15%.
    total = 0.60 * skill_score + 0.25 * experience_score + 0.15 * semantic_score
    explanation = (
        f"Skills: {skill_score:.1f}/100 (60% weight); "
        f"experience: {experience_score:.1f}/100 (25% weight); "
        f"role text similarity: {semantic_score:.1f}/100 (15% weight). "
        "The result depends on text extraction and the configured skill vocabulary."
    )

    return {
        "matched_skills": matched,
        "missing_skills": missing,
        "skill_score": round(skill_score, 1),
        "experience_score": round(experience_score, 1),
        "semantic_score": round(semantic_score, 1),
        "match_score": round(total, 1),
        "score_explanation": explanation
    }


def matches_job_description(candidate, role_text, required_skills):
    matched_skills = candidate.get("matched_skills", [])
    if required_skills and not matched_skills:
        return False

    if role_text.strip():
        return candidate.get("semantic_score", 0.0) > 0

    return bool(matched_skills) if required_skills else True
