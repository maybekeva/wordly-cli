"""Тесты игровой логики Wordly CLI.

Ожидаемые чистые функции в будущем модуле wordly.py:
- normalize_input(raw) -> str
- validate_guess(normalized) -> bool
- check_guess(secret, guess) -> list[str] со статусами exact/present/absent
- format_hint(guess, statuses) -> str
"""

import pytest

import wordly


class TestNormalizeInput:
    def test_strips_edges_and_uppercases(self):
        assert wordly.normalize_input("  кошка \n") == "КОШКА"

    def test_does_not_replace_yo_with_e(self):
        assert wordly.normalize_input("ёжик") == "ЁЖИК"

    def test_keeps_e_and_yo_distinct(self):
        assert wordly.normalize_input("еж") != wordly.normalize_input("ёж")


class TestValidateGuess:
    @pytest.mark.parametrize(
        "guess",
        [
            "КОШКА",
            "ЁЖИКИ",
            "АБВГД",
            "ЯЮЬЙЪ",
        ],
    )
    def test_accepts_five_cyrillic_letters(self, guess):
        assert wordly.validate_guess(guess) is True

    @pytest.mark.parametrize(
        "guess",
        [
            "",
            "КОШК",
            "КОШКАЯ",
            "КОШ КА",
            " КОШКА ",
            "КОШКА!",
            "КОШКА1",
            "KOSHKA",
            "КОШKА",
        ],
    )
    def test_rejects_invalid_input(self, guess):
        assert wordly.validate_guess(guess) is False

    def test_trimmed_input_becomes_valid_after_normalization(self):
        normalized = wordly.normalize_input("  кошка  ")
        assert wordly.validate_guess(normalized) is True


class TestCheckGuess:
    def test_all_exact(self):
        assert wordly.check_guess("КОШКА", "КОШКА") == [
            "exact",
            "exact",
            "exact",
            "exact",
            "exact",
        ]

    def test_all_absent(self):
        assert wordly.check_guess("КОШКА", "ЛМНПР") == [
            "absent",
            "absent",
            "absent",
            "absent",
            "absent",
        ]

    def test_present_letters_on_wrong_positions(self):
        assert wordly.check_guess("КОШКА", "ОШКАК") == [
            "present",
            "present",
            "present",
            "present",
            "present",
        ]

    def test_duplicate_letters_example_from_spec(self):
        # Секрет КОШКА, попытка КАССА -> [К] .А. .С. .С. [А]
        # Точные совпадения учитываются в первую очередь.
        assert wordly.check_guess("КОШКА", "КАССА") == [
            "exact",
            "absent",
            "absent",
            "absent",
            "exact",
        ]

    def test_extra_duplicate_guess_letters_are_absent(self):
        # В секрете две К, в попытке пять К: две точные, остальные лишние.
        assert wordly.check_guess("КОШКА", "ККККК") == [
            "exact",
            "absent",
            "absent",
            "exact",
            "absent",
        ]

    def test_duplicate_present_letter_is_consumed_once(self):
        assert wordly.check_guess("АБВГД", "ААААА") == [
            "exact",
            "absent",
            "absent",
            "absent",
            "absent",
        ]

    def test_yo_and_e_are_different_letters(self):
        assert wordly.check_guess("ЁЖИКА", "ЕЖИКА") == [
            "absent",
            "exact",
            "exact",
            "exact",
            "exact",
        ]

    def test_yo_present_when_not_on_its_position(self):
        assert wordly.check_guess("ЁЖИКА", "АЖИКЁ") == [
            "present",
            "exact",
            "exact",
            "exact",
            "present",
        ]


class TestFormatHint:
    def test_formats_exact_present_absent(self):
        statuses = ["exact", "absent", "absent", "absent", "exact"]
        assert wordly.format_hint("КАССА", statuses) == "[К] .А. .С. .С. [А]"

    def test_formats_present_letters_in_parentheses(self):
        statuses = ["present", "exact", "absent", "exact", "present"]
        assert wordly.format_hint("АЖИКЁ", statuses) == "(А)[Ж].И.[К](Ё)"

    def test_formats_all_exact(self):
        statuses = ["exact"] * 5
        assert wordly.format_hint("КОШКА", statuses) == "[К][О][Ш][К][А]"
