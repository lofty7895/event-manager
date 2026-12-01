import keyring

SERVICE = "events-manager"
ACCOUNT = "refresh-token"



def save_refresh_token(token: str) -> None:
    try:
        keyring.set_password(SERVICE, ACCOUNT, token)
    except Exception as exc:
        print(f"Could not save the session: {exc}")


def load_refresh_token():
    try:
        value = keyring.get_password(SERVICE, ACCOUNT)
        return value
    except Exception as exc:
        print(f"Could not read the saved session: {exc}")
        return None


def clear_refresh_token() -> None:
    try:
        keyring.delete_password(SERVICE, ACCOUNT)
    except Exception:
        pass
