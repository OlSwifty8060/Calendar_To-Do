import os  # Нужен для работы с путями и создания папки экспорта
from datetime import datetime, timedelta, timezone  # Нужны для парсинга и форматирования дат/времени в формате iCalendar

PRIORITY_MAP = {"high": 1, "medium": 5, "low": 9}  # Сопоставление приоритетов с числами стандарта RFC 5545 (1 — высший)
RRULE_MAP = {"daily": "RRULE:FREQ=DAILY", "weekly": "RRULE:FREQ=WEEKLY"}  # Правила повтора в формате iCalendar


# Функция нужна: чтобы экранировать спецсимволы в тексте (иначе .ics файл сломается при импорте).
# Вывод: возвращает безопасную строку для вставки в поля SUMMARY и DESCRIPTION.
def escape_ics(text: str) -> str:
    text = text.replace("\\", "\\\\")  # Экранируем обратный слеш
    text = text.replace(";", "\\;")  # Экранируем точку с запятой
    text = text.replace(",", "\\,")  # Экранируем запятую
    text = text.replace("\r\n", "\\n").replace("\n", "\\n")  # Переносы строк заменяем на литерал \n
    return text  # Возвращаем экранированный текст


# Функция нужна: чтобы собрать полный текст файла .ics из списка задач.
# Вывод: возвращает готовую строку VCALENDAR, которую export_tasks_to_ics записывает на диск.
def build_ics_content(tasks: list[dict]) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")  # Текущее время в UTC для поля DTSTAMP
    lines = [  # Заголовок календаря по стандарту iCalendar
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CalendarTodo//RU",
        "CALSCALE:GREGORIAN",
    ]

    for task in tasks:  # Перебираем все задачи
        if task.get("is_done") or not task.get("due_date"):  # Пропускаем выполненные и задачи без даты
            continue

        lines.append("BEGIN:VEVENT")  # Начало события
        lines.append(f"UID:task-{task.get('id', 0)}@calendartodo.local")  # Уникальный ID события
        lines.append(f"DTSTAMP:{stamp}")  # Метка времени генерации

        if task.get("due_time"):  # Если у задачи есть точное время
            start = datetime.strptime(f"{task['due_date']} {task['due_time']}", "%Y-%m-%d %H:%M")  # Парсим старт
            end = start + timedelta(hours=1)  # По умолчанию длительность события 1 час
            lines.append(f"DTSTART:{start.strftime('%Y%m%dT%H%M%S')}")  # Время начала
            lines.append(f"DTEND:{end.strftime('%Y%m%dT%H%M%S')}")  # Время конца
        else:  # Если указана только дата (событие на весь день)
            start_day = datetime.strptime(task["due_date"], "%Y-%m-%d").date()  # Парсим дату
            end_day = start_day + timedelta(days=1)  # В iCalendar конец all-day события — следующий день
            lines.append(f"DTSTART;VALUE=DATE:{start_day.strftime('%Y%m%d')}")  # Дата начала
            lines.append(f"DTEND;VALUE=DATE:{end_day.strftime('%Y%m%d')}")  # Дата конца

        lines.append(f"SUMMARY:{escape_ics(task['title'])}")  # Заголовок события
        if task.get("notes"):  # Если есть заметки
            lines.append(f"DESCRIPTION:{escape_ics(task['notes'])}")  # Добавляем описание

        prio = PRIORITY_MAP.get(task.get("priority", "medium"), 5)  # Переводим приоритет в число (по умолчанию 5)
        lines.append(f"PRIORITY:{prio}")  # Добавляем приоритет

        rrule = RRULE_MAP.get(task.get("repeat_rule", "none"))  # Проверяем правило повтора
        if rrule:  # Если повтор задан
            lines.append(rrule)  # Добавляем строку RRULE

        lines.append("END:VEVENT")  # Конец события

    lines.append("END:VCALENDAR")  # Конец календаря
    return "\r\n".join(lines) + "\r\n"  # Стандарт RFC 5545 требует перенос строк CRLF (\r\n)


# Функция нужна: чтобы создать папку и сохранить сформированный .ics файл на компьютер.
# Вывод: возвращает абсолютный путь к сохранённому файлу (str).
def export_tasks_to_ics(tasks: list[dict], username: str, output_dir: str | None = None) -> str:
    if output_dir is None:  # Если папка не передана явно
        output_dir = os.path.join(os.path.expanduser("~"), "Downloads", "CalendarTodo_Export")  # По умолчанию папка в Загрузках
    os.makedirs(output_dir, exist_ok=True)  # Создаём папку (если уже есть — без ошибки)
    filename = f"calendar_todo_{username}.ics"  # Формируем имя файла с логином пользователя
    filepath = os.path.abspath(os.path.join(output_dir, filename))  # Получаем полный абсолютный путь
    content = build_ics_content(tasks)  # Генерируем содержимое .ics
    with open(filepath, "w", encoding="utf-8", newline="") as file:  # Открываем файл в UTF-8, сохраняя наши \r\n
        file.write(content)  # Записываем текст на диск
    return filepath  # Возвращаем путь к готовому файлу
