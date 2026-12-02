import re
JUNK = ("йцукен", "фывапр", "ячсмит", "qwerty", "asdf", "zxcv", "тест", "test", "1234", "абвг")

def validate_order_data(fio: str, phone: str, zip_code: str, address: str) -> str:
    f, p, z, a = fio.strip(), phone.strip(), zip_code.strip(), address.strip()
    if not re.fullmatch(r"[А-Яа-яЁёA-Za-z\-]{2,30}(\s+[А-Яа-яЁёA-Za-z\-]{2,30}){1,3}", f):
        return "Укажите корректные Фамилию и Имя (только буквы, от 2 слов)"
    if re.search(r"(.)\1{3,}", f.lower()) or any(w in f.lower() for w in JUNK):
        return "В ФИО обнаружен некорректный набор символов"
    digits = re.sub(r"\D", "", p)
    if len(digits) != 11 or digits[0] not in ("7", "8"):
        return "Телефон должен содержать 11 цифр в формате +7 (999) 123-45-67"
    if not re.fullmatch(r"\d{6}", z) or z == "000000":
        return "Почтовый индекс РФ должен состоять ровно из 6 цифр"
    if len(a) < 10 or not re.search(r"[А-Яа-яЁё]{3,}", a) or not re.search(r"\d+", a):
        return "Укажите полный адрес: город, улицу и номер дома"
    return ""

def is_gibberish_text(text: str, min_letters: int = 4) -> str:
    import re
    raw = (text or "").strip()
    letters = re.findall(r"[А-Яа-яЁёA-Za-z]", raw)
    if len(letters) < min_letters:
        return "Текст слишком короткий — опишите ваш вопрос подробнее"
    low = "".join(letters).lower()
    # 1. Клавиатурные ряды
    walks = ("йцукен", "цукенг", "фывапр", "ывапро", "ячсмит", "qwerty", "asdfgh", "zxcvbn", "12345")
    if any(w in low for w in walks):
        return "Обнаружен случайный набор символов с клавиатуры"
    # 2. Повторы одной буквы (3+ подряд) или повторяющиеся слоги (цуцукц, блаблабла)
    if re.search(r"(.)\1{2,}", low) or re.search(r"(.{2,3})\1{2,}", low):
        return "Обнаружены повторяющиеся бессмысленные сочетания букв"
    # 3. Проверка соотношения гласных (в нормальной речи 20%..70% гласных)
    vowels = sum(1 for ch in low if ch in "аеёиоуыэюяaeiouy")
    ratio = vowels / len(low)
    if len(low) >= 12 and (ratio < 0.12 or ratio > 0.80):
        return "Введите осмысленный текст (нарушено соотношение гласных и согласных)"
    # 4. Проверка уникальности символов (например, 'цуцукц цукцкц уку' состоит всего из 3 букв)
    if len(low) >= 10 and (len(set(low)) / len(low)) < 0.28:
        return "Текст состоит из однотипных повторяющихся букв — напишите осмысленное сообщение"
    return ""
