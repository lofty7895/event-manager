# Events Manager

A campus events app built with Flet, FastAPI, and Supabase. Students can browse events, organisers can post and manage their own events, and admins can manage events and organisers and import students from CSV or Excel.

## Get started

You need Python 3.14 (the version used for local testing), a fresh hosted Supabase project, and a Google OAuth client.

### 1. Install the app

```bash
git clone https://github.com/lofty7895/event-manager.git
cd event-manager
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. Then install the dependencies:

```bash
python -m pip install -r requirements.txt
```

### 2. Set up Supabase

1. In the fresh project's **SQL Editor**, paste the contents of [`supabase_setup.sql`](supabase_setup.sql) and run it once. This creates the app tables, constraints, row-level security, and the public `event-images` bucket with its upload policy.
2. Add your first administrator in **Table Editor → admins**. Enter a display name and the email address of the Google account you will use. The setup script starts with empty app tables.
3. Enable Google in **Authentication → Sign In / Providers**. Add the Supabase callback URL shown there to your Google OAuth client's authorized redirect URIs, then enter the client ID and secret in Supabase. Follow the [Supabase Google OAuth guide](https://supabase.com/docs/guides/auth/social-sign-in/auth-google).
4. In Supabase **Authentication → URL Configuration**, set the Site URL to your backend's base URL and allow `http://localhost:8000/auth/callback?login_id=*` for a local backend. For a hosted backend, allow the same callback pattern on its HTTPS URL. The app includes a different `login_id` for each sign-in. See the [Supabase redirect URL guide](https://supabase.com/docs/guides/auth/redirect-urls).

The browser uses Google to sign in. The backend then checks the Google email against `admins`, `organisers`, and `students`, in that order. Use **Accounts → Manage organisers** to add organisers and **Accounts → Import students** to add students. Student import accepts `.csv`, `.xlsx`, and `.xls` files with a `name` and `email` header row. Excel imports use the first sheet.

### 3. Configure the environment

Copy [`.env.example`](.env.example) to `.env` and replace the placeholders.

| Variable | Value |
| --- | --- |
| `SUPABASE_URL` | Your Supabase project URL. |
| `SUPABASE_SERVICE_KEY` | Your server-side Supabase service-role key. |
| `USER` | Database username from **Connect → Transaction pooler**, usually `postgres.<project-ref>`. |
| `HOST` | Host from the same pooler connection string. The backend uses port `6543` and database `postgres`. |
| `DATABASE_PASSWORD` | Your Supabase database password. |
| `API_URL` | URL the Flet app uses to call FastAPI. |

For local setup, you can omit `BACKEND_URL` from `.env`. The backend defaults to `http://localhost:8000` for OAuth callback URLs.

Keep `.env` private. When running the desktop frontend separately from the backend, the frontend only needs `API_URL` and `SUPABASE_URL`. On systems where the shell already sets `USER`, clear it for the backend process or set it to the pooler username. An inherited environment value takes precedence over `.env`.

### 4. Run locally

Start the backend, then launch the desktop app from another terminal:

```bash
python -m uvicorn backend:app --port 8000
```

```bash
python frontend.py
```

If your shell overrides `USER`, run `env -u USER python -m uvicorn backend:app --port 8000` in Bash to let the backend load the value from `.env`. API documentation is available at [localhost:8000/docs](http://localhost:8000/docs).

## Deploy the backend

Install the same requirements on your host and set the backend environment variables there. Start FastAPI with **one worker**, because the Google sign-in flow stores pending sign-ins in the backend process:

```bash
python -m uvicorn backend:app --host 0.0.0.0 --port 8000 --workers 1
```

Use the port assigned by your hosting provider if it differs. Set `BACKEND_URL` in the hosted backend's environment to the service's public HTTPS URL, allow its callback URL in Supabase, and point the desktop app's `API_URL` to the same HTTPS service.

## Database and access

- Events and organisers have primary keys. The backend retries an ID collision before saving. An organiser with existing events cannot be deleted.
- Student emails are unique regardless of case. Reimporting a CSV or Excel file skips duplicate emails.
- The `event-images` bucket allows JPEG and PNG files up to 5 MB. Images are publicly viewable. Only signed-in admins and organisers can upload, and their uploads must be in a folder named after their Supabase user ID.
- The event-list API is public. Posting, editing, importing students, and managing organisers use backend role checks. Review this visibility before hosting the app with real event data.

## Project layout

| File | Purpose |
| --- | --- |
| `frontend.py`, `account_views.py` | Desktop dashboard and admin screens |
| `backend.py`, `auth.py`, `access.py` | API, Google sign-in flow, and role checks |
| `database_schema.py`, `database_connector.py` | Database mapping and connection |
| `student_import.py` | CSV and Excel parsing and validation |
| `supabase_setup.sql` | Database and Storage setup for a fresh Supabase project |

## License

Released under the [MIT License](LICENSE).
