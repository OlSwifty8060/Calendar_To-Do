from datetime import datetime, timedelta  # Нужны для разбора даты/времени и расчёта конца события
from urllib.parse import quote  # Нужен для безопасного URL-кодирования кириллицы и пробелов
from export.ics_export import RRULE_MAP  # Берём готовую карту правил повторения


# Функция нужна: чтобы сгенерировать ссылку "Добавить в Google Календарь" для одной задачи.
# Вывод: возвращает готовую строку URL (str), которую можно открыть в браузере по клику.
def build_google_calendar_url(task: dict) -> str:
    params = [("action", "TEMPLATE"), ("text", task.get("title", ""))]  # Базовые параметры: режим создания шаблона и заголовок
    if task.get("notes"):  # Если у задачи есть заметки
        params.append(("details", task["notes"]))  # Добавляем описание события

    if task.get("due_date"):  # Если указана дата
        if task.get("due_time"):  # Если указано и время
            start = datetime.strptime(f"{task['due_date']} {task['due_time']}", "%Y-%m-%d %H:%M")  # Парсим старт
            end = start + timedelta(hours=1)  # Длительность 1 час
            dates = f"{start.strftime('%Y%m%dT%H%M%S')}/{end.strftime('%Y%m%dT%H%M%S')}"  # Формат дат Google Calendar
        else:  # Если только дата (весь день)
            start_day = datetime.strptime(task["due_date"], "%Y-%m-%d").date()  # Парсим дату
            end_day = start_day + timedelta(days=1)  # Конец — следующий день
            dates = f"{start_day.strftime('%Y%m%d')}/{end_day.strftime('%Y%m%d')}"  # Формат для all-day события
        params.append(("dates", dates))  # Добавляем параметр дат

    rrule = RRULE_MAP.get(task.get("repeat_rule", "none"))  # Проверяем правило повтора
    if rrule:  # Если задача повторяется
        params.append(("recur", rrule))  # Добавляем параметр повтора для Google Calendar

    query = "&".join(f"{key}={quote(str(val))}" for key, val in params)  # Кодируем значения и склеиваем в query-строку
    return f"https://calendar.google.com/calendar/render?{query}"  # Возвращаем итоговую ссылку
