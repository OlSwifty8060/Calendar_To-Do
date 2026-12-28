from datetime import date, datetime
import flet as ft
from core.calendar_export import export_tasks_to_ics
from db.tasks import (
    create_task,
    delete_done_tasks,
    get_stats,
    get_tasks,
    toggle_task,
)
from export.ics_export import export_tasks_to_ics
from services.calendar_logic import (
    MONTH_NAMES_RU,
    WEEKDAYS_RU,
    build_month_grid,
    group_tasks,
    shift_month,
    tasks_by_date,
)
from services.validation import validate_task_input

# если в поле ничего нет возвращаем пустую строку
def get_text(field):
    if field.value:
        return field.value
    else:
        return ""


# создает список из 3 вариантоы
def make_priority_options():
    options = []
    options.append(ft.dropdown.Option("low", "Низкий"))
    options.append(ft.dropdown.Option("medium", "Средний"))
    options.append(ft.dropdown.Option("high", "Высокий"))
    return options

#собирает весь главный экран, привязанный к пользователяю. на выходе загружает задачи и статистику в бд
async def build_app_window(page: ft.Page, user: dict, on_logout):
    today = date.today()
    user_id = user["id"]

    # тут запоминается какой месяц открыт и какая дата выбрана
    state = {}
    state["year"] = today.year
    state["month"] = today.month
    state["quick_date"] = ""

    month_label = ft.Text("", size=18, weight=ft.FontWeight.BOLD)
    stats_text = ft.Text("", size=13, color=ft.Colors.BLUE_200)

    # поиск необх событий
    search_field = ft.TextField(hint_text="Поиск по названию и заметкам", width=350, dense=True)

    priority_options = [ft.dropdown.Option("all", "Все")]
    for option in make_priority_options():
        priority_options.append(option)
    priority_filter = ft.Dropdown(label="Приоритет", value="all", width=150, dense=True, options=priority_options)

    status_options = []
    status_options.append(ft.dropdown.Option("all", "Все"))
    status_options.append(ft.dropdown.Option("active", "Активные"))
    status_options.append(ft.dropdown.Option("done", "Выполненные"))
    status_filter = ft.Dropdown(label="Статус", value="all", width=160, dense=True, options=status_options)

    # поле быстрого добавления
    quick_title = ft.TextField(
        hint_text="Быстрая задача",
        dense=True,
        color=ft.Colors.WHITE,
        text_size=14,
        hint_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        border_color=ft.Colors.BLACK,
        focused_border_color=ft.Colors.BLACK,
        border_width=1,
        border_radius=6,
        cursor_color=ft.Colors.WHITE,
    )

    quick_date_label = ft.Text("Дата", size=14, color=ft.Colors.WHITE)

    #переделывает дату при выборе в мини-календарике в формат г-м-д
    def on_date_change(e):
        if e.control.value:
            picked = e.control.value.strftime("%Y-%m-%d")
            state["quick_date"] = picked
            quick_date_label.value = picked
            page.update()

    date_picker = ft.DatePicker(
        first_date=datetime(2020, 1, 1),
        last_date=datetime(2035, 12, 31),
        cancel_text="Отмена",
        confirm_text="Ок",
        help_text="Выберите дату",
        on_change=on_date_change,
    )
    #открытие мнии календарика
    def open_quick_date_picker(e):
        page.open(date_picker)

    quick_date_btn = ft.Container(
        width=118,
        height=48,
        alignment=ft.alignment.center,
        border=ft.border.all(1, ft.Colors.BLACK),
        border_radius=6,
        ink=True,
        on_click=open_quick_date_picker,
        content=quick_date_label,
    )

    quick_prio = ft.Dropdown(
        value="medium",
        expand=True,
        dense=True,
        color=ft.Colors.WHITE,
        text_size=14,
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        border_color=ft.Colors.BLACK,
        focused_border_color=ft.Colors.BLACK,
        border_width=1,
        border_radius=6,
        options=make_priority_options(),
    )

    calendar_col = ft.Column(expand=True, spacing=4)
    sidebar_col = ft.Column(expand=True, spacing=8, scroll=ft.ScrollMode.AUTO)

    # всплывающее окошко уведомлений снизу
    def show_snack(message: str):
        page.open(ft.SnackBar(ft.Text(message)))

    #записывает новое состояние галочки 
    async def on_check(e):
        task_id = e.control.data
        await toggle_task(user_id, task_id, bool(e.control.value))
        await refresh()

    # открытие окошка редактирования при нажатии на событие
    async def on_open(e):
        task = e.control.data
        await open_task_modal(page, user_id, task, "", refresh)

    # срабатывает при нажатии на + в календаре (позволяет быстро добавить задачу в календарь)
    async def on_add_day(e):
        day_iso = e.control.data
        await open_task_modal(page, user_id, None, day_iso, refresh)

    # делаем одну строчку с задачей
    def make_task_row(task: dict, compact: bool = False):
        is_done = bool(task["is_done"])

        is_urgent = False
        if task["priority"] == "high" and not is_done:
            is_urgent = True

        # обычный вид задачи
        text_color = ft.Colors.WHITE
        text_weight = None
        style = None

        if is_done:
            text_color = ft.Colors.GREY_500
            style = ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH)

        if is_urgent:
            text_weight = ft.FontWeight.BOLD

        label = task["title"]
        if not compact and task["due_date"]:
            label = f"{task['title']} ({task['due_date']})"

        # в календаре все поменьше
        if compact:
            check_scale = 0.8
            text_size = 11
        else:
            check_scale = 0.9
            text_size = 13

        checkbox = ft.Checkbox(value=is_done, data=task["id"], on_change=on_check, scale=check_scale)
        text = ft.Text(
            label,
            size=text_size,
            color=text_color,
            weight=text_weight,
            style=style,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        text_box = ft.Container(expand=True, data=task, on_click=on_open, content=text)

        row = ft.Row(
            spacing=2,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[checkbox, text_box],
        )

        #  выделение срочных задач красным
        if is_urgent:
            return ft.Container(
                bgcolor=ft.Colors.RED_800,
                border=ft.border.all(1, ft.Colors.RED_300),
                border_radius=4,
                padding=ft.padding.only(right=4),
                margin=ft.margin.only(bottom=2),
                content=row,
            )
        else:
            return row

    # вид ячейки календаря
    def make_day_cell(day, by_day, today_iso):
        day_iso = day.isoformat()

        # обычный вид клетки ( из этого месяца)
        background = ft.Colors.GREY_900
        number_color = ft.Colors.WHITE
        number_weight = None
        border_width = 1
        border_color = ft.Colors.GREY_800

        # день из соседнего месяца
        if day.month != state["month"]:
            background = ft.Colors.BLACK26
            number_color = ft.Colors.GREY_600

        # сегодняшний день
        if day_iso == today_iso:
            number_weight = ft.FontWeight.BOLD
            border_width = 2
            border_color = ft.Colors.BLUE_400

        day_tasks = []
        if day_iso in by_day:
            for task in by_day[day_iso]:
                day_tasks.append(make_task_row(task, compact=True))

        number = ft.Text(str(day.day), size=12, weight=number_weight, color=number_color)
        add_button = ft.IconButton(
            ft.Icons.ADD,
            icon_size=14,
            padding=0,
            width=20,
            height=20,
            data=day_iso,
            on_click=on_add_day,
        )
        header = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[number, add_button])
        tasks_column = ft.Column(day_tasks, spacing=0, expand=True, scroll=ft.ScrollMode.AUTO)

        return ft.Container(
            expand=True,
            height=95,
            padding=4,
            border_radius=6,
            bgcolor=background,
            border=ft.border.all(border_width, border_color),
            content=ft.Column(spacing=2, controls=[header, tasks_column]),
        )

    # рисует календарь 6 недель по 7 дней
    def draw_calendar(tasks):
        by_day = tasks_by_date(tasks)
        days = build_month_grid(state["year"], state["month"])
        today_iso = date.today().isoformat()
        calendar_col.controls.clear()        #очищение старой сетки календаря

        # названия дней недели
        names = []
        for day_name in WEEKDAYS_RU:
            text = ft.Text(day_name, size=12, color=ft.Colors.GREY_400)
            names.append(ft.Container(expand=True, alignment=ft.alignment.center, content=text))
        calendar_col.controls.append(ft.Row(names))

        # строки с числами
        for week in range(6):
            cells = []
            for day_number in range(7):
                day = days[week * 7 + day_number]
                cells.append(make_day_cell(day, by_day, today_iso))
            calendar_col.controls.append(ft.Row(cells, spacing=4))

    # добавляем одну группу в боковую панель
    def draw_section(section_title, section_tasks):
        header = ft.Text(
            f"{section_title} ({len(section_tasks)})",
            weight=ft.FontWeight.BOLD,
            size=14,
            color=ft.Colors.BLUE_300,
        )
        sidebar_col.controls.append(header)

        if len(section_tasks) == 0:
            sidebar_col.controls.append(ft.Text("Нет задач", size=12, color=ft.Colors.GREY_600))
        else:
            for task in section_tasks:
                sidebar_col.controls.append(make_task_row(task, compact=False))

    # сихронизация с БД
    async def refresh(e=None):
        search = get_text(search_field)

        priority = priority_filter.value
        if not priority:
            priority = "all"

        status = status_filter.value
        if not status:
            status = "all"

        tasks = await get_tasks(user_id, search=search, priority=priority, status=status)
        stats = await get_stats(user_id)

        stats_text.value = (
            f"Активных: {stats['active']}  •  Выполнено: {stats['done']}  •  Просрочено: {stats['overdue']}"
        )
        month_label.value = f"{MONTH_NAMES_RU[state['month']]} {state['year']}"

        draw_calendar(tasks)

        grouped = group_tasks(tasks)
        sidebar_col.controls.clear()
        draw_section("Сегодня", grouped["today"])
        draw_section("Завтра", grouped["tomorrow"])
        draw_section("Предстоящие", grouped["upcoming"])
        draw_section("Без даты", grouped["no_date"])

        page.update()

    # кнопка быстрого добавления
    async def handle_quick_add(e):
        ok, err = validate_task_input(get_text(quick_title), state["quick_date"])

        if not ok:
            show_snack(err)
            return

        await create_task(user_id, quick_title.value, state["quick_date"], priority=quick_prio.value)

        # очищаем поля
        quick_title.value = ""
        state["quick_date"] = ""
        quick_date_label.value = "Дата"
        date_picker.value = None
        await refresh()

    async def handle_delete_done(e):
        count = await delete_done_tasks(user_id)

        if count == 0:
            show_snack("Нет выполненных задач для удаления.")
        else:
            show_snack(f"Удалено выполненных задач: {count}")

        await refresh()

    # переключение месяцев
    async def change_month(delta: int):
        year, month = shift_month(state["year"], state["month"], delta)
        state["year"] = year
        state["month"] = month
        await refresh()

    async def handle_prev_month(e):
        await change_month(-1)

    async def handle_next_month(e):
        await change_month(1)

    async def handle_today(e):
        now = date.today()
        state["year"] = now.year
        state["month"] = now.month
        await refresh()

    async def handle_export(e):
        all_tasks = await get_tasks(user_id)
        path = export_tasks_to_ics(all_tasks, user["username"])
        show_snack(f"Экспорт сохранён: {path}")

    def handle_logout(e):
        on_logout()

    search_field.on_change = refresh
    priority_filter.on_change = refresh
    status_filter.on_change = refresh

    #название и кнопки в верхней части окна
    app_name = ft.Row([
        ft.Icon(ft.Icons.CALENDAR_MONTH, color=ft.Colors.BLUE_400),
        ft.Text("CalendarTodo", size=20, weight=ft.FontWeight.BOLD),
        ft.Text(f"•  {user['username']}", color=ft.Colors.GREY_400),
    ])

    today_button = ft.OutlinedButton("Сегодня", on_click=handle_today)
    export_button = ft.ElevatedButton("Экспорт .ics", icon=ft.Icons.DOWNLOAD, on_click=handle_export)
    logout_style = ft.ButtonStyle(
        padding=ft.padding.only(left=8, right=0),
        alignment=ft.alignment.center_right,
    )
    logout_button = ft.TextButton("Выйти", on_click=handle_logout, style=logout_style)
    top_buttons = ft.Row(spacing=8, controls=[today_button, export_button, logout_button])

    first_line = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[app_name, top_buttons])

    # вторая строка : фильтры и статистика
    filters = ft.Row([search_field, priority_filter, status_filter], spacing=8)
    stats_box = ft.Container(alignment=ft.alignment.center_right, content=stats_text)
    second_line = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[filters, stats_box])

    top_bar = ft.Column(spacing=8, controls=[first_line, second_line])

    # левая часть календарь
    month_row = ft.Row(
        alignment=ft.MainAxisAlignment.CENTER,
        controls=[
            ft.IconButton(ft.Icons.CHEVRON_LEFT, on_click=handle_prev_month),
            month_label,
            ft.IconButton(ft.Icons.CHEVRON_RIGHT, on_click=handle_next_month),
        ],
    )
    left_panel = ft.Container(expand=True, content=ft.Column(spacing=6, controls=[month_row, calendar_col]))

    # правая часть: быстрое добавление и списки
    quick_header = ft.Container(
        padding=ft.padding.only(top=2, bottom=10),
        content=ft.Text("Быстрое добавление", weight=ft.FontWeight.BOLD, size=18),
    )
    quick_row = ft.Row(
        [quick_date_btn, quick_prio, ft.IconButton(ft.Icons.ADD_CIRCLE, on_click=handle_quick_add)],
        spacing=6,
    )
    delete_style = ft.ButtonStyle(
        color=ft.Colors.RED_400,
        padding=ft.padding.symmetric(horizontal=4, vertical=0),
    )
    delete_done_button = ft.TextButton(
        "Удалить выполненные",
        icon=ft.Icons.DELETE_SWEEP_OUTLINED,
        icon_color=ft.Colors.RED_400,
        style=delete_style,
        on_click=handle_delete_done,
    )

    right_panel = ft.Container(
        width=350,
        padding=10,
        border_radius=8,
        bgcolor=ft.Colors.GREY_900,
        border=ft.border.all(1, ft.Colors.GREY_800),
        content=ft.Column(
            spacing=6,
            controls=[quick_header, quick_title, quick_row, delete_done_button, ft.Divider(height=1), sidebar_col],
        ),
    )

    # первый раз заполняем экран
    await refresh()

    main_row = ft.Row([left_panel, right_panel], expand=True, spacing=10)
    return ft.Column(expand=True, spacing=10, controls=[top_bar, ft.Divider(height=1), main_row])
