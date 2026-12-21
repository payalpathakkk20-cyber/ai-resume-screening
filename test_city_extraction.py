import unittest
from unittest.mock import patch

from modules.resume_parser import extract_city, parse_resume


class CityExtractionTests(unittest.TestCase):
    def test_extracts_city_and_normalizes_case(self):
        self.assertEqual(
            extract_city("Name: Candidate\nCity: pune, Maharashtra"),
            "Pune",
        )

    def test_prefers_explicit_city_over_location_and_address(self):
        resume_text = (
            "Location: Bengaluru, Karnataka\n"
            "Address: 221B MG Road, Pune, Maharashtra\n"
            "City: New Delhi, India"
        )

        self.assertEqual(extract_city(resume_text), "New Delhi")

    def test_extracts_city_from_location_or_address(self):
        self.assertEqual(
            extract_city("Current Location: Hyderabad, India"),
            "Hyderabad",
        )
        self.assertEqual(
            extract_city("Address: 221B MG Road, Pune, Maharashtra, India"),
            "Pune",
        )

    def test_extracts_city_from_unlabeled_indian_address_and_pin_code(self):
        self.assertEqual(
            extract_city("221B MG Road, Pune, Maharashtra - 411001"),
            "Pune",
        )
        self.assertEqual(
            extract_city("Near Central Mall, Nagpur 440001"),
            "Nagpur",
        )

    def test_extracts_city_from_multiline_address(self):
        self.assertEqual(
            extract_city(
                "Candidate\n"
                "Permanent Address:\n"
                "221B MG Road\n"
                "Pune, Maharashtra\n"
                "India 411001"
            ),
            "Pune",
        )

    def test_does_not_split_city_names_that_contain_a_state_name(self):
        self.assertEqual(
            extract_city("Address: New Delhi, Delhi 110001"),
            "New Delhi",
        )

    def test_does_not_treat_remote_as_a_city(self):
        self.assertEqual(extract_city("Location: Remote"), "")
        self.assertEqual(extract_city("No location field in this resume"), "")

    def test_rejects_resume_content_and_skills_as_city_values(self):
        invalid_values = (
            "Location: track record",
            "Location: Scikit-learn",
            "Location: AI/ML Engineer",
            "Location: Model Evaluation",
            "Location: Tracking Experiments In",
            "Location: And Deploying",
            "Location: Achieving",
            "Location: For",
            "Location: and use Apache Tomcat",
            "Address: Scikit-learn, Maharashtra",
        )

        for value in invalid_values:
            with self.subTest(value=value):
                self.assertEqual(extract_city(value), "")

    def test_extracts_a_known_city_from_a_noisy_contact_line(self):
        self.assertEqual(
            extract_city("Location: +91 7709162402 \u25c6 Pune"),
            "Pune",
        )
        self.assertEqual(extract_city("Location: * Pune"), "Pune")

    def test_parse_resume_includes_detected_city(self):
        with patch(
            "modules.resume_parser.extract_text",
            return_value="Candidate Name\nCity: Mumbai"
        ):
            candidate = parse_resume(None)

        self.assertEqual(candidate["city"], "Mumbai")


if __name__ == "__main__":
    unittest.main()
