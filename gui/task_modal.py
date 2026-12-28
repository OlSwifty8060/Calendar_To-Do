import flet as ft
from core.calendar_export import build_google_calendar_url
from core.database import (
    add_subtask,
    create_task,
    delete_subtask,
    delete_task,
    get_subtasks,
    toggle_subtask,
    update_task,
)
from core.services import validate_task_input


# если в поле ничего нет возвращаем пустую строку
def get_text(field):
    if field.value:
        return field.value
    else:
        return ""

#открытие окна поверх основного календаря джя редактирования его ячеек 
async def open_task_modal(page:ft.Page, user_id:int, task: dict | None, default_date: str, on_saved):
   
    # решает в каком режиме открыть окно(создание  или редакт)
    if task is None:
        is_edit = False
    else:
        is_edit = True

    # нач значения для новой задачи
    title = ""
    date = default_date
    time = ""
    priority = "medium"
    repeat = "none"
    notes = ""
    window_title = "Новая задача"

    # если фолз(те задача есть)
    if is_edit:
        title = task["title"]

        if task["due_date"]:
            date = task["due_date"]
        else:
            date = ""

        if task["due_time"]:
            time = task["due_time"]

        priority = task["priority"]
        repeat = task["repeat_rule"]
        notes = task["notes"]
        window_title = "Редактировать задачу"

    # поля ввода
    title_field = ft.TextField(label="Название *", value=title)
    date_field = ft.TextField(label="Дата (ГГГГ-ММ-ДД)", value=date, width=210)
    time_field = ft.TextField(label="Время (ЧЧ:ММ)", value=time, width=160)

    # выпадающий список по важности
    priority_options = []
    priority_options.append(ft.dropdown.Option("low", "Низкий"))
    priority_options.append(ft.dropdown.Option("medium", "Средний"))
    priority_options.append(ft.dropdown.Option("high", "Высокий"))
    priority_dd = ft.Dropdown(label="Приоритет", value=priority, width=185, options=priority_options)

    #список повторов
    repeat_options = []
    repeat_options.append(ft.dropdown.Option("none", "Без повтора"))
    repeat_options.append(ft.dropdown.Option("daily", "Ежедневно"))
    repeat_options.append(ft.dropdown.Option("weekly", "Еженедельно"))
    repeat_dd = ft.Dropdown(label="Повтор", value=repeat, width=185, options=repeat_options)

    notes_field = ft.TextField(label="Заметки", value=notes, multiline=True, min_lines=2, max_lines=4)

    error_text = ft.Text("", color=ft.Colors.RED_400, size=12) #если ощибка

    subtasks_col = ft.Column(spacing=4)
    new_subtask_field = ft.TextField(hint_text="Новая подзадача", expand=True, dense=True)

    # нажатие на н=галочку при выполнеии подзадачи
    async def on_sub_toggle(e):
        sub_id = e.control.data  # тут лежит номер подзадачи
        checked = bool(e.control.value)
        await toggle_subtask(user_id, sub_id, checked)
        await refresh_subtasks()

    # удаление подзадачи
    async def on_sub_delete(e):
        sub_id = e.control.data
        await delete_subtask(user_id, sub_id)
        await refresh_subtasks()

    # читает свежие данные из бд и заново рисует список задач на экране
    async def refresh_subtasks():

        if is_edit:
            items = await get_subtasks(user_id, task["id"])
            subtasks_col.controls.clear()

            for sub in items:
                checkbox = ft.Checkbox(
                    label=sub["title"],
                    value=bool(sub["is_done"]),
                    data=sub["id"],
                    on_change=on_sub_toggle,
                )
                delete_button = ft.IconButton(
                    ft.Icons.DELETE_OUTLINE,
                    icon_size=18,
                    data=sub["id"],
                    on_click=on_sub_delete,
                )
                row = ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[checkbox, delete_button],
                )
                subtasks_col.controls.append(row)

            page.update()

    #добавление подзадач
    async def handle_add_subtask(e):
        if is_edit:
            text = get_text(new_subtask_field)
            if text.strip() != "":
                await add_subtask(user_id, task["id"], new_subtask_field.value)
                new_subtask_field.value = ""
                await refresh_subtasks()

    # проверяет корректность заполения 
    def check_fields():
        title_text = get_text(title_field)
        date_text = get_text(date_field)
        time_text = get_text(time_field)

        ok, err = validate_task_input(title_text, date_text, time_text)

        if not ok:
            error_text.value = err
            page.update()

        return ok

    # кнопка сохранить
    async def handle_save(e):
        if not check_fields():
            return

        if is_edit:
           
            await update_task(
                user_id,
                task["id"],
                title_field.value,
                date_field.value,
                time_field.value,
                priority_dd.value,
                repeat_dd.value,
                get_text(notes_field),
            )
        else:
            await create_task(
                user_id,
                title_field.value,
                date_field.value,
                time_field.value,
                priority_dd.value,
                repeat_dd.value,
                get_text(notes_field),
            )

        page.close(dialog)
        await on_saved()

    # удаление задач(кнопка удалить)
    async def handle_delete(e):
        if is_edit:
            await delete_task(user_id, task["id"])
            page.close(dialog)
            await on_saved()

    # эспорт в гугл календарь
    def handle_google(e):
        if not check_fields():
            return

        due_date = get_text(date_field).strip()
        if due_date == "":
            due_date = None

        due_time = get_text(time_field).strip()
        if due_time == "":
            due_time = None

        data = {}
        data["title"] = get_text(title_field).strip()
        data["due_date"] = due_date
        data["due_time"] = due_time
        data["repeat_rule"] = repeat_dd.value
        data["notes"] = get_text(notes_field).strip()

        url = build_google_calendar_url(data)
        page.launch_url(url)

    # кнопка отмена
    def handle_cancel(e):
        page.close(dialog)

    # задает порядок полей внутри окна задачи
    body_controls = []
    body_controls.append(title_field)
    body_controls.append(ft.Row([date_field, time_field], spacing=10))
    body_controls.append(ft.Row([priority_dd, repeat_dd], spacing=10))
    body_controls.append(notes_field)
    body_controls.append(error_text)

    # показывает раздел подзадач при редактировании уже сущ задачи
    if is_edit:
        add_button = ft.IconButton(ft.Icons.ADD, on_click=handle_add_subtask)
        body_controls.append(ft.Divider())
        body_controls.append(ft.Text("Подзадачи", weight=ft.FontWeight.BOLD, size=14))
        body_controls.append(ft.Row([new_subtask_field, add_button]))
        body_controls.append(subtasks_col)

    # кнопки внизу окна
    actions = []
    actions.append(ft.ElevatedButton("Сохранить", on_click=handle_save))

    if is_edit:
        red_style = ft.ButtonStyle(color=ft.Colors.RED_400)
        actions.append(ft.TextButton("Удалить", style=red_style, on_click=handle_delete))

    actions.append(ft.OutlinedButton("В Google Календарь", on_click=handle_google))
    actions.append(ft.TextButton("Отмена", on_click=handle_cancel))

    #сборка всех подзадач в колонку
    column = ft.Column(body_controls, tight=True, scroll=ft.ScrollMode.AUTO)

    #объединяет все кнопки воедино
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text(window_title),
        content=ft.Container(width=420, content=column),
        actions=actions,
    )

    page.open(dialog)

    if is_edit:
        await refresh_subtasks()  #подгрузка подзадач из бд