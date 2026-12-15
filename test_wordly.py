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

    def test_handles_mixed_case(self):
        assert wordly.normalize_input("кОшКа") == "КОШКА"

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

    def test_is_case_insensitive(self):
        assert wordly.check_guess("кошка", "КоШкА") == [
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
        assert wordly.format_hint("АЖИКЁ", statuses) == "(А) [Ж] .И. [К] (Ё)"

    def test_formats_all_exact(self):
        statuses = ["exact"] * 5
        assert wordly.format_hint("КОШКА", statuses) == "[К] [О] [Ш] [К] [А]"

    def test_rejects_unknown_status(self):
        with pytest.raises(ValueError):
            wordly.format_hint(
                "КОШКА",
                ["exact", "exact", "exact", "exact", "unknown"],
            )

    def test_rejects_mismatched_lengths(self):
        with pytest.raises(ValueError):
            wordly.format_hint("КОШКА", ["exact", "exact"])


class TestLoadWords:
    def test_loads_utf8_normalizes_and_skips_blank_lines(self, tmp_path):
        path = tmp_path / "words.txt"
        path.write_text("\n кошка \n\n слово\n", encoding="utf-8")

        assert wordly.load_words(path) == ["КОШКА", "СЛОВО"]

    def test_missing_file_has_clear_error(self, tmp_path):
        with pytest.raises(FileNotFoundError, match="не найден"):
            wordly.load_words(tmp_path / "missing.txt")

    def test_empty_file_raises_error(self, tmp_path):
        path = tmp_path / "words.txt"
        path.write_text("\n   \n", encoding="utf-8")

        with pytest.raises(ValueError, match="пуст"):
            wordly.load_words(path)

    @pytest.mark.parametrize(
        "bad_word",
        ["КОТ", "КОШКАЯ", "HELLO", "КОШКА1", "КОШ КА"],
    )
    def test_rejects_invalid_word_in_file(self, tmp_path, bad_word):
        path = tmp_path / "words.txt"
        path.write_text(f"КОШКА\n{bad_word}\n", encoding="utf-8")

        with pytest.raises(ValueError, match="Некорректное слово"):
            wordly.load_words(path)

    def test_choose_word_rejects_empty_list(self):
        with pytest.raises(ValueError, match="пуст"):
            wordly.choose_word([])

    def test_choose_word_returns_word_from_list(self):
        assert wordly.choose_word(["КОШКА"]) == "КОШКА"

    def test_real_words_file_contains_valid_unique_words(self):
        words = wordly.load_words()

        assert len(words) == 54
        assert len(set(words)) == len(words)
        assert all(wordly.validate_guess(word) for word in words)


def run_round(secret, inputs):
    """Запускает play_round с подготовленными ответами и собирает вывод."""
    responses = iter(inputs)
    prompts = []
    output = []

    def read_input(prompt=""):
        prompts.append(prompt)
        return next(responses)

    def write_output(message):
        output.append(message)

    result = wordly.play_round(secret, read_input, write_output)
    return result, output, prompts


class TestPlayRound:
    def test_win_on_first_attempt(self):
        result, output, _ = run_round("КОШКА", ["кошка"])

        assert result == "win"
        assert output[0] == "[К] [О] [Ш] [К] [А]"
        assert "Победа" in output[-1]
        assert "1" in output[-1]

    def test_win_on_fifth_attempt(self):
        result, output, _ = run_round(
            "СЛОВО",
            ["ЛМНПР", "ЛМНПР", "ЛМНПР", "ЛМНПР", "слово"],
        )

        assert result == "win"
        assert "Победа" in output[-1]
        assert "5" in output[-1]

    def test_lose_after_five_attempts(self):
        result, output, prompts = run_round(
            "КОШКА",
            ["ЛМНПР"] * 5,
        )

        assert result == "lose"
        assert len(prompts) == 5
        assert "Поражение" in output[-1]
        assert "КОШКА" in output[-1]

    def test_exit_command_ends_round(self):
        result, output, prompts = run_round("КОШКА", ["  Выход "])

        assert result == "exit"
        assert len(prompts) == 1
        assert output == ["Игра завершена."]

    def test_invalid_input_does_not_spend_attempt(self):
        result, output, prompts = run_round(
            "СЛОВО",
            [
                "ЛМНПР",
                "12345",
                "КОТ",
                "ЛМНПР",
                "ЛМНПР",
                "  лмнпр  ",
                "слово",
            ],
        )

        assert result == "win"
        assert len(prompts) == 7
        assert sum("Ошибка" in line for line in output) == 2
        assert "5" in output[-1]


class TestMain:
    def test_replay_offers_round_again_and_stops_on_no(
        self,
        monkeypatch,
        capsys,
    ):
        monkeypatch.setattr(wordly, "load_words", lambda: ["КОШКА", "СЛОВО"])
        picks = iter(["КОШКА", "СЛОВО"])
        monkeypatch.setattr(wordly, "choose_word", lambda words: next(picks))

        rounds = iter(["win", "lose"])
        played_secrets = []

        def fake_play_round(secret):
            played_secrets.append(secret)
            return next(rounds)

        monkeypatch.setattr(wordly, "play_round", fake_play_round)

        answers = iter(["не знаю", "ДА", "нет"])
        monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))

        wordly.main()
        output = capsys.readouterr().out

        assert played_secrets == ["КОШКА", "СЛОВО"]
        assert "Пожалуйста, введите «да» или «нет»" in output
        assert "До свидания!" in output

    def test_exit_does_not_offer_replay(self, monkeypatch, capsys):
        monkeypatch.setattr(wordly, "load_words", lambda: ["КОШКА"])
        monkeypatch.setattr(wordly, "choose_word", lambda words: "КОШКА")
        monkeypatch.setattr(wordly, "play_round", lambda secret: "exit")

        def unexpected_input(prompt=""):
            raise AssertionError("input не должен вызываться после выхода")

        monkeypatch.setattr("builtins.input", unexpected_input)

        wordly.main()

        assert capsys.readouterr().out == ""
