import unittest

from modules.resume_parser import extract_project_and_internship_sections


class ResumeDetailSectionTests(unittest.TestCase):
    def test_extracts_projects_and_internships_until_next_section(self):
        sections = extract_project_and_internship_sections(
            "PROJECTS\n"
            "Candidate Tracker\n"
            "- Built a resume search dashboard.\n"
            "INTERNSHIPS:\n"
            "Data Analyst Intern, Acme\n"
            "- Prepared weekly reports.\n"
            "EDUCATION\n"
            "B.Tech"
        )

        self.assertEqual(
            sections["projects"],
            ["Candidate Tracker\n- Built a resume search dashboard."],
        )
        self.assertEqual(
            sections["internships"],
            ["Data Analyst Intern, Acme\n- Prepared weekly reports."],
        )
        self.assertEqual(sections["experience_with_internship"], [])

    def test_includes_internship_mentioned_under_work_experience(self):
        sections = extract_project_and_internship_sections(
            "WORK EXPERIENCE\n"
            "Software Engineering Intern, Acme\n"
            "- Built an internal reporting tool.\n"
            "EDUCATION\n"
            "B.Tech"
        )

        self.assertEqual(
            sections["experience_with_internship"],
            [
                "Software Engineering Intern, Acme\n"
                "- Built an internal reporting tool."
            ],
        )

    def test_extracts_content_on_the_same_line_as_section_heading(self):
        sections = extract_project_and_internship_sections(
            "PROJECTS: Portfolio Website - Built with Django\n"
            "CERTIFICATIONS\n"
            "Python"
        )

        self.assertEqual(
            sections["projects"],
            ["Portfolio Website - Built with Django"],
        )

    def test_returns_empty_sections_when_not_detected(self):
        self.assertEqual(
            extract_project_and_internship_sections(
                "A resume with no project or internship headings."
            ),
            {
                "projects": [],
                "internships": [],
                "experience_with_internship": [],
            },
        )


if __name__ == "__main__":
    unittest.main()
