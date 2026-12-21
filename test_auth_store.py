import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from auth_store import authenticate_user, create_account


class AuthStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "users.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_account_can_sign_in_and_password_is_not_stored_as_plaintext(self):
        account = create_account(
            "  PERSON@example.com ",
            "  Example Person ",
            "a-secure-password",
            self.database_path,
        )

        self.assertEqual(account["email"], "person@example.com")
        self.assertEqual(
            authenticate_user(
                "PERSON@example.com",
                "a-secure-password",
                self.database_path,
            ),
            {"email": "person@example.com", "full_name": "Example Person"},
        )
        self.assertIsNone(
            authenticate_user(
                "person@example.com",
                "wrong-password",
                self.database_path,
            )
        )

        with closing(sqlite3.connect(self.database_path)) as connection:
            stored_hash = connection.execute(
                "SELECT password_hash FROM users"
            ).fetchone()[0]
        self.assertNotEqual(stored_hash, b"a-secure-password")

    def test_duplicate_email_is_rejected_case_insensitively(self):
        create_account("person@example.com", "Person", "a-secure-password", self.database_path)

        with self.assertRaisesRegex(ValueError, "already exists"):
            create_account(
                "PERSON@example.com",
                "Another Person",
                "another-secure-password",
                self.database_path,
            )

    def test_invalid_email_and_short_password_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid email"):
            create_account("not-an-email", "Person", "a-secure-password", self.database_path)

        with self.assertRaisesRegex(ValueError, "at least 8"):
            create_account("person@example.com", "Person", "short", self.database_path)


if __name__ == "__main__":
    unittest.main()
