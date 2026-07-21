"""
core.py — Логика генерации и проверки паролей Passvex.
Только стандартная библиотека.
"""

import string
import secrets
import math
import re
from dataclasses import dataclass, field
from typing import List, Tuple


# ─── Константы ────────────────────────────────────────────────────────────────

GUESSES_PER_SECOND = 10_000_000_000  # 10 млрд (современный GPU-кластер)

SPECIAL_CHARS = "!@#$%^&*()_+-=[]{}|;:',.<>?/~`"

RATINGS = {
    0: ("Слабый", "#e74c3c"),
    1: ("Средний", "#f39c12"),
    2: ("Сильный", "#27ae60"),
    3: ("Очень сильный", "#2ecc71"),
}


# ─── Структуры данных ─────────────────────────────────────────────────────────

@dataclass
class GenerationOptions:
    length: int = 16
    use_digits: bool = True
    use_special: bool = True
    use_uppercase: bool = True
    use_lowercase: bool = True


@dataclass
class StrengthResult:
    entropy: float = 0.0
    rating_index: int = 0
    rating_label: str = "Слабый"
    rating_color: str = "#e74c3c"
    brute_force_time: str = "мгновенно"
    recommendations: List[str] = field(default_factory=list)
    charset_size: int = 0
    bar_fraction: float = 0.0  # 0.0 .. 1.0 для анимации полосы


# ─── Генерация пароля ─────────────────────────────────────────────────────────

