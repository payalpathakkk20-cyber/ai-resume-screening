import unittest

from category_classifier import CATEGORY_SKILLS, classify_resume


class CategorySkillProfileTests(unittest.TestCase):
    def test_matched_and_missing_skills_come_from_primary_category(self):
        result = classify_resume(
            "Python, Django, React, HTML, CSS and SQL"
        )

        self.assertEqual(
            result["primary_category"],
            "Python Full Stack Developer",
        )
        self.assertEqual(
            result["category_skills"],
            CATEGORY_SKILLS["Python Full Stack Developer"],
        )
        self.assertIn("python", result["matched_skills"])
        self.assertIn("mysql", result["category_missing_skills"])
        self.assertFalse(
            set(result["matched_skills"])
            & set(result["category_missing_skills"])
        )
        self.assertEqual(
            set(result["matched_skills"])
            | set(result["category_missing_skills"]),
            set(result["category_skills"]),
        )

    def test_other_category_has_no_defined_skill_profile(self):
        result = classify_resume("Communication and teamwork")

        self.assertEqual(result["primary_category"], "Other IT Profiles")
        self.assertEqual(result["category_skills"], [])
        self.assertEqual(result["category_missing_skills"], [])


if __name__ == "__main__":
    unittest.main()
