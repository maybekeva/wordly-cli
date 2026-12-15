"""Консольная игра Wordly (аналог Wordle) на русском языке."""

from pathlib import Path
import random


MAX_ATTEMPTS = 5
RUSSIAN_LETTERS = set("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ")
DEFAULT_WORDS_PATH = Path(__file__).with_name("words.txt")


def normalize_input(raw):
    """Убирает пробелы по краям и приводит буквы к верхнему регистру."""
    return raw.strip().upper()


def validate_guess(normalized):
    """Проверяет, что ввод — ровно 5 русских букв."""
    return len(normalized) == 5 and all(ch in RUSSIAN_LETTERS for ch in normalized)


def check_guess(secret, guess):
    """Возвращает статусы букв попытки: exact, present или absent."""
    secret = normalize_input(secret)
    guess = normalize_input(guess)

    statuses = ["absent"] * len(guess)
    remaining = list(secret)

    # Первый проход: точные совпадения и вычитание этих букв из секрета.
    for i in range(min(len(secret), len(guess))):
        if guess[i] == secret[i]:
            statuses[i] = "exact"
            remaining[i] = None

    # Второй проход: оставшиеся буквы ищутся среди неиспользованных букв секрета.
    for i, ch in enumerate(guess):
        if statuses[i] == "exact":
            continue
        if ch in remaining:
            statuses[i] = "present"
            remaining[remaining.index(ch)] = None

    return statuses


def format_hint(guess, statuses):
    """Форматирует подсказку: [Б] — exact, (Б) — present, .Б. — absent."""
    if len(guess) != len(statuses):
        raise ValueError("Количество букв и статусов не совпадает.")

    parts = []
    for ch, status in zip(guess, statuses):
        if status == "exact":
            parts.append(f"[{ch}]")
        elif status == "present":
            parts.append(f"({ch})")
        elif status == "absent":
            parts.append(f".{ch}.")
        else:
            raise ValueError(f"Неизвестный статус: {status}")
    return " ".join(parts)


def load_words(path=DEFAULT_WORDS_PATH):
    """Загружает и проверяет список слов из файла в UTF-8."""
    try:
        with open(path, encoding="utf-8") as file:
            lines = file.readlines()
    except FileNotFoundError as error:
        raise FileNotFoundError(f"Файл со словами не найден: {path}") from error

    words = []
    for line in lines:
        word = normalize_input(line)
        if not word:
            continue
        if not validate_guess(word):
            raise ValueError(f"Некорректное слово в файле {path}: {word}")
        words.append(word)

    if not words:
        raise ValueError(f"Файл со словами пуст: {path}")
    return words


def choose_word(words):
    """Случайно выбирает слово из списка."""
    if not words:
        raise ValueError("Список слов пуст.")
    return random.choice(words)


def play_round(secret, read_input=input, write_output=print):
    """Проводит один раунд из 5 попыток. Возвращает win, lose или exit."""
    attempts = 0

    while attempts < MAX_ATTEMPTS:
        raw = read_input("Введите слово из 5 букв (или «выход» для выхода): ")
        guess = normalize_input(raw)

        if guess == "ВЫХОД":
            write_output("Игра завершена.")
            return "exit"

        if not validate_guess(guess):
            write_output("Ошибка: введите ровно 5 русских букв.")
            continue

        attempts += 1
        statuses = check_guess(secret, guess)
        write_output(format_hint(guess, statuses))

        if guess == secret:
            write_output(f"Победа! Слово угадано за {attempts} попыток.")
            return "win"
    else:
        write_output(f"Поражение. Загаданное слово: {secret}.")
        return "lose"


def main():
    """Запускает игру в терминале."""
    words = load_words()
    secret = choose_word(words)

    while True:
        result = play_round(secret)
        if result == "exit":
            return

        while True:
            answer = normalize_input(
                input("Сыграть ещё раз? (да/нет): ")
            )
            if answer == "ДА":
                secret = choose_word(words)
                break
            if answer == "НЕТ":
                print("До свидания!")
                return
            print("Пожалуйста, введите «да» или «нет».")


if __name__ == "__main__":
    main()