def generate_password(options: GenerationOptions) -> str:
    """Генерирует криптографически стойкий пароль."""
    charset = ""

    if options.use_lowercase:
        charset += string.ascii_lowercase
    if options.use_uppercase:
        charset += string.ascii_uppercase
    if options.use_digits:
        charset += string.digits
    if options.use_special:
        charset += SPECIAL_CHARS

    if not charset:
        raise ValueError("Выберите хотя бы один набор символов.")

    length = max(1, min(options.length, 128))

    # Гарантируем наличие хотя бы одного символа из каждого выбранного набора
    required = []
    pools = []
    if options.use_lowercase:
        pools.append(string.ascii_lowercase)
    if options.use_uppercase:
        pools.append(string.ascii_uppercase)
    if options.use_digits:
        pools.append(string.digits)
    if options.use_special:
        pools.append(SPECIAL_CHARS)

    for pool in pools:
        required.append(secrets.choice(pool))

    remaining_length = length - len(required)
    if remaining_length < 0:
        # Длина слишком мала — просто берём случайные из charset
        password_chars = [secrets.choice(charset) for _ in range(length)]
    else:
        rest = [secrets.choice(charset) for _ in range(remaining_length)]
        password_chars = required + rest

    # Перемешиваем (Fisher-Yates через secrets)
    for i in range(len(password_chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        password_chars[i], password_chars[j] = password_chars[j], password_chars[i]

    return "".join(password_chars)


# ─── Проверка пароля ──────────────────────────────────────────────────────────

def check_password(password: str) -> StrengthResult:
    """Оценивает силу пароля, считает энтропию и время перебора."""
    result = StrengthResult()

    if not password:
        result.recommendations = ["Введите пароль для проверки."]
        return result

    # Определяем размер алфавита
    charset_size = 0
    has_lower = bool(re.search(r"[a-z]", password))
    has_upper = bool(re.search(r"[A-Z]", password))
    has_digit = bool(re.search(r"\d", password))
    has_special = bool(re.search(r"[^a-zA-Z0-9]", password))

    if has_lower:
        charset_size += 26
    if has_upper:
        charset_size += 26
    if has_digit:
        charset_size += 10
    if has_special:
        charset_size += 32  # типичный набор спецсимволов

    charset_size = max(charset_size, 1)
    result.charset_size = charset_size

    # Энтропия
    length = len(password)
    entropy = math.log2(charset_size) * length
    result.entropy = round(entropy, 1)

    # Время перебора
    combinations = 2 ** entropy
    seconds = combinations / GUESSES_PER_SECOND
    result.brute_force_time = _format_time(seconds)

    # Штрафы за паттерны
    penalty = 0.0
    recommendations: List[str] = []

    if length < 8:
        penalty += 15
        recommendations.append("Увеличьте длину до 12+ символов.")
    elif length < 12:
        penalty += 5
        recommendations.append("Желательно 16+ символов для максимальной стойкости.")

    if not has_upper:
        penalty += 5
        recommendations.append("Добавьте заглавные буквы (A-Z).")
    if not has_lower:
        penalty += 5
        recommendations.append("Добавьте строчные буквы (a-z).")
    if not has_digit:
        penalty += 5
        recommendations.append("Добавьте цифры (0-9).")
    if not has_special:
        penalty += 8
        recommendations.append("Добавьте спецсимволы (!@#$%...).")

    # Повторяющиеся символы
    if re.search(r"(.)\1{2,}", password):
        penalty += 10
        recommendations.append("Избегайте повторяющихся символов (aaa, 111).")

    # Последовательности
    if _has_sequence(password):
        penalty += 10
        recommendations.append("Избегайте последовательностей (abc, 123).")

    # Словарные слова (простая эвристика)
    if _has_common_pattern(password):
        penalty += 15
        recommendations.append("Избегайте распространённых слов и паттернов.")

    if not recommendations:
        recommendations.append("Отличный пароль! Продолжайте в том же духе.")

    # Итоговая оценка
    effective_entropy = max(0, entropy - penalty)
    result.recommendations = recommendations

    if effective_entropy < 40:
        result.rating_index = 0
    elif effective_entropy < 60:
        result.rating_index = 1
    elif effective_entropy < 80:
        result.rating_index = 2
    else:
        result.rating_index = 3

    label, color = RATINGS[result.rating_index]
    result.rating_label = label
    result.rating_color = color
    result.bar_fraction = min(1.0, effective_entropy / 100.0)

    return result


# ─── Вспомогательные функции ──────────────────────────────────────────────────

def _format_time(seconds: float) -> str:
    """Форматирует секунды в человекочитаемую строку."""
    if seconds < 1:
        return "мгновенно"
    if seconds < 60:
        return f"{seconds:.1f} сек."
    minutes = seconds / 60
    if minutes < 60:
        return f"{minutes:.1f} мин."
    hours = minutes / 60
    if hours < 24:
        return f"{hours:.1f} ч."
    days = hours / 24
    if days < 365:
        return f"{days:.0f} дней"
    years = days / 365
    if years < 1_000:
        return f"{years:.0f} лет"
    if years < 1_000_000:
        return f"{years / 1000:.0f} тыс. лет"
    if years < 1_000_000_000:
        return f"{years / 1_000_000:.0f} млн лет"
    if years < 1e12:
        return f"{years / 1_000_000_000:.0f} млрд лет"
    return f"{years:.2e} лет"


def _has_sequence(password: str) -> bool:
    """Обнаруживает последовательности из 4+ символов."""
    pw = password.lower()
    for i in range(len(pw) - 3):
        chunk = pw[i:i + 4]
        if chunk in string.ascii_lowercase or chunk in string.digits:
            return True
        # возрастающая
        if all(ord(chunk[j + 1]) - ord(chunk[j]) == 1 for j in range(3)):
            return True
        # убывающая
        if all(ord(chunk[j]) - ord(chunk[j + 1]) == 1 for j in range(3)):
            return True
    return False


def _has_common_pattern(password: str) -> bool:
    """Простая проверка на распространённые паттерны."""
    common = [
        "password", "qwerty", "123456", "admin", "letmein",
        "welcome", "monkey", "dragon", "master", "login",
        "abc123", "passw0rd", "iloveyou", "sunshine",
    ]
    lower = password.lower()
    return any(c in lower for c in common)