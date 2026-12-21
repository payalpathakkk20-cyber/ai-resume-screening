import unittest
from unittest.mock import patch

from modules.resume_parser import (
    extract_academic_scores,
    has_academic_score_in_range,
    parse_resume,
)


class AcademicScoreTests(unittest.TestCase):
    def test_extracts_percentage_and_ten_point_cgpa(self):
        scores = extract_academic_scores(
            "B.Tech CGPA: 8.4/10\n"
            "Class XII Percentage: 76.5%\n"
            "B.Sc: 82%\n"
            "Percentage: 84"
        )

        self.assertEqual(
            scores,
            [
                {"kind": "cgpa", "value": 8.4, "level": "bachelor"},
                {"kind": "percentage", "value": 76.5, "level": "hsc"},
                {"kind": "percentage", "value": 82.0, "level": "bachelor"},
                {"kind": "percentage", "value": 84.0},
            ],
        )

    def test_ignores_nonacademic_percentages_and_non_ten_point_gpa(self):
        scores = extract_academic_scores(
            "Reduced processing time by 25%.\n"
            "GPA: 3.8/4\n"
            "Class 10: 91%"
        )

        self.assertEqual(
            scores,
            [{"kind": "percentage", "value": 91.0, "level": "ssc"}],
        )

    def test_parse_resume_includes_detected_academic_scores(self):
        with patch(
            "modules.resume_parser.extract_text",
            return_value="B.Tech CGPA: 8.2/10"
        ):
            candidate = parse_resume(None)

        self.assertEqual(
            candidate["academic_scores"],
            [{"kind": "cgpa", "value": 8.2, "level": "bachelor"}],
        )

    def test_extracts_bachelors_cgpa_formats(self):
        samples = [
            "Bachelor of Engineering\nCGPA: 8.41/10",
            "Bachelor of Engineering | 8.41/10 CGPA",
            "Bachelor degree: 8.41 CGPA",
            "B.E.\n8.41 CGPA",
            "B.Tech CGPA (out of 10): 8.41",
            "Bachelor of Technology\nCGPA\n8.41",
        ]

        for resume_text in samples:
            with self.subTest(resume_text=resume_text):
                self.assertEqual(
                    extract_academic_scores(resume_text),
                    [{"kind": "cgpa", "value": 8.41, "level": "bachelor"}],
                )

    def test_bachelor_cgpa_filter_does_not_use_school_cgpa_when_bachelor_score_exists(self):
        scores = extract_academic_scores(
            "Class 12 CGPA: 9.3/10\n"
            "Bachelor of Engineering\n"
            "CGPA: 7.8/10"
        )

        self.assertTrue(
            has_academic_score_in_range(
                scores, "cgpa", 7, 8, level="bachelor"
            )
        )
        self.assertFalse(
            has_academic_score_in_range(
                scores, "cgpa", 9, 10, upper_inclusive=True, level="bachelor"
            )
        )

    def test_cgpa_scores_keep_their_education_level_and_ignore_class_number(self):
        scores = extract_academic_scores(
            "Bachelor of Engineering\n"
            "CGPA: 7.27/10\n"
            "Class 12 CGPA: 8/10\n"
            "Class 10 CGPA: 9/10"
        )

        self.assertEqual(
            scores,
            [
                {"kind": "cgpa", "value": 7.27, "level": "bachelor"},
                {"kind": "cgpa", "value": 8.0, "level": "hsc"},
                {"kind": "cgpa", "value": 9.0, "level": "ssc"},
            ],
        )

    def test_bachelor_cgpa_filter_does_not_match_a_school_cgpa(self):
        scores = extract_academic_scores(
            "Bachelor of Engineering\n"
            "CGPA: 7.27/10\n"
            "Class 12 CGPA: 8/10"
        )

        self.assertTrue(
            has_academic_score_in_range(
                scores, "cgpa", 7, 8, level="bachelor"
            )
        )
        self.assertFalse(
            has_academic_score_in_range(
                scores, "cgpa", 8, 9, level="bachelor"
            )
        )

    def test_detects_be_hsc_and_ssc_marks_on_separate_lines(self):
        scores = extract_academic_scores(
            "B.E.\n"
            "CGPA: 8.04/10\n"
            "HSC\n"
            "81.83%\n"
            "SSC\n"
            "71%"
        )

        self.assertEqual(
            scores,
            [
                {"kind": "cgpa", "value": 8.04, "level": "bachelor"},
                {"kind": "percentage", "value": 81.83, "level": "hsc"},
                {"kind": "percentage", "value": 71.0, "level": "ssc"},
            ],
        )
        self.assertTrue(
            has_academic_score_in_range(
                scores, "cgpa", 8, 9, level="bachelor"
            )
        )

    def test_be_filter_does_not_match_hsc_or_ssc_cgpa(self):
        scores = extract_academic_scores(
            "HSC CGPA: 8.8/10\n"
            "SSC CGPA: 9.2/10"
        )

        self.assertFalse(
            has_academic_score_in_range(
                scores, "cgpa", 8, 9, level="bachelor"
            )
        )

    def test_score_range_boundaries_are_consistent(self):
        scores = [
            {"kind": "percentage", "value": 70.0},
            {"kind": "cgpa", "value": 8.0},
        ]

        self.assertTrue(
            has_academic_score_in_range(scores, "percentage", 70, 80)
        )
        self.assertFalse(
            has_academic_score_in_range(scores, "percentage", 60, 70)
        )
        self.assertTrue(
            has_academic_score_in_range(
                scores, "cgpa", 8, 9, upper_inclusive=False
            )
        )
        self.assertFalse(
            has_academic_score_in_range(scores, "cgpa", 9, 10)
        )
        self.assertTrue(
            has_academic_score_in_range(
                [{"kind": "percentage", "value": 100.0}],
                "percentage",
                90,
                100,
                upper_inclusive=True
            )
        )
        self.assertFalse(
            has_academic_score_in_range(
                [{"kind": "percentage", "value": 60.0}],
                "percentage",
                60,
                lower_exclusive=True
            )
        )


if __name__ == "__main__":
    unittest.main()
