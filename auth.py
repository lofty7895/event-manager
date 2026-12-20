import os
import html
import time
from typing import Optional
from dotenv import load_dotenv
from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
from supabase import create_client, ClientOptions
from pydantic import BaseModel
from access import role_of_email

load_dotenv()
router=APIRouter(prefix="/auth")
URL=os.getenv("SUPABASE_URL")
KEY=os.getenv("SUPABASE_SERVICE_KEY")
BACKEND=os.getenv("BACKEND_URL","http://localhost:8000")
PENDING_TTL=300

shared_client=create_client(URL, KEY)
pending={}

def cleanup():
    now=time.time()
    for key in [k for k,v in pending.items() if now -v["created"]>PENDING_TTL]:
        pending.pop(key,None)


def new_client():
    return create_client(URL,KEY,options=ClientOptions(flow_type="pkce"))

@router.get("/login")
def login(login_id: str):
    cleanup()
    client=new_client()
    res=client.auth.sign_in_with_oauth({
        "provider":"google",
        "options": {"redirect_to": f"{BACKEND}/auth/callback?login_id={login_id}"},
    })
    pending[login_id]={"client":client,"session":None,"error":None,"created":time.time()}
    return RedirectResponse(res.url)

@router.get("/callback")
def callback(login_id:str, code:Optional[str]=None,error_description: Optional[str]=None):
    entry=pending.get(login_id)
    if not entry:
        raise HTTPException(400,"Unknown or expired login")
    if error_description or not code:
        entry["error"]=error_description or "No code returned"
        return HTMLResponse(f"<h3>Login failed: {html.escape(entry['error'])}</h3>")
    try:
        r=entry["client"].auth.exchange_code_for_session({"auth_code":code})
    except Exception as exc:
        entry["error"]=str(exc)
        return HTMLResponse(f"<h3>Login failed: {html.escape(str(exc))}</h3>")

    if not r.user or role_of_email(r.user.email) is None:
        entry["error"]="Authentication Failed"
        return HTMLResponse(
            f"<h3>{html.escape(entry['error'])}</h3>",
            status_code=403
        )
    entry["session"]={
        "access_token": r.session.access_token,
        "refresh_token": r.session.refresh_token,
        "email":r.user.email,
        "name": (r.user.user_metadata or {}).get("full_name","")
    }
    return HTMLResponse("<h3>Signed in. You can close this tab and return to the app.</h3>")

@router.get("/poll/{login_id}")
def poll(login_id:str):
    cleanup()
    entry=pending.get(login_id)
    if not entry:
        raise HTTPException(404,"Unknown login")
    if entry["error"]:
        error=entry["error"]
        del pending[login_id]
        return {"status":"error","detail":error}
    if entry["session"] is None:
        return {"status":"pending"}
    session=entry["session"]
    del pending[login_id]
    return {"status":"ok",**session}

def get_current_user(authorization: str=Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401,"Missing token")
    token=authorization.split(" ",1)[1]
    try:
        res=shared_client.auth.get_user(token)
    except Exception:
        raise HTTPException (401,"Invalid or expired token")
    if not res or not res.user:
        raise HTTPException(401,"Invalid token")
    return res.user


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/refresh")
def refresh_session(data: RefreshRequest):
    try:
        client = create_client(URL, KEY)

        response = client.auth.refresh_session(data.refresh_token)
        if not response.session:
            raise HTTPException(
                status_code=401,
                detail="Session refresh failed"
            )
        if not response.user or role_of_email(response.user.email) is None:
            raise HTTPException(
                status_code=403,
                detail="Authentication failed",
            )

        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "email": response.user.email
        }

    except HTTPException:
        raise
    except Exception as e:
        print("Refresh error:", repr(e))
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token"
        )