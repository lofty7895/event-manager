from datetime import date
import os
import flet as ft
import requests
import asyncio
from contextlib import ExitStack
from datetime_formatter import (convert_to_date, convert_to_time, parse_date,parse_time, pretty_time)
import json
from random import randint
from student_import import MAX_FILE_BYTES, MAX_ROWS


ACCENT = "#5B4ACB"
ON_ACCENT = "#FFFFFF"
DANGER = "#BE185D"
INK = "#272543"
MUTED = "#676781"
TIMEOUT = 5
EVENT_TYPES = ["Hackathon", "Buildathon", "Workshop", "Conference", "Seminar","Webinar", "Guest Lectures", "Concert", "Others"]


async def create_with_client(payload,id_field,send):
    for _ in range(3):
        body={**payload,id_field: randint(10_000,99_999)}
        response= await asyncio.to_thread(send,body)

        id_collision=(
            response.status_code==409
            and response.headers.get("X-Error-Code")=="id_conflict"
        )

        if not id_collision:
            return response



def send_event_form(method, url, payload, images, headers, *, params=None):
    with ExitStack() as stack:
        parts = [("event_json", (None, json.dumps(payload)))]
        for image in images:
            content=image.bytes
            if content is None:
                content=stack.enter_context(open(image.path,"rb"))
            parts.append(("images",(image.name,content)))
            
        return requests.request(
            method,
            url,
            headers=headers,
            params=params,
            files=parts,
            timeout=45
        )

def _outline(color):
    side = ft.BorderSide(1, color)
    return ft.Border(left=side, top=side, right=side, bottom=side)


def _show(page, dlg):
        page.show_dialog(dlg)


def _close(page):
        page.pop_dialog()


def _detail(r):
    try:
        detail = r.json().get("detail")
        if isinstance(detail, str):
            return detail
    except Exception:
        pass
    return f"The server rejected the request {r.status_code}"


def _field(text, **kwargs):
    return ft.TextField(
        label=text, border_radius=12, border_color="#E0DAF0",
        focused_border_color=ACCENT, bgcolor="#FFFFFF", text_size=15, **kwargs,
    )


def _dropdown(text, width_value, values, value=None, fmt=str):
    return ft.Dropdown(
        label=text, width=width_value,
        options=[ft.DropdownOption(key=str(v), text=fmt(v)) for v in values],
        value=str(value) if value is not None else None,
    )


def _button(text, function, icon_value=None, danger=False):
    return ft.Button(
        content=text, icon=icon_value, height=42, on_click=function,
        style=ft.ButtonStyle(
            bgcolor=DANGER if danger else ACCENT, color=ON_ACCENT,
            overlay_color={"hovered": "#9D174D" if danger else "#4E3DB8",
                           "pressed": "#831843" if danger else "#4132A0"},
            shape=ft.RoundedRectangleBorder(radius=12),
        )
    )


def _small_button(text, icon_value, on_click, danger=False):
    color = DANGER if danger else "#5141B8"
    return ft.TextButton(
        content=text, icon=icon_value, on_click=on_click,
        style=ft.ButtonStyle(
            color=color, bgcolor="#FFFFFF",
            side=ft.BorderSide(1, "#F3C2D6" if danger else "#E0DAF0"),
            shape=ft.RoundedRectangleBorder(radius=12),
        ),
    )


def _card(events, width_value=None):
    return ft.Container(
        content=events, width=width_value, padding=18, border_radius=18,
        bgcolor="#FFFFFF", border=_outline("#E3DFF0"),
        shadow=ft.BoxShadow(blur_radius=18, color=ft.Colors.with_opacity(0.08, "#6559A8"),
                            offset=ft.Offset(0, 5)),
    )


def _chip(text):
    return ft.Container(
        content=ft.Text(text, size=12, weight=ft.FontWeight.W_600, color=ACCENT),
        padding=ft.Padding(left=10, right=10, top=3, bottom=3),
        border_radius=10, bgcolor="#EFECFA",
    )


def _meta(icon, text):
    return ft.Row([ft.Icon(icon, size=18, color=ACCENT), ft.Text(text, size=15, color=MUTED)],
                  spacing=6, tight=True)


