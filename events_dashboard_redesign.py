"""Campus events dashboard, redesigned.

Run:
    pip install -U flet
    python events_dashboard_redesign.py
    flet run --web events_dashboard_redesign.py

Design notes
    Subject:   what is happening on campus, read like a timetable.
    Idea:      every row is led by its start time, and the agenda is grouped by day.
    Palette:   paper, ink, periwinkle accent (kept from the original), muted text, rule.
    Type:      Instrument Serif for dates and times, the system font for everything else.
"""

from datetime import date, datetime, timedelta

import flet as ft

# --------------------------------------------------------------------------
# Tokens
# --------------------------------------------------------------------------
PAPER = "#F7F6FC"   # page background, a cool off-white with a lilac cast
INK = "#1F1B3A"     # main text
MUTED = "#5E5B73"   # secondary text (about 6:1 on paper)
PAST = "#6F6C85"    # text on finished events (about 4.8:1 on paper)
ACCENT = "#5B4ACB"  # periwinkle: active tab, icons
TINT = "#E9E5FB"    # hover and pressed tint
RULE = "#DAD6EC"    # hairlines between rows

SERIF = "Instrument Serif"
SERIF_URL = (
    "https://raw.githubusercontent.com/google/fonts/main/ofl/"
    "instrumentserif/InstrumentSerif-Regular.ttf"
)

SECTIONS = {
    "today": {
        "label": "Today",
        "empty": "Nothing is scheduled today.",
        "next": ("See upcoming events", "upcoming"),
    },
    "upcoming": {
        "label": "Upcoming",
        "empty": "No events have been posted yet. New ones will show up here.",
        "next": None,
    },
    "expired": {
        "label": "Past",
        "empty": "No past events yet.",
        "next": None,
    },
}


# --------------------------------------------------------------------------
# Data. Replace fetch_events() with a call to the FastAPI backend later.
# --------------------------------------------------------------------------
def fetch_events():
    today = date.today()

    def day(offset):
        return today + timedelta(days=offset)

    return [
        {"title": "Python for Beginners Workshop", "category": "Workshop", "date": day(0),
         "time": "10:00 AM", "venue": "Seminar Hall A", "organiser": "Coding Club",
         "description": "Hands-on session covering variables, loops and a first small project. Bring a laptop."},
        {"title": "Inter-Department Quiz Finals", "category": "Competition", "date": day(0),
         "time": "2:30 PM", "venue": "Main Auditorium", "organiser": "Quiz Society",
         "description": "Eight teams, four rounds. The finals are open for everyone to watch."},
        {"title": "Open Mic Evening", "category": "Cultural", "date": day(0),
         "time": "6:00 PM", "venue": "Amphitheatre", "organiser": "Music Club",
         "description": "Music, poetry and stand-up. Sign up at the venue to perform."},
        {"title": "Resume Review Clinic", "category": "Career", "date": day(-1),
         "time": "4:00 PM", "venue": "Placement Cell", "organiser": "Placement Cell",
         "description": "One-to-one resume feedback from senior students and alumni."},
        {"title": "Robotics Demo Day", "category": "Tech", "date": day(-4),
         "time": "11:00 AM", "venue": "Innovation Lab", "organiser": "Robotics Club",
         "description": "Teams showed line-followers, robotic arms and a few surprises."},
        {"title": "Freshers' Welcome Night", "category": "Cultural", "date": day(-12),
         "time": "7:00 PM", "venue": "Main Lawn", "organiser": "Student Council",
         "description": "Dinner, performances and an introduction to every club on campus."},
        {"title": "Hack the Campus: 24-hour Hackathon", "category": "Hackathon", "date": day(2),
         "time": "9:00 AM", "venue": "Computer Centre", "organiser": "Coding Club",
         "description": "Teams of up to four build a working project in 24 hours. Prizes for the top three."},
        {"title": "Alumni Talk: Careers in Product", "category": "Career", "date": day(6),
         "time": "5:00 PM", "venue": "Main Auditorium", "organiser": "Alumni Cell",
         "description": "Three alumni share how they moved into product roles, followed by Q&A."},
        {"title": "Annual Tech Fest Kick-off", "category": "Festival", "date": day(15),
         "time": "10:00 AM", "venue": "Main Ground", "organiser": "Tech Fest Committee",
         "description": "Opening ceremony, stall walkthrough and the full event schedule."},
    ]


