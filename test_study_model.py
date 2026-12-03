import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from models.study_model import StudyModel


class StudyModelValidationTests(unittest.TestCase):
    def test_title_is_trimmed_and_length_checked(self) -> None:
        self.assertEqual(
            StudyModel._required_text("  Ler capítulo  ", "O título", 3, 100),
            "Ler capítulo",
        )
        with self.assertRaisesRegex(ValueError, "entre 3 e 100"):
            StudyModel._required_text("  ab ", "O título", 3, 100)

    def test_due_date_must_be_a_real_iso_date(self) -> None:
        self.assertEqual(StudyModel._validate_due_date("2026-12-31"), "2026-12-31")
        self.assertIsNone(StudyModel._validate_due_date("  "))
        with self.assertRaisesRegex(ValueError, "AAAA-MM-DD"):
            StudyModel._validate_due_date("2026-02-30")
        with self.assertRaisesRegex(ValueError, "AAAA-MM-DD"):
            StudyModel._validate_due_date("20261231")

    def test_status_is_restricted_to_supported_values(self) -> None:
        self.assertEqual(StudyModel._validate_status("Pendente"), "Pendente")
        with self.assertRaisesRegex(ValueError, "status válido"):
            StudyModel._validate_status("Outra coisa")

    def test_ids_must_be_uuid_values(self) -> None:
        self.assertEqual(
            StudyModel._validate_id(
                "123e4567-e89b-12d3-a456-426614174000", "Matéria"
            ),
            "123e4567-e89b-12d3-a456-426614174000",
        )
        with self.assertRaisesRegex(ValueError, "inválida"):
            StudyModel._validate_id("not-an-id", "Matéria")

    def test_first_login_creates_profile_when_maybe_single_returns_none(self) -> None:
        user_id = "123e4567-e89b-12d3-a456-426614174000"
        profile = {
            "id": "223e4567-e89b-12d3-a456-426614174000",
            "user_id": user_id,
            "nome": "aluna",
        }
        client = Mock()
        table = client.table.return_value
        table.select.return_value.eq.return_value.maybe_single.return_value.execute.return_value = None
        table.select.return_value.eq.return_value.single.return_value.execute.return_value = (
            SimpleNamespace(data=profile)
        )
        model = StudyModel(client)

        result = model.get_or_create_profile(user_id, "aluna@instituicao.edu.br")

        self.assertEqual(result, profile)
        table.insert.assert_called_once_with(
            {"user_id": user_id, "nome": "aluna"}
        )


if __name__ == "__main__":
    unittest.main()
