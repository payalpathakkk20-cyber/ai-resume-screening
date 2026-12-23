import unittest
from unittest.mock import patch

from modules.resume_parser import (
    extract_experience_breakdown,
    extract_experience_months,
    parse_resume,
)


class ExperienceExtractionTests(unittest.TestCase):
    def test_counts_work_and_internship_durations_separately(self):
        breakdown = extract_experience_breakdown(
            "Work Experience\n"
            "Software Engineer: 1 year 2 months experience\n"
            "Internship: 6 months"
        )

        self.assertEqual(breakdown["work_experience_months"], 14)
        self.assertEqual(breakdown["internship_experience_months"], 6)
        self.assertEqual(breakdown["experience_months"], 20)

    def test_counts_month_name_date_ranges_under_each_section(self):
        breakdown = extract_experience_breakdown(
            "Work Experience\n"
            "Software Engineer\n"
            "Jan 2021 - Dec 2021\n"
            "Internships\n"
            "Data Analyst Intern\n"
            "Jun 2023 - Aug 2023"
        )

        self.assertEqual(breakdown["work_experience_months"], 12)
        self.assertEqual(breakdown["internship_experience_months"], 3)
        self.assertEqual(breakdown["experience_months"], 15)

    def test_does_not_double_count_overlapping_ranges(self):
        breakdown = extract_experience_breakdown(
            "Work Experience\n"
            "Engineer, Jan 2021 - Dec 2021\n"
            "Consultant, Jun 2021 - Jun 2022"
        )

        self.assertEqual(breakdown["work_experience_months"], 18)
        self.assertEqual(breakdown["experience_months"], 18)

    def test_does_not_double_count_overlapping_internship_and_work_months(self):
        breakdown = extract_experience_breakdown(
            "Work Experience\n"
            "Engineer, Jan 2022 - Dec 2022\n"
            "Internships\n"
            "Data Intern, Jun 2022 - Dec 2022"
        )

        self.assertEqual(breakdown["work_experience_months"], 12)
        self.assertEqual(breakdown["internship_experience_months"], 7)
        self.assertEqual(breakdown["experience_months"], 12)

    def test_counts_numeric_month_ranges(self):
        breakdown = extract_experience_breakdown(
            "Internships\n"
            "Data Intern\n"
            "01/2022 - 03/2022"
        )

        self.assertEqual(breakdown["internship_experience_months"], 3)

    def test_counts_plus_years_to_present_as_one_work_duration(self):
        breakdown = extract_experience_breakdown(
            "PROFESSIONAL SUMMARY\n"
            "IT Trainer with 3+ years of experience delivering training.\n"
            "PROFESSIONAL EXPERIENCE\n"
            "IT Trainer - Seed Infotech, Pune 3+ Years – Present\n"
            "Deliver software testing and programming training."
        )

        self.assertEqual(breakdown["work_experience_months"], 36)
        self.assertEqual(breakdown["internship_experience_months"], 0)
        self.assertEqual(breakdown["experience_months"], 36)
        self.assertTrue(breakdown["work_experience_is_minimum"])

    def test_keeps_legacy_duration_formats_and_returns_total(self):
        cases = {
            "1 month experience": (1, 0, 1),
            "6 months internship": (0, 6, 6),
            "Experience: 1 month": (1, 0, 1),
            "1 year 3 months experience": (15, 0, 15),
            "2.5 years experience": (30, 0, 30),
            "2 years exp": (24, 0, 24),
            "Work Experience: Jan 2025 - Feb 2025": (2, 0, 2),
        }

        for resume_text, expected in cases.items():
            with self.subTest(resume_text=resume_text):
                breakdown = extract_experience_breakdown(resume_text)
                self.assertEqual(
                    (
                        breakdown["work_experience_months"],
                        breakdown["internship_experience_months"],
                        extract_experience_months(resume_text),
                    ),
                    expected,
                )

    def test_parse_resume_includes_internship_and_work_months(self):
        with patch(
            "modules.resume_parser.extract_text",
            return_value=(
                "Candidate Name\n"
                "Work Experience\n"
                "1 year experience\n"
                "Internship\n"
                "6 months internship"
            ),
        ):
            candidate = parse_resume(None)

        self.assertEqual(candidate["work_experience_months"], 12)
        self.assertEqual(candidate["internship_experience_months"], 6)
        self.assertEqual(candidate["experience_months"], 18)
        self.assertEqual(candidate["experience_years"], 1.5)
        self.assertFalse(candidate["work_experience_is_minimum"])

    def test_does_not_count_project_dates_as_work_experience(self):
        breakdown = extract_experience_breakdown(
            "Projects\n"
            "Built a scheduling app from Jan 2020 - Dec 2022\n"
            "Skills\n"
            "Python"
        )

        self.assertEqual(breakdown["work_experience_months"], 0)
        self.assertEqual(breakdown["internship_experience_months"], 0)
        self.assertEqual(breakdown["experience_months"], 0)


if __name__ == "__main__":
    unittest.main()
