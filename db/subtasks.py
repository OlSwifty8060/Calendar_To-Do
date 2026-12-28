from db.connection import DB_PATH, _connect  # Импортируем путь к БД и хелпер подключения


# Функция нужна: чтобы получить список подзадач для конкретной задачи (с проверкой владельца).
# Вывод: возвращает list[dict] — подзадачи для отображения чек-листа в карточке задачи.
async def get_subtasks(user_id: int, task_id: int, db_path: str = DB_PATH) -> list[dict]:
    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        cursor = await db.execute(  # JOIN с tasks нужен, т.к. у subtasks нет своей колонки user_id
            """
            SELECT s.id, s.task_id, s.title, s.is_done
            FROM subtasks s
            JOIN tasks t ON t.id = s.task_id
            WHERE s.task_id = ? AND t.user_id = ?
            ORDER BY s.id ASC
            """,  # Сортируем подзадачи в порядке создания
            (task_id, user_id),  # Параметры фильтра
        )  # Конец execute
        return [dict(r) for r in await cursor.fetchall()]  # Превращаем строки в список словарей
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы добавить новую подзадачу только в свою задачу.
# Вывод: возвращает int (ID подзадачи) или None (если пустой заголовок или задача чужая).
async def add_subtask(user_id: int, task_id: int, title: str, db_path: str = DB_PATH) -> int | None:
    title = title.strip()  # Убираем пробелы
    if not title:  # Если заголовок пустой
        return None  # Не пишем в БД
    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        owner = await db.execute(  # Сначала проверяем, что родительская задача принадлежит user_id
            "SELECT id FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        )
        if not await owner.fetchone():  # Если задача не найдена или она чужая
            return None  # Отказываем в добавлении
        cursor = await db.execute(  # Вставляем подзадачу
            "INSERT INTO subtasks (task_id, title) VALUES (?, ?)", (task_id, title)
        )
        await db.commit()  # Сохраняем изменения
        return cursor.lastrowid  # Возвращаем ID новой подзадачи
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы отметить/снять галочку у подзадачи (с проверкой владельца через подзапрос).
# Вывод: возвращает bool (True, если подзадача обновлена).
async def toggle_subtask(user_id: int, subtask_id: int, is_done: bool, db_path: str = DB_PATH) -> bool:
    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        cursor = await db.execute(  # Подзапрос проверяет, что задача подзадачи принадлежит user_id
            """
            UPDATE subtasks SET is_done = ?
            WHERE id = ? AND task_id IN (SELECT id FROM tasks WHERE user_id = ?)
            """,
            (1 if is_done else 0, subtask_id, user_id),  # 1/0 вместо bool
        )
        await db.commit()  # Сохраняем изменения
        return cursor.rowcount > 0  # Возвращаем True, если строка обновлена
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы удалить подзадачу (с проверкой владельца).
# Вывод: возвращает bool (True, если подзадача удалена).
async def delete_subtask(user_id: int, subtask_id: int, db_path: str = DB_PATH) -> bool:
    db = await _connect(db_path)  # Открываем соединение
    try:  # Гарантируем закрытие
        cursor = await db.execute(  # Удаляем только если task_id принадлежит текущему пользователю
            """
            DELETE FROM subtasks
            WHERE id = ? AND task_id IN (SELECT id FROM tasks WHERE user_id = ?)
            """,
            (subtask_id, user_id),
        )
        await db.commit()  # Сохраняем удаление
        return cursor.rowcount > 0  # Возвращаем True, если строка удалена
    finally:  # Выполнится всегда
        await db.close()  # Закрываем соединение