def _info_row(icon, label, value):
    return ft.Row(
        [ft.Icon(icon, size=22, color=ACCENT),
         ft.Column([ft.Text(label, size=12, color=MUTED),
                    ft.Text(value, size=16, color=INK, selectable=True)],
                   spacing=2, expand=True)],
        spacing=14, vertical_alignment=ft.CrossAxisAlignment.START,
    )


def _header(title, subtitle, on_back, action=None):
    left = ft.Row(
        [ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ACCENT,
                       tooltip="Back to dashboard", on_click=lambda e: on_back()),
         ft.Column([ft.Text(title, size=26, weight=ft.FontWeight.W_700, color=INK),
                    ft.Text(subtitle, size=14, color=MUTED)], spacing=0)],
        spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    return ft.Row([left] + ([action] if action else []),
                  alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                  vertical_alignment=ft.CrossAxisAlignment.CENTER)


def _empty(text):
    return _card(ft.Text(text, size=16, color=DANGER))


def confirm_delete(page, title, message, on_confirm):
    def cancel(e):
        _close(page)

    async def confirm(e):
        _close(page)
        await on_confirm()

    dlg = ft.AlertDialog(
        modal=True, bgcolor="#FFFFFF",
        shape=ft.RoundedRectangleBorder(radius=18),
        title=ft.Text(title, weight=ft.FontWeight.W_700, color=INK),
        content=ft.Text(message, size=15, color=MUTED),
        actions=[ft.TextButton(content="Cancel", on_click=cancel),
                 _button("Delete", confirm, danger=True)],
    )
    _show(page, dlg)



def profile_view(me, on_back):
    rows = [
        _info_row(ft.Icons.MAIL_OUTLINE_ROUNDED, "Email", me["email"]),
        _info_row(ft.Icons.BADGE_ROUNDED, "Role", me["role"].capitalize()),
    ]
    if me.get("organiser_name"):
        rows.append(_info_row(ft.Icons.GROUPS_ROUNDED, "Organiser name", me["organiser_name"]))
        rows.append(_info_row(ft.Icons.ASSIGNMENT_IND_OUTLINED,"Organiser ID",me["organiser_id"]))
    return ft.Column(
        [_header("My profile", "Your account details", on_back),
         _card(ft.Column(rows, spacing=22), width_value=520)],
        spacing=20, expand=True,
    )


