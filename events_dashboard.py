"""Campus events dashboard. Run with python events_dashboard.py or flet run --web."""

from datetime import date, timedelta

import flet as ft


ACCENT = "#5B4ACB"
INK = "#272543"
MUTED = "#625F73"
PAPER = "#FBFAFF"
RULE = "#DFDCEA"

SECTIONS = {
    "today": ("Today", "Nothing is scheduled for today."),
    "upcoming": ("Upcoming", "No upcoming events have been posted."),
    "expired": ("Past", "No past events yet."),
}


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


def group_events(events):
    today = date.today()
    return {
        "today": [e for e in events if e["date"] == today],
        "expired": sorted([e for e in events if e["date"] < today],
                          key=lambda e: e["date"], reverse=True),
        "upcoming": sorted([e for e in events if e["date"] > today],
                           key=lambda e: e["date"]),
    }


def main(page: ft.Page):
    page.title = "Events dashboard"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.bgcolor = PAPER
    page.padding = 0
    page.window.width = 1100
    page.window.height = 780
    page.window.min_width = 380

    groups = group_events(fetch_events())
    navigation = ft.Row(spacing=4, wrap=True)
    agenda = ft.ListView(expand=True, spacing=0)
    heading = ft.Text(size=24, weight=ft.FontWeight.W_600, color=INK)

    def show_event(event):
        date_text = event["date"].strftime("%A, %d %B %Y")
        details = (
            f"{event['title']}\n{date_text} at {event['time']}\n"
            f"{event['venue']} · {event['organiser']}\n\n{event['description']}"
        )
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Event details"),
            content=ft.Text(details, selectable=True),
            scrollable=True,
            actions=[ft.TextButton("Close", on_click=lambda _: page.pop_dialog())],
        ))

    def event_row(event):
        day = event["date"]
        date_column = ft.Column([
            ft.Text(day.strftime("%b"), size=14, color=MUTED),
            ft.Text(str(day.day), size=28, weight=ft.FontWeight.W_600, color=ACCENT),
        ], width=52, spacing=0)
        detail_column = ft.Column([
            ft.Text(event["title"], size=19, weight=ft.FontWeight.W_600, color=INK),
            ft.Text(f"{event['time']} · {event['venue']}", size=15, color=INK),
            ft.Text(f"{event['category']} · {event['organiser']}", size=14, color=MUTED),
            ft.Text(event["description"], size=14, color=MUTED),
        ], expand=True, spacing=4)
        return ft.Container(
            content=ft.Row([
                date_column, detail_column,
                ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, size=20, color=MUTED),
            ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.START),
            padding=ft.Padding(left=4, right=4, top=16, bottom=16),
            border=ft.Border(bottom=ft.BorderSide(1, RULE)),
            ink=True,
            on_click=lambda _: show_event(event),
        )

    def select(key):
        for tab in navigation.controls:
            active = tab.data == key
            tab.style = ft.ButtonStyle(
                bgcolor="#EAE5FF" if active else PAPER,
                color=ACCENT if active else MUTED,
                shape=ft.RoundedRectangleBorder(radius=8),
            )
        label, empty_text = SECTIONS[key]
        heading.value = date.today().strftime("%A, %d %B") if key == "today" else f"{label} events"
        agenda.controls = [event_row(event) for event in groups[key]] or [
            ft.Text(empty_text, size=16, color=MUTED),
        ]

    def change_section(event):
        select(event.control.data)
        page.update()

    for key, (label, _) in SECTIONS.items():
        navigation.controls.append(ft.TextButton(
            f"{label} ({len(groups[key])})", data=key, on_click=change_section,
        ))

    select("today")
    page.add(ft.Container(
        expand=True,
        padding=ft.Padding(left=24, right=24, top=24, bottom=12),
        content=ft.Column([
            ft.Text("Events dashboard", size=32, weight=ft.FontWeight.W_700, color=INK),
            navigation, ft.Divider(height=1, color=RULE), heading, agenda,
        ], spacing=14),
    ))


if __name__ == "__main__":
    ft.run(main)
