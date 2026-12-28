from datetime import date  # Нужен для получения сегодняшней даты в get_stats
from db.connection import DB_PATH, _connect  # Импортируем путь к БД и хелпер подключения


# Функция нужна: чтобы создать новую задачу для конкретного пользователя.
# Вывод: возвращает int (cursor.lastrowid — ID новой задачи), чтобы UI мог сразу с ней работать.
async def create_task(
    user_id: int,  # ID владельца задачи
    title: str,  # Название задачи
    due_date: str | None = None,  # Дата (опционально)
    due_time: str | None = None,  # Время (опционально)
    priority: str = "medium",  # Приоритет (по умолчанию средний)
    repeat_rule: str = "none",  # Повтор (по умолчанию нет)
    notes: str = "",  # Заметки (опционально)
    db_path: str = DB_PATH,  # Путь к БД
) -> int:
    clean_date = (due_date or "").strip() or None  # Убираем пробелы; если строка пустая — сохраняем в БД как NULL (None)
    clean_time = (due_time or "").strip() or None  # То же самое для времени
    db = await _connect(db_path)  # Открываем соединение с БД
    try:  # Гарантируем закрытие в finally
        cursor = await db.execute(  # Вставляем новую задачу
            """
            INSERT INTO tasks (user_id, title, due_date, due_time, priority, repeat_rule, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,  # 7 знаков ? под 7 переданных полей
            (user_id, title.strip(), clean_date, clean_time, priority, repeat_rule, notes.strip()),  # Данные задачи
        )  # Конец execute
        await db.commit()  # Сохраняем изменения
        return cursor.lastrowid  # Возвращаем ID только что добавленной задачи
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы получить список задач пользователя с фильтрами, сортировкой и поиском.
# Вывод: возвращает list[dict] — используется в UI, в services (сетка/группы) и в экспорте .ics.
async def get_tasks(
    user_id: int,  # Чьи задачи достаём
    search: str = "",  # Строка поиска по названию/заметкам
    priority: str = "all",  # Фильтр приоритета: all/low/medium/high
    status: str = "all",  # Фильтр статуса: all/active/done
    db_path: str = DB_PATH,  # Путь к БД
) -> list[dict]:
    query = "SELECT * FROM tasks WHERE user_id = ?"  # Базовый запрос: только задачи этого пользователя
    params: list = [user_id]  # Список параметров для знаков ?

    if priority in ("low", "medium", "high"):  # Если выбран конкретный приоритет
        query += " AND priority = ?"  # Дописываем условие в SQL
        params.append(priority)  # Добавляем значение в список параметров
    if status == "active":  # Если нужны только активные (невыполненные)
        query += " AND is_done = 0"  # Фильтруем по 0
    elif status == "done":  # Если нужны только выполненные
        query += " AND is_done = 1"  # Фильтруем по 1

    # Сортировка: сначала невыполненные, потом задачи с датой (NULL в конец), далее по дате, времени и id
    query += " ORDER BY is_done ASC, due_date IS NULL, due_date ASC, due_time IS NULL, due_time ASC, id ASC"

    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        cursor = await db.execute(query, params)  # Выполняем собранный SQL-запрос
        rows = [dict(r) for r in await cursor.fetchall()]  # Превращаем все строки SQLite в список обычных словарей Python
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение

    needle = search.strip().lower()  # Чистим поисковый запрос и переводим в нижний регистр
    if needle:  # Если пользователь что-то ввёл в поиск
        rows = [  # Фильтруем уже в Python (т.к. SQLite плохо работает с регистром кириллицы в LIKE)
            t for t in rows
            if needle in t["title"].lower() or needle in t["notes"].lower()  # Ищем подстроку в названии или заметках
        ]
    return rows  # Возвращаем итоговый список задач


# Функция нужна: чтобы отредактировать поля существующей задачи (только своей!).
# Вывод: возвращает bool (True — задача найдена и обновлена, False — нет или чужой user_id).
async def update_task(
    user_id: int,  # Владелец задачи
    task_id: int,  # ID задачи
    title: str,  # Новое название
    due_date: str | None = None,  # Новая дата
    due_time: str | None = None,  # Новое время
    priority: str = "medium",  # Новый приоритет
    repeat_rule: str = "none",  # Новое правило повтора
    notes: str = "",  # Новые заметки
    db_path: str = DB_PATH,  # Путь к БД
) -> bool:
    clean_date = (due_date or "").strip() or None  # Пустую дату превращаем в None
    clean_time = (due_time or "").strip() or None  # Пустое время превращаем в None
    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        cursor = await db.execute(  # Обновляем поля задачи с проверкой и id, и user_id
            """
            UPDATE tasks
            SET title = ?, due_date = ?, due_time = ?, priority = ?, repeat_rule = ?, notes = ?
            WHERE id = ? AND user_id = ?
            """,  # Защита: чужую задачу обновить не получится
            (title.strip(), clean_date, clean_time, priority, repeat_rule, notes.strip(), task_id, user_id),
        )  # Конец execute
        await db.commit()  # Сохраняем изменения
        return cursor.rowcount > 0  # Возвращаем True, если реально обновилась хотя бы 1 строка
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы переключить галочку выполнения у задачи.
# Вывод: возвращает bool (True, если запись обновилась).
async def toggle_task(user_id: int, task_id: int, is_done: bool, db_path: str = DB_PATH) -> bool:
    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        cursor = await db.execute(  # Обновляем только колонку is_done
            "UPDATE tasks SET is_done = ? WHERE id = ? AND user_id = ?",  # Проверка владельца user_id
            (1 if is_done else 0, task_id, user_id),  # В SQLite нет bool, поэтому 1 или 0
        )  # Конец execute
        await db.commit()  # Сохраняем изменения
        return cursor.rowcount > 0  # Возвращаем True, если строка обновлена
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы удалить задачу (её подзадачи удалятся сами каскадом).
# Вывод: возвращает bool (True, если задача была найдена и удалена).
async def delete_task(user_id: int, task_id: int, db_path: str = DB_PATH) -> bool:
    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        cursor = await db.execute(  # Удаляем задачу с проверкой владельца
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",  # Каскадно снесёт её subtasks
            (task_id, user_id),  # Параметры запроса
        )  # Конец execute
        await db.commit()  # Сохраняем удаление
        return cursor.rowcount > 0  # Возвращаем True, если удалена хотя бы 1 строка
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы массово очистить все выполненные задачи пользователя.
# Вывод: возвращает int — количество удалённых задач (для уведомления в UI).
async def delete_done_tasks(user_id: int, db_path: str = DB_PATH) -> int:
    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        cursor = await db.execute(  # Удаляем все задачи юзера, где is_done = 1
            "DELETE FROM tasks WHERE user_id = ? AND is_done = 1",
            (user_id,),  # Кортеж с user_id
        )  # Конец execute
        await db.commit()  # Сохраняем удаление
        return cursor.rowcount  # Возвращаем число удалённых строк
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы посчитать счётчики задач для шапки/дашборда.
# Вывод: возвращает словарь {"active": ..., "done": ..., "overdue": ...}.
async def get_stats(user_id: int, today_str: str | None = None, db_path: str = DB_PATH) -> dict:
    today_str = today_str or date.today().isoformat()  # Если дата не передана — берём сегодня в формате ГГГГ-ММ-ДД
    tasks = await get_tasks(user_id, db_path=db_path)  # Получаем все задачи пользователя
    active = sum(1 for t in tasks if not t["is_done"])  # Считаем невыполненные
    done = sum(1 for t in tasks if t["is_done"])  # Считаем выполненные
    overdue = sum(  # Считаем просроченные
        1 for t in tasks
        if not t["is_done"] and t["due_date"] and t["due_date"] < today_str  # Не выполнена, есть дата, дата меньше сегодня
    )
    return {"active": active, "done": done, "overdue": overdue}  # Возвращаем словарь со статистикой
