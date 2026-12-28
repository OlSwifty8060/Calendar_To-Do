import flet as ft
from core.database import login_user, register_user


# если в поле ничего нет, то возвращаем пустую строку
def get_text(field):
    if field.value:
        return field.value
    else:
        return ""

#создает все кнопки на странице входа
def build_auth_view(page: ft.Page, on_success):
    
    username_field = ft.TextField(label="Логин", width=320, autofocus=True)
    password_field = ft.TextField(label="Пароль", width=320, password=True, can_reveal_password=True)

    #ошибка
    error_text = ft.Text("", color=ft.Colors.RED_400, size=13)

    # текст ошибки на экране
    def show_error(message):
        error_text.value = message
        page.update()

    # кнопка войти(проверка лога и пароля)
    async def handle_login(e):
        username = get_text(username_field)
        password = get_text(password_field)

        user, err = await login_user(username, password)

        if err:
            show_error(err)
        else:
            await on_success(user) #открытие календаря

    # кнопка зарегистрироваться
    async def handle_register(e):
        username = get_text(username_field)
        password = get_text(password_field)

        user, err = await register_user(username, password)

        if err:
            show_error(err)
        else:
            await on_success(user)

    #вход по через ентер
    password_field.on_submit = handle_login

    # иконки и заголовкт
    icon = ft.Icon(ft.Icons.CALENDAR_MONTH, size=44, color=ft.Colors.BLUE_400)
    title = ft.Text("CalendarTo-do", size=24, weight=ft.FontWeight.BOLD)
    subtitle = ft.Text("Вход в личный планировщик", color=ft.Colors.GREY_400, size=13)

    login_button = ft.ElevatedButton("Войти", on_click=handle_login, width=140)
    register_button = ft.OutlinedButton("Зарегистрироваться", on_click=handle_register, width=165)
    buttons_row = ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=12,
        controls=[login_button, register_button],
    )

    # наводит порядок у элементов
    column = ft.Column(
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=14,
        controls=[icon, title, subtitle, username_field, password_field, error_text, buttons_row],
    )

    # серый фрейм
    card = ft.Container(
        width=380,
        padding=28,
        border_radius=12,
        bgcolor=ft.Colors.GREY_900,
        border=ft.border.all(1, ft.Colors.GREY_800),
        content=column,
    )

    # центрует все виджеты
    screen = ft.Container(expand=True, alignment=ft.alignment.center, content=card)
    return screen