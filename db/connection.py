import aiosqlite  # Импортируем библиотеку для асинхронной работы с SQLite (в фоновом потоке)

DB_PATH = "calendar_todo.db"  # Путь к файлу базы данных (SQLite хранит всё в одном файле)


# Функция нужна: чтобы единообразно подключаться к БД с нужными настройками (Row и внешние ключи).
# Вывод: возвращает объект активного соединения `db`, который используют все остальные модули в `db/`.
async def _connect(db_path: str):
    db = await aiosqlite.connect(db_path)  # Асинхронно открываем (или создаём) файл базы данных
    db.row_factory = aiosqlite.Row  # Включаем доступ к колонкам по имени (row["id"]), а не только по индексу
    await db.execute("PRAGMA foreign_keys = ON;")  # Включаем проверку внешних ключей и каскадное удаление (ON DELETE CASCADE)
    return db  # Возвращаем готовое соединение вызывающей функции


# Функция нужна: чтобы при старте приложения создать таблицы users, tasks и subtasks, если их ещё нет.
# Вывод: ничего не возвращает (None); результатом является созданная/готовая схема в файле БД.
async def init_db(db_path: str = DB_PATH) -> None:
    db = await _connect(db_path)  # Открываем соединение через наш общий хелпер
    try:  # Оборачиваем в try, чтобы гарантированно закрыть БД в finally даже при ошибке
        await db.executescript(  # Выполняем сразу несколько SQL-команд одной строкой
            """
            CREATE TABLE IF NOT EXISTS users (  -- Таблица пользователей (создастся, только если её нет)
                id INTEGER PRIMARY KEY AUTOINCREMENT,  -- Уникальный ID пользователя (растёт сам)
                username TEXT UNIQUE NOT NULL,  -- Логин: уникальный и не может быть пустым
                password_hash TEXT NOT NULL  -- Хэш пароля (не в открытом виде)
            );
            CREATE TABLE IF NOT EXISTS tasks (  -- Таблица задач
                id INTEGER PRIMARY KEY AUTOINCREMENT,  -- Уникальный ID задачи
                user_id INTEGER NOT NULL,  -- ID владельца задачи
                title TEXT NOT NULL,  -- Название задачи (обязательное поле)
                due_date TEXT,  -- Дата выполнения в формате ГГГГ-ММ-ДД (может быть NULL)
                due_time TEXT,  -- Время выполнения в формате ЧЧ:ММ (может быть NULL)
                priority TEXT NOT NULL DEFAULT 'medium',  -- Приоритет (по умолчанию 'medium')
                repeat_rule TEXT NOT NULL DEFAULT 'none',  -- Правило повтора (по умолчанию без повтора)
                notes TEXT NOT NULL DEFAULT '',  -- Заметки к задаче
                is_done INTEGER NOT NULL DEFAULT 0,  -- Статус: 0 = не выполнена, 1 = выполнена
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE  -- Удаляем задачи, если удалён их владелец
            );
            CREATE TABLE IF NOT EXISTS subtasks (  -- Таблица подзадач (чек-лист внутри задачи)
                id INTEGER PRIMARY KEY AUTOINCREMENT,  -- Уникальный ID подзадачи
                task_id INTEGER NOT NULL,  -- ID родительской задачи
                title TEXT NOT NULL,  -- Текст подзадачи
                is_done INTEGER NOT NULL DEFAULT 0,  -- Статус выполнения подзадачи (0/1)
                FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE  -- Удаляем подзадачи, если удалена задача
            );
            """
        )  # Конец executescript
        await db.commit()  # Сохраняем (фиксируем) изменения в файле БД
    finally:  # Выполнится в любом случае (даже если выше упала ошибка)
        await db.close()  # Закрываем соединение, чтобы не заблокировать файл БД