def start_of(event):
    return datetime.strptime(event["time"], "%I:%M %p").time()


def group_events(events):
    today = date.today()
    by_start = lambda e: (e["date"], start_of(e))
    return {
        "today": sorted([e for e in events if e["date"] == today], key=by_start),
        "upcoming": sorted([e for e in events if e["date"] > today], key=by_start),
        "expired": sorted([e for e in events if e["date"] < today], key=by_start, reverse=True),
    }


# --------------------------------------------------------------------------
# Wording helpers
# --------------------------------------------------------------------------
def long_date(day):
    return f"{day:%A}, {day.day} {day:%B}"


def when_label(day):
    n = (day - date.today()).days
    if n == 0:
        return "Today"
    if n > 0:
        return "Tomorrow" if n == 1 else f"In {n} days"
    return "Ended yesterday" if n == -1 else f"Ended {-n} days ago"


def count_label(n):
    return "1 event" if n == 1 else f"{n} events"


def split_time(text):
    clock, _, period = text.partition(" ")
    return clock, period


# --------------------------------------------------------------------------
# App
# --------------------------------------------------------------------------
def main(page: ft.Page):
    page.title = "Campus events"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.fonts = {SERIF: SERIF_URL}
    page.bgcolor = PAPER
    page.padding = ft.Padding(left=24, right=24, top=24, bottom=32)
    page.window.width = 1100
    page.window.height = 780
    page.window.min_width = 380

    groups = group_events(fetch_events())
    state = {"active": "today"}

    tabs = ft.Row(spacing=28, wrap=True)
    heading = ft.Text(font_family=SERIF, size=44, color=INK)
    summary = ft.Text(size=16, color=MUTED)
    agenda = ft.Column(spacing=0)

    # ---- details dialog
    def show_event(event):
        def line(label, value):
            return ft.Column([
                ft.Text(label, size=13, color=MUTED),
                ft.Text(value, size=16, color=INK, selectable=True),
            ], spacing=2)

        page.show_dialog(ft.AlertDialog(
            bgcolor=PAPER,
            title=ft.Text(event["title"], font_family=SERIF, size=28, color=INK),
            content=ft.Column([
                line("When", f"{long_date(event['date'])} at {event['time']}"),
                line("Where", event["venue"]),
                line("Organiser", event["organiser"]),
                line("Type", event["category"]),
                line("About", event["description"]),
            ], spacing=14, tight=True, scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton("Close", on_click=lambda _: page.pop_dialog())],
        ))

    # ---- one agenda row: start time, then what and where
    def meta(icon, text, tone):
        return ft.Row([
            ft.Icon(icon, size=16, color=tone),
            ft.Text(text, size=14, color=MUTED),
        ], spacing=6, tight=True)

    def event_row(event, past):
        tone = PAST if past else ACCENT
        clock, period = split_time(event["time"])
        start = ft.Column([
            ft.Text(clock, font_family=SERIF, size=30, color=PAST if past else INK),
            ft.Text(period, size=13, color=MUTED),
        ], width=84, spacing=0)
        what = ft.Column([
            ft.Text(event["title"], size=18, weight=ft.FontWeight.W_600,
                    color=PAST if past else INK),
            ft.Row([
                meta(ft.Icons.LOCATION_ON_OUTLINED, event["venue"], tone),
                meta(ft.Icons.GROUPS_OUTLINED, event["organiser"], tone),
                meta(ft.Icons.LABEL_OUTLINE, event["category"], tone),
            ], spacing=18, run_spacing=2, wrap=True),
            ft.Text(event["description"], size=14, color=MUTED,
                    max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
        ], spacing=4, expand=True)
        return ft.Container(
            content=ft.Row([
                start, what,
                ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, size=20, color=MUTED),
            ], spacing=16, vertical_alignment=ft.CrossAxisAlignment.START),
            padding=ft.Padding(left=0, right=4, top=18, bottom=18),
            border=ft.Border(bottom=ft.BorderSide(1, RULE)),
            ink=True,
            on_click=lambda _, ev=event: show_event(ev),
        )

    def day_heading(day, past):
        return ft.Container(
            content=ft.Row([
                ft.Text(long_date(day), font_family=SERIF, size=26,
                        color=PAST if past else INK),
                ft.Text(when_label(day), size=14, color=MUTED),
            ], spacing=12, wrap=True, run_spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.END),
            padding=ft.Padding(left=0, right=0, top=28, bottom=6),
        )

    def empty_state(key):
        section = SECTIONS[key]
        controls = [ft.Text(section["empty"], size=18, color=MUTED)]
        if section["next"]:
            label, target = section["next"]
            controls.append(ft.TextButton(label, on_click=lambda _, k=target: select(k)))
        return ft.Container(
            content=ft.Column(controls, spacing=8, alignment=ft.MainAxisAlignment.START),
            padding=ft.Padding(left=0, right=0, top=24, bottom=0),
        )

    # ---- navigation
    def build_tab(key):
        active = key == state["active"]
        return ft.Container(
            content=ft.Row([
                ft.Text(SECTIONS[key]["label"], size=17,
                        weight=ft.FontWeight.W_600 if active else ft.FontWeight.W_400,
                        color=INK if active else MUTED),
                ft.Text(str(len(groups[key])), size=14, color=ACCENT if active else MUTED),
            ], spacing=8, tight=True),
            padding=ft.Padding(left=0, right=0, top=8, bottom=10),
            border=ft.Border(bottom=ft.BorderSide(
                3, ACCENT if active else ft.Colors.TRANSPARENT)),
            ink=True,
            on_click=lambda _, k=key: select(k),
        )

    def render(key):
        events = groups[key]
        if not events:
            return [empty_state(key)]
        past = key == "expired"
        if key == "today":
            return [event_row(e, past) for e in events]
        controls, current = [], None
        for e in events:
            if e["date"] != current:
                current = e["date"]
                controls.append(day_heading(current, past))
            controls.append(event_row(e, past))
        return controls

    def refresh(key):
        state["active"] = key
        tabs.controls = [build_tab(k) for k in SECTIONS]
        count = len(groups[key])
        if key == "today":
            heading.value = long_date(date.today())
            summary.value = f"{count_label(count)} on campus today" if count else "No events today"
        elif key == "upcoming":
            heading.value = "Coming up"
            summary.value = f"{count_label(count)}, soonest first"
        else:
            heading.value = "Past events"
            summary.value = f"{count_label(count)}, most recent first"
        agenda.controls = render(key)

    def select(key):
        refresh(key)
        page.update()

    refresh("today")
    page.add(ft.Column([
        ft.ResponsiveRow([
            ft.Column([
                ft.Text("Campus events", size=16, weight=ft.FontWeight.W_600, color=ACCENT),
                ft.Container(content=tabs, padding=ft.Padding(left=0, right=0, top=16, bottom=0)),
                ft.Divider(height=1, thickness=1, color=RULE),
                ft.Container(
                    content=ft.Column([heading, summary], spacing=2),
                    padding=ft.Padding(left=0, right=0, top=24, bottom=8),
                ),
                agenda,
            ], spacing=0, col={"xs": 12, "md": 9, "lg": 7}),
        ]),
    ], expand=True, scroll=ft.ScrollMode.AUTO))


if __name__ == "__main__":
    ft.run(main)
