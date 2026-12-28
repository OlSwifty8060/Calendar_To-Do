from datetime import date, timedelta  # Нужны для работы с датами и сдвига на дни

# Список русских названий месяцев (пустая строка по индексу 0, чтобы Январь был [1], Декабрь [12])
MONTH_NAMES_RU = [
    "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]

WEEKDAYS_RU = ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]  # Короткие подписи дней недели для шапки календаря


# Функция нужна: чтобы листать календарь на следующий/предыдущий месяц с переходом через год.
# Вывод: возвращает кортеж (новый_год, новый_месяц), который передаётся в build_month_grid.
def shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    month += delta  # Прибавляем сдвиг (обычно +1 или -1)
    if month < 1:  # Если ушли раньше января
        return year - 1, 12  # Переходим на декабрь прошлого года
    if month > 12:  # Если ушли позже декабря
        return year + 1, 1  # Переходим на январь следующего года
    return year, month  # Иначе год не меняется


# Функция нужна: чтобы построить ровную сетку календаря 6x7 (42 ячейки), начиная с понедельника.
# Вывод: возвращает list[date] из 42 дат для отрисовки месяца в UI.
def build_month_grid(year: int, month: int) -> list[date]:
    first_day = date(year, month, 1)  # Получаем 1-е число нужного месяца
    start_day = first_day - timedelta(days=first_day.weekday())  # Откатываемся назад до понедельника той же недели
    return [start_day + timedelta(days=i) for i in range(42)]  # Генерируем 42 последовательные даты (6 недель)


# Функция нужна: чтобы сгруппировать задачи по датам для быстрого отображения в ячейках календаря.
# Вывод: возвращает словарь {"YYYY-MM-DD": [список задач на эту дату]}.
def tasks_by_date(tasks: list[dict]) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = {}  # Пустой словарь результата
    for task in tasks:  # Проходим по всем задачам
        day = task.get("due_date")  # Берём дату задачи
        if day:  # Пропускаем задачи без даты
            result.setdefault(day, []).append(task)  # Если ключа ещё нет — создаём список, и добавляем задачу
    return result  # Возвращаем словарь


# Функция нужна: чтобы разложить задачи по вкладкам/секциям списка дел.
# Вывод: возвращает словарь {"today": [], "tomorrow": [], "upcoming": [], "no_date": []}.
def group_tasks(tasks: list[dict], today: date | None = None) -> dict[str, list[dict]]:
    today = today or date.today()  # Если сегодняшняя дата не передана — берём текущую
    today_str = today.isoformat()  # Переводим сегодня в строку "ГГГГ-ММ-ДД"
    tomorrow_str = (today + timedelta(days=1)).isoformat()  # Строка для завтрашней даты

    groups = {"today": [], "tomorrow": [], "upcoming": [], "no_date": []}  # Заготовка 4 групп
    for task in tasks:  # Проходим по задачам
        day = task.get("due_date")  # Получаем дату задачи
        if not day:  # Если даты нет
            groups["no_date"].append(task)  # Кладём в "Без даты"
        elif day == today_str or (day < today_str and not task.get("is_done")):  # Сегодня ИЛИ просрочена и не сделана
            groups["today"].append(task)  # Кладём в "Сегодня"
        elif day == tomorrow_str:  # Если дата — завтра
            groups["tomorrow"].append(task)  # Кладём в "Завтра"
        elif day > tomorrow_str:  # Если дата позже завтра
            groups["upcoming"].append(task)  # Кладём в "Предстоящие"
    return groups  # Возвращаем сгруппированный словарь