def manage_events_view(page, api_url, me, headers, on_back, notify):
    list_col = ft.Column(
        controls=[ft.ProgressRing()],
        spacing=14,
        expand=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    is_admin = me["role"] == "admin"

    async def load():
        try:
            r = await asyncio.to_thread(requests.get,f"{api_url}/My_events", headers=headers(), timeout=TIMEOUT)
            if not r.ok:
                notify(_detail(r))
                events = []
            else:
                events = r.json()
        except requests.RequestException:
            notify("Could not load events")
            events = []
        events.sort(key=lambda ev: (ev.get("event_date") or "", ev.get("event_time") or ""),
                    reverse=True)
        list_col.controls = [event_row(ev) for ev in events] or [_empty("No events to manage yet")]
        list_col.alignment=ft.MainAxisAlignment.START
        list_col.horizontal_alignment=ft.CrossAxisAlignment.START
        list_col.scroll=ft.ScrollMode.AUTO
        page.update()

    def event_row(ev):
        d = parse_date(ev.get("event_date"))
        date=d.strftime("%d %b %Y") if d else "TBA"
        time=pretty_time(parse_time(ev.get("event_time")))
        header_chips = [_chip(f"ID: {ev['event_id']}")]
        if ev.get("type"):
            header_chips.append(_chip(ev["type"]))
        return _card(ft.Column(
            [ft.Row(header_chips, spacing=8, wrap=True),
             ft.Text(ev.get("name") or "", size=22, weight=ft.FontWeight.W_700, color=INK),
             ft.Row([_meta(ft.Icons.CALENDAR_MONTH_ROUNDED,date ),
                     _meta(ft.Icons.SCHEDULE_ROUNDED, time),
                     _meta(ft.Icons.LOCATION_ON_ROUNDED, ev.get("venue") or "TBA"),
                     _meta(ft.Icons.GROUPS_ROUNDED, ev.get("organiser") or "")],
                    spacing=18, run_spacing=6, wrap=True),
             ft.Row([_small_button("Edit", ft.Icons.EDIT_ROUNDED, lambda e, ev=ev: open_edit(ev)),
                     _small_button("Delete", ft.Icons.DELETE_OUTLINE_ROUNDED,
                                   lambda e, ev=ev: ask_delete(ev), danger=True)],
                    spacing=8)],
            spacing=12,
        ))

    def ask_delete(ev):
        async def do_delete():
            try:
                r = await asyncio.to_thread(
                        requests.put,f"{api_url}/Delete_event", headers=headers(),
                            params={"Event_id": ev["event_id"]}, timeout=TIMEOUT
                )
                    
            except requests.RequestException:
                notify("Could not reach the server")
                return
            if not r.ok:
                notify(_detail(r))
                return
            
            page.update()
            notify("Event deleted")
            await load()

        confirm_delete(page, "Delete this event?",
                       f'"{ev.get("name")}" (ID {ev["event_id"]}) will be permanently removed. '
                       "This cannot be undone.", do_delete)


    def open_edit(ev):
        d = parse_date(ev.get("event_date"))
        t = parse_time(ev.get("event_time"))
        day=d.day if d else None
        month=d.month if d else None
        year=d.year if d else None
        hour=(t.hour % 12 or 12) if t else None
        minute=t.minute if t else None
        meridian=("AM" if t.hour < 12 else "PM") if t else None
        this_year = date.today().year
        years = sorted({this_year, this_year + 1} | ({d.year} if d else set()))
        types = EVENT_TYPES if ev.get("type") in EVENT_TYPES else EVENT_TYPES + [ev.get("type")]

        name_f = _field("Event Name *", value=ev.get("name") or "", width=900)
        desc_f = _field("Description", value=ev.get("description") or "", width=900,
                        multiline=True, min_lines=15)
        day_f = _dropdown("Day", 104, range(1, 32), day)
        month_f = _dropdown("Month", 120, range(1, 13), month)
        year_f = _dropdown("Year", 140, years, year)
        hour_f = _dropdown("Hour", 120, range(1, 13), hour)
        min_f = _dropdown("Minute", 125, range(0, 60), minute,
                          fmt=lambda m: f"{m:02d}")
        ampm_f = _dropdown("Time Period", 160, ["AM", "PM"], meridian)
        venue_f = _field("Venue", value=ev.get("venue") or "")
        contacts_f = _field("Contacts *", value=ev.get("contacts") or "",
                            multiline=True, min_lines=2)
        type_f = _dropdown("Type *", 300, types, ev.get("type"))
        organiser_f = _field("Organiser", value=ev.get("organiser") or "",
                             read_only=not is_admin)
        err = ft.Text("", size=13, color=DANGER, visible=False)

        def fail(message):
            err.value = message
            err.visible = True
            page.update()

        picker=ft.FilePicker()
        new_images=[]
        selected_names=ft.Text("No new images selected")
        storage_url=(os.getenv("SUPABASE_URL") or "").rstrip("/")
        remove_checks={}
        image_rows=[]

        for index,path in enumerate(ev.get("image_paths") or [],start=1):
            checkbox=ft.Checkbox(label=f"Remove image {index}")
            remove_checks[path]=checkbox

            preview=ft.Image(
                src=f"{storage_url}/storage/v1/object/public/event-images/{path}",
                width=100,
                height=70,
                fit=ft.BoxFit.CONTAIN
            )
            image_rows.append(ft.Row([preview,checkbox]))

        async def pick_more_images(e):
            files=await picker.pick_files(
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["jpg","jpeg","png"],
                allow_multiple=True
            )
            if not files:
                return
            if len(files)>3 or any (not file.path for file in files):
                fail("Choose up to 3 local JPEG or PNG images")
                return

            new_images[:]=files
            selected_names.value=",".join(file.name for file in files)
            page.update()

        image_section=ft.Column(
            [
                *image_rows,
                ft.TextButton(content="Add images",on_click=pick_more_images),
                selected_names
            ],
            spacing=8
        )

        def clear_fields(*fields):
            for field in fields:
                field.value=None
            page.update()

        async def save(e):
            err.visible = False
            if not (contacts_f.value or "").strip():
                fail("Please fill in the fields marked with *")
                return
            date_parts = [year_f.value, month_f.value, day_f.value]
            time_parts = [hour_f.value, min_f.value, ampm_f.value]
            if any(date_parts) and not all(date_parts):
                fail("Pick the day, month and year together")
                return
            if any(time_parts) and not all(time_parts):
                fail("Pick the hour, minute and AM/PM together")
                return
            event_date = convert_to_date(day_f.value, month_f.value, year_f.value) if all(date_parts) else None
            event_time = convert_to_time(hour_f.value, min_f.value, ampm_f.value) if all(time_parts) else None
            if all(date_parts) and event_date is None:
                fail("That date does not exist")
                return
            if all(time_parts) and event_time is None:
                fail("That time is not valid")
                return

            payload = {
                "name": name_f.value.strip(),
                "description": (desc_f.value or "").strip() or None,
                "event_date": event_date.isoformat() if event_date else None,
                "event_time": event_time.isoformat() if event_time else None,
                "venue": (venue_f.value or "").strip() or None,
                "contacts": contacts_f.value.strip(),
                "type": type_f.value,
                "organiser":organiser_f.value.strip()
            }

            payload["remove_image_paths"]=[path for path,checkbox in remove_checks.items() if checkbox.value]
            
            save_button.disabled = True
            page.update()
            try:
                r = await asyncio.to_thread(send_event_form,"PUT",f"{api_url}/Edit_event",payload,tuple(new_images), headers=headers(),
                                 params={"Event_id": ev["event_id"]})
            except requests.RequestException:
                fail("Could not reach the server")
                return
            finally:
                save_button.disabled=False
                page.update()
            if not r.ok:
                fail(_detail(r))
                return
            
            _close(page)
            page.update()
            notify("Event updated")
            await load()

        def clear_button(label, *fields):
            button = _small_button(
                label,
                ft.Icons.CLOSE_ROUNDED,
                lambda e: clear_fields(*fields),
            )
            button.width = 144
            button.height = 46
            return button

        clear_date_btn = clear_button("Clear date", day_f, month_f, year_f)
        clear_time_btn = clear_button("Clear time", hour_f, min_f, ampm_f)

        save_button=_button("Save changes",save)

        date_f = ft.Row(
            [ft.Row([day_f, month_f, year_f], spacing=12, tight=True), clear_date_btn],
            spacing=20,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        time_f = ft.Row(
            [ft.Row([hour_f, min_f, ampm_f], spacing=12, tight=True), clear_time_btn],
            spacing=20,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        date_time_f = ft.Column([date_f, time_f], spacing=12)

        dlg = ft.AlertDialog(
            modal=True, bgcolor="#FFFFFF",
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Row([ft.Text("Edit event", weight=ft.FontWeight.W_700, color=INK),
                          _chip(f"Event ID: {ev['event_id']}")], spacing=12),
            content=ft.Container(
                expand=True,
                content=ft.Column(
                    [ft.Container(name_f,padding=ft.Padding(top=3)), desc_f,date_time_f,
                     venue_f, contacts_f, type_f, organiser_f, image_section,err],
                    spacing=14, scroll=ft.ScrollMode.AUTO, width=972,height=800,
                ),
            ),
            actions=[ft.TextButton(content="Cancel", on_click=lambda e: _close(page)),
                     save_button],
        )
        _show(page, dlg)
    subtitle = "All events" if is_admin else f"Events organised by {me['organiser_name']}"
    return ft.Column(
        [_header("Manage your events", subtitle, on_back), list_col],
        spacing=20, expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    ), load



def manage_organisers_view(page, api_url, headers, on_back, notify):
    list_col = ft.Column(
        controls=[ft.ProgressRing()],
        spacing=14,
        expand=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

    async def load():
        try:
            r =await asyncio.to_thread(requests.get,f"{api_url}/all_Organisers", headers=headers(), timeout=TIMEOUT)
            r.raise_for_status()
            organisers=r.json()
        except requests.HTTPError:
            list_col.controls=[_empty(_detail(r))]
        except (requests.RequestException,ValueError):
            list_col.controls=[_empty("Could not load organisers")]
        else:
            list_col.controls = [org_row(o) for o in organisers] or [_empty("No organisers registered yet")]
        list_col.alignment = ft.MainAxisAlignment.START
        list_col.horizontal_alignment = ft.CrossAxisAlignment.START
        list_col.scroll = ft.ScrollMode.AUTO
        page.update()

    def org_row(org):
        return _card(ft.Column(
            [ft.Column(
                [ft.Row([_chip(f"ID: {org['id']}")]),
                 ft.Text(org["organiser_name"], size=20, weight=ft.FontWeight.W_700, color=INK),
                 _meta(ft.Icons.MAIL_OUTLINE_ROUNDED, org["email_id"])],
                spacing=8),
             ft.Row([_small_button("Edit", ft.Icons.EDIT_ROUNDED, lambda e, o=org: open_form(o)),
                     _small_button("Delete", ft.Icons.DELETE_OUTLINE_ROUNDED,
                                   lambda e, o=org: ask_delete(o), danger=True)],
                    spacing=8)],
           spacing=12,
        ))

    def ask_delete(org):
        async def do_delete():
            try:
                r = await asyncio.to_thread(
                        requests.put,f"{api_url}/Delete_organiser", headers=headers(),
                        params={"Organiser_id": org["id"]}, timeout=TIMEOUT
                    )
            except requests.RequestException:
                notify("Could not reach the server")
                return
            if not r.ok:
                notify(_detail(r))
                return
            await load()
            page.update()
            notify("Organiser deleted")

        confirm_delete(page, "Delete this organiser?",
                       f'{org["organiser_name"]} ({org["email_id"]}) will be permanently removed. '
                       "This cannot be undone.", do_delete)

    def open_form(org=None):
        editing = org is not None
        name_f = _field("Organiser name *", value=(org or {}).get("organiser_name", ""),
                        width=420, autofocus=True)
        email_f = _field("Email *", value=(org or {}).get("email_id", ""), width=420)
        err = ft.Text("", size=13, color=DANGER, visible=False)

        def fail(message):
            err.value = message
            err.visible = True
            page.update()

        async def save(e):
            err.visible = False
            name = (name_f.value or "").strip()
            email = (email_f.value or "").strip().lower()
            if not name or "@" not in email:
                fail("Enter a name and a valid email")
                return
            payload = {"organiser_name": name, "email_id": email}
            save_button.disabled = True
            page.update()
            try:
                if editing:
                    r = await asyncio.to_thread(
                            requests.put,f"{api_url}/Edit_organiser_details", headers=headers(),
                                params={"Organiser_id": org["id"]}, json=payload,
                                timeout=TIMEOUT
                        )
                else:
                    r = await asyncio.to_thread(
                            requests.post,f"{api_url}/Register_organiser", headers=headers(),
                                json=payload, timeout=TIMEOUT
                        )
            except requests.RequestException:
                fail("Could not reach the server")
                return
            finally:
                save_button.disabled=False
                page.update()
            if not r.ok:
                fail(_detail(r))
                return
            _close(page)
            
            page.update()
            notify("Organiser updated" if editing else "Organiser added")
            await load()

        title = [ft.Text("Edit organiser" if editing else "Add organiser",
                         weight=ft.FontWeight.W_700, color=INK)]
        if editing:
            title.append(_chip(f"ID: {org['id']}"))

        save_button=_button("Save changes" if editing else "Add organiser",save)
        dlg = ft.AlertDialog(
            modal=True, bgcolor="#FFFFFF",
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Row(title, spacing=12),
            content=ft.Container(width=440,
                                 content=ft.Column([name_f, email_f, err], spacing=14, tight=True)),
            actions=[ft.TextButton(content="Cancel", on_click=lambda e: _close(page)),
                     save_button],
        )
        _show(page, dlg)

    add_btn = _button("Add organiser", lambda e: open_form(), icon_value=ft.Icons.PERSON_ADD_ALT_1_ROUNDED)
    return ft.Column(
        [_header("Manage organisers", "Registered organisers", on_back, action=add_btn), list_col],
        spacing=20, expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    ), load

def import_students_view(page, api_url, headers, on_back):
    selected = None
    busy = False
    filename = ft.Text("No file selected", color=MUTED)
    status = ft.Text(color=MUTED, selectable=True)

    def sync_buttons():
        browse.disabled = busy
        import_button.disabled = busy or selected is None

    def select_file(e):
        nonlocal selected
        if busy or not e.files:
            return
        selected = e.files[0]
        filename.value = selected.name
        status.value = ""
        sync_buttons()
        page.update()

    def go_back():
        if not busy:
            page.services.remove(picker)
            on_back()

    def send_file(file, auth_headers):
        if file.bytes is not None:
            content = file.bytes
        elif file.path:
            with open(file.path, "rb") as source:
                content = source.read(MAX_FILE_BYTES + 1)
        else:
            raise ValueError("Could not read the selected file.")
        if len(content) > MAX_FILE_BYTES:
            raise ValueError("The file must be 5 MB or smaller.")
        return requests.post(
            f"{api_url}/students/import",
            headers=auth_headers,
            files={"file": (file.name, content)},
            data={"preview": "false"},
            timeout=45,
        )

    async def import_file(e):
        nonlocal busy
        if busy or selected is None:
            return
        busy = True
        status.color = MUTED
        status.value = "Importing students..."
        sync_buttons()
        page.update()
        try:
            response = await asyncio.to_thread(send_file, selected, headers())
            if not response.ok:
                status.color = DANGER
                status.value = _detail(response)
                return
            report = response.json()
            count, skipped = report["new_count"], report["skipped_count"]
            status.value = f"Added {count:,} | Skipped {skipped:,}"
        except requests.RequestException:
            status.color = DANGER
            status.value = "Could not reach the server. Please try again."
        except (OSError, ValueError) as exc:
            status.color = DANGER
            status.value = str(exc)
        finally:
            busy = False
            sync_buttons()
            page.update()

    picker = ft.FilePicker(on_result=select_file)
    page.services.append(picker)
    browse = ft.Button(
        content="Choose file",
        icon=ft.Icons.UPLOAD_FILE_OUTLINED,
        action=ft.PickFiles(
            picker,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["csv", "xlsx", "xls"],
            with_data=True,
            allow_multiple=False,
            cancel_upload_on_window_blur=False,
        ),
    )
    import_button = _button("Import students", import_file)
    sync_buttons()
    return ft.Column(
        controls=[
            _header("Import students", "Add students from a CSV or Excel file", go_back),
            _card(ft.Column(
                controls=[
                    ft.Column(
                        controls=[
                            ft.Text("File format", size=16, weight=ft.FontWeight.W_700, color=INK),
                            ft.Text(
                                "Use name and email as the first-row headers, with one student per row.",
                                color=MUTED,
                            ),
                            ft.Text(
                                "Other accepted headers include Student Name or Full Name for the name, "
                                "and Email ID, Email Address, or Student Email for the email.",
                                color=MUTED,
                            ),
                            ft.Container(
                                content=ft.Text(
                                    "name,email\nMaya Patel,maya.patel@example.com",
                                    font_family="Consolas",
                                    color=INK,
                                    selectable=True,
                                ),
                                bgcolor="#F6F3FF",
                                padding=12,
                                border_radius=10,
                            ),
                            ft.Text(
                                "Choose a UTF-8 CSV or an Excel file (.xlsx or .xls). "
                                "For Excel, put the student list on the first sheet.",
                                color=MUTED,
                            ),
                            ft.Text(
                                f"Maximum {MAX_ROWS:,} data rows and {MAX_FILE_BYTES / (1024 * 1024):g} MB per file.",
                                color=MUTED,
                            ),
                        ],
                        spacing=6,
                    ),
                    ft.Row([browse, filename], spacing=12, wrap=True),
                    ft.Row([import_button]),
                    status,
                ],
                spacing=14,
            )),
        ],
        expand=True,
        spacing=20,
        scroll=ft.ScrollMode.AUTO,
    )
