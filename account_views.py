from datetime import date

import flet as ft
import requests
import asyncio

from datetime_formatter import (convert_to_date, convert_to_time, parse_date,parse_time, pretty_time)

ACCENT = "#5B4ACB"
ON_ACCENT = "#FFFFFF"
DANGER = "#BE185D"
INK = "#272543"
MUTED = "#676781"
TIMEOUT = 5
EVENT_TYPES = ["Hackathon", "Buildathon", "Workshop", "Conference", "Seminar","Webinar", "Guest Lectures", "Concert", "Others"]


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
    return ft.Column(
        [_header("My profile", "Your account details", on_back),
         _card(ft.Column(rows, spacing=22), width_value=520)],
        spacing=20, expand=True,
    )


def manage_events_view(page, api_url, me, headers, on_back, notify):
    list_col = ft.Column(spacing=14, expand=True, scroll=ft.ScrollMode.AUTO,controls=[ft.ProgressRing()])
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

        name_f = _field("Event Name *", value=ev.get("name") or "", width=600)
        desc_f = _field("Description", value=ev.get("description") or "", width=600,
                        multiline=True, min_lines=4, max_lines=8)
        day_f = _dropdown("Day", 100, range(1, 32), day)
        month_f = _dropdown("Month", 120, range(1, 13), month)
        year_f = _dropdown("Year", 120, years, year)
        hour_f = _dropdown("Hour", 110, range(1, 13), hour)
        min_f = _dropdown("Minute", 110, range(0, 60), minute,
                          fmt=lambda m: f"{m:02d}")
        ampm_f = _dropdown("AM/PM", 110, ["AM", "PM"], meridian)
        venue_f = _field("Venue", value=ev.get("venue") or "", width=600)
        contacts_f = _field("Contacts *", value=ev.get("contacts") or "", width=600,
                            multiline=True, min_lines=2)
        type_f = _dropdown("Type *", 300, types, ev.get("type"))
        organiser_f = _field("Organiser (cannot be changed here)", value=ev.get("organiser") or "",
                             width=600, read_only=True)
        err = ft.Text("", size=13, color=DANGER, visible=False)

        def fail(message):
            err.value = message
            err.visible = True
            page.update()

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
                "organiser": ev.get("organiser"),
                "type": type_f.value,
            }
            save_button.disabled = True
            page.update()
            try:
                r = await asyncio.to_thread(requests.put,f"{api_url}/Edit_event", headers=headers(),
                                 params={"Event_id": ev["event_id"]}, json=payload, timeout=TIMEOUT)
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

        clear_date_btn=ft.TextButton(
            content="Clear date",on_click=lambda e: clear_fields(day_f,month_f,year_f)
        )
        clear_time_btn=ft.TextButton(
                    content="Clear time",on_click=lambda e: clear_fields(hour_f,min_f,ampm_f)
        )

        save_button=_button("Save changes",save)

        dlg = ft.AlertDialog(
            modal=True, bgcolor="#FFFFFF",
            shape=ft.RoundedRectangleBorder(radius=18),
            title=ft.Row([ft.Text("Edit event", weight=ft.FontWeight.W_700, color=INK),
                          _chip(f"Event ID: {ev['event_id']}")], spacing=12),
            content=ft.Container(
                width=640,
                content=ft.Column(
                    [name_f, desc_f,
                     ft.Row([day_f, month_f, year_f,clear_date_btn], spacing=8),
                     ft.Row([hour_f, min_f, ampm_f,clear_time_btn], spacing=8),
                     venue_f, contacts_f, type_f, organiser_f, err],
                    spacing=14, scroll=ft.ScrollMode.AUTO, height=520,
                ),
            ),
            actions=[ft.TextButton(content="Cancel", on_click=lambda e: _close(page)),
                     save_button],
        )
        _show(page, dlg)
    subtitle = "All events" if is_admin else f"Events organised by {me['email']}"
    return ft.Column([_header("Manage your events", subtitle, on_back), list_col],
                     spacing=20, expand=True),load



def manage_organisers_view(page, api_url, headers, on_back, notify):
    list_col = ft.Column(spacing=14, expand=True, scroll=ft.ScrollMode.AUTO,controls=[ft.ProgressRing()])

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
    ),load
