import asyncio
import uuid
import webbrowser

import flet as ft
import requests
from session_store import clear_refresh_token, load_refresh_token, save_refresh_token

ACCENT = "#5B4ACB"
ON_ACCENT = "#FFFFFF"
PAGE_BG = "#F6F3FF"
MUTED = "#676781"
ERROR = "#BE185D"
POLL_SECONDS = 120  # how long one attempt waits for the browser sign-in

def _backend_up(api_url):
    try:
        requests.get(f"{api_url}/docs",timeout=1)
        return True
    except requests.RequestException:
        return False



def restore_session(api_url: str):
    """Return the saved session (dict) if the user is still signed in, otherwise None."""
    refresh_token = load_refresh_token()
    if not refresh_token:
        return None
    try:
        r = requests.post(
            f"{api_url}/auth/refresh", json={"refresh_token": refresh_token}, timeout=8
        )
    except requests.RequestException:
        return None  # backend unreachable: keep the saved token for the next launch
    if r.status_code == 200:
        data = r.json()
        save_refresh_token(data["refresh_token"])  
        return data
    if r.status_code in (401,403):
        clear_refresh_token()  


def app_logo():
    return ft.Image(
        src="events-manager-a-symbol-ii-transparent.png",
        width=72,
        height=72,
        fit=ft.BoxFit.CONTAIN,
    )


def show_login(win: ft.Page, api_url: str, on_success, message: str = ""):
    """Draw the login screen. on_success(win, access_token, email) runs after login."""
    win.controls.clear()
    win.overlay.clear()
    win.bgcolor = PAGE_BG

    state = {"attempt": 0}  

    status = ft.Text(
        message,
        size=14,
        color=ERROR if message else MUTED,
        text_align=ft.TextAlign.CENTER,
        selectable=True,
    )

    sign_in = ft.Button(
        content="Sign in with Google",
        height=46,
        style=ft.ButtonStyle(
            bgcolor=ACCENT,
            color=ON_ACCENT,
            overlay_color={"hovered": "#4E3DB8", "pressed": "#4132A0"},
            shape=ft.RoundedRectangleBorder(radius=12),
        ),
    )

    cancel = ft.TextButton(
        content="Cancel",
        visible=False,
        style=ft.ButtonStyle(color="#5141B8", shape=ft.RoundedRectangleBorder(radius=12)),
    )

    def cancel_login(e):
        state["attempt"] += 1  # the running poll loop notices and stops
        cancel.visible = False
        status.color = MUTED
        status.value = "Login cancelled. Click Sign in to try again."
        win.update()

    async def start_login(e):
        if not await asyncio.to_thread(_backend_up,api_url):
            status.color="#BE185D"
            status.value="Server is not running.Please restart the app"
            win.update()
            return
        state["attempt"] += 1
        attempt = state["attempt"]
        login_id = uuid.uuid4().hex
        login_url = f"{api_url}/auth/login?login_id={login_id}"
        
        cancel.visible = True
        status.color = MUTED
        status.value = (
            "Waiting for you to finish in the browser.\n"
            "Closed the tab? Click Sign in again."
        )
        win.update()

        
        if not webbrowser.open(login_url):
            status.value = f"Could not open the browser. Open this link yourself:\n{login_url}"
            win.update()

        for _ in range(POLL_SECONDS):
            await asyncio.sleep(1)
            if state["attempt"] != attempt:
                return  # cancelled, or a newer attempt has taken over
            try:
                r = await asyncio.to_thread(
                    requests.get, f"{api_url}/auth/poll/{login_id}", timeout=5
                )
            except requests.RequestException:
                continue
            if state["attempt"] != attempt:
                return
            if not r.ok:
                continue
            data = r.json()
            if data.get("status") == "ok":
                save_refresh_token(data["refresh_token"])
                on_success(win, data["access_token"], data["email"])
                return
            if data.get("status") == "error":
                show_login(win, api_url, on_success, f"Login failed: {data.get('detail')}")
                return

        if state["attempt"] == attempt:
            show_login(win, api_url, on_success, "Login timed out. Click Sign in to try again.")

    sign_in.on_click = start_login
    cancel.on_click = cancel_login

    side = ft.BorderSide(1, "#E3DFF0")
    card = ft.Container(
        width=420,
        padding=32,
        bgcolor="#FFFFFF",
        border_radius=18,
        border=ft.Border(left=side, top=side, right=side, bottom=side),
        shadow=ft.BoxShadow(
            blur_radius=24,
            color=ft.Colors.with_opacity(0.2, "#6559A8"),
            offset=ft.Offset(0, 8),
        ),
        content=ft.Column(
            [
                app_logo(),
                ft.Text("Events Manager", size=28, weight=ft.FontWeight.W_700, color="#272543"),
                ft.Text("Sign in to see what's happening on campus", size=14, color=MUTED),
                ft.Container(height=8),
                sign_in,
                status,
                cancel,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            tight=True,
            spacing=14,
        ),
    )

    win.add(ft.Container(expand=True, alignment=ft.Alignment(0, 0), content=card))
    win.update()