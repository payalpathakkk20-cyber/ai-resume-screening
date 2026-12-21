import unittest

from modules.scoring import matches_job_description, score_candidate


class JobDescriptionFilterTests(unittest.TestCase):
    def test_only_resumes_with_description_overlap_match(self):
        matching_candidate = score_candidate(
            {
                "resume_text": "Python developer with Django experience",
            },
            required_skills=["Python", "Django"],
            job_description="Python and Django developer",
            minimum_experience=0,
        )
        unrelated_candidate = score_candidate(
            {
                "resume_text": "Gardening and landscape design",
                "skills": [],
            },
            required_skills=["Python", "Django"],
            job_description="Python and Django developer",
            minimum_experience=0,
        )

        self.assertTrue(
            matches_job_description(
                matching_candidate,
                "Python and Django developer",
                ["Python", "Django"],
            )
        )
        self.assertFalse(
            matches_job_description(
                unrelated_candidate,
                "Python and Django developer",
                ["Python", "Django"],
            )
        )

    def test_empty_description_does_not_filter_resumes(self):
        self.assertTrue(matches_job_description({}, "", []))

    def test_required_skills_filter_even_without_role_description(self):
        matching_candidate = {"matched_skills": ["python"]}
        unrelated_candidate = {"matched_skills": []}

        self.assertTrue(
            matches_job_description(
                matching_candidate,
                "",
                ["Python"],
            )
        )
        self.assertFalse(
            matches_job_description(
                unrelated_candidate,
                "",
                ["Python"],
            )
        )


if __name__ == "__main__":
    unittest.main()
