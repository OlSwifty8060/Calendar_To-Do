import hashlib  # Стандартный модуль Python для хэширования (SHA-256)
import aiosqlite  # Нужен, чтобы поймать ошибку дубликата логина (aiosqlite.IntegrityError)
from db.connection import DB_PATH, _connect  # Берём путь к БД и функцию подключения


# Функция нужна: чтобы не хранить пароли в базе открытым текстом.
# Вывод: возвращает строку из 64 hex-символов (SHA-256 хэш); используется при регистрации и входе.
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()  # Кодируем строку в байты UTF-8 -> считаем SHA-256 -> переводим в hex-строку


# Функция нужна: чтобы зарегистрировать нового пользователя в таблице users.
# Вывод: возвращает кортеж (user_dict, error_message) — при успехе ({"id", "username"}, None), при ошибке (None, "текст ошибки").
async def register_user(username: str, password: str, db_path: str = DB_PATH):
    username = username.strip()  # Убираем лишние пробелы в начале и конце логина
    if not username or not password.strip():  # Проверяем, что логин и пароль не пустые
        return None, "Заполните логин и пароль."  # Возвращаем ошибку, не обращаясь к БД

    db = await _connect(db_path)  # Открываем соединение с БД
    try:  # Защищаемся от ошибок и гарантируем закрытие соединения
        cursor = await db.execute(  # Выполняем параметризованный INSERT (защита от SQL-инъекций)
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",  # Знаки ? подставляют данные безопасно
            (username, hash_password(password)),  # Передаём логин и хэш пароля
        )  # Конец execute
        await db.commit()  # Сохраняем нового пользователя в БД
        return {"id": cursor.lastrowid, "username": username}, None  # Возвращаем ID созданной записи и логин без ошибки
    except aiosqlite.IntegrityError:  # Сработает, если нарушено ограничение UNIQUE на username
        return None, "Такой логин уже занят."  # Возвращаем понятное сообщение вместо падения
    finally:  # Выполнится в любом случае
        await db.close()  # Закрываем соединение


# Функция нужна: чтобы проверить логин и пароль при входе в аккаунт.
# Вывод: возвращает кортеж (user_dict, error_message) — при успехе идёт в сессию/UI, при ошибке показывает текст.
async def login_user(username: str, password: str, db_path: str = DB_PATH):
    username = username.strip()  # Убираем пробелы по краям логина
    if not username or not password.strip():  # Проверяем, что оба поля заполнены
        return None, "Заполните логин и пароль."  # Возвращаем ошибку валидации

    db = await _connect(db_path)  # Открываем соединение с БД
    try:  # Блок для безопасного закрытия соединения
        cursor = await db.execute(  # Ищем пользователя по логину
            "SELECT id, username, password_hash FROM users WHERE username = ?",  # Параметризованный запрос
            (username,),  # Кортеж из одного элемента (запятая обязательна)
        )  # Конец execute
        row = await cursor.fetchone()  # Получаем одну строку результата (или None, если юзер не найден)
        if not row or row["password_hash"] != hash_password(password):  # Если юзера нет ИЛИ хэш пароля не совпал
            return None, "Неверный логин или пароль."  # Возвращаем ошибку входа
        return {"id": row["id"], "username": row["username"]}, None  # Возвращаем данные юзера (без хэша пароля!)
    finally:  # Выполнится в любом случае
        await db.close()  # Закрываем соединение
