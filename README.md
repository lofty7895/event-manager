# Events Manager

A campus events app built with Flet, FastAPI, and Supabase. Students can browse events, organisers can post and manage their own events, and admins can manage events and organisers and import students from CSV or Excel.

## See Events Manager in action

Want a tour before you install the app? **[Watch my Events Manager demo on YouTube](https://youtu.be/Xe6U73GvdBY)** to see how it works on campus.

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

### 3. Set up Google OAuth

Events Manager opens Google sign-in in the browser. Google returns the browser to Supabase Auth, which then redirects it to the FastAPI callback. Each dashboard needs its own redirect URL.

1. In your hosted Supabase project, open **Authentication → Sign In / Providers → Google** and copy the callback URL displayed there. For a standard hosted project it looks like `https://<project-ref>.supabase.co/auth/v1/callback`.
2. In the Google Cloud Console, open **Google Auth Platform** for your project. Complete **Branding** and choose the audience under **Audience**. For an external app in Testing, add the Google account you plan to use under **Test users**. [Google consent screen setup](https://developers.google.com/workspace/guides/configure-oauth-consent)
3. Open **Google Auth Platform → Clients → Create client** and choose **Web application**. Under **Authorized redirect URIs**, paste the Supabase callback URL from step 1 exactly as shown. [Google OAuth client setup](https://developers.google.com/workspace/guides/create-credentials)
4. Copy the Google **Client ID** and **Client secret** into the Google provider settings in Supabase, enable the provider, and save. Supabase stores these credentials for the app. [Supabase Google provider setup](https://supabase.com/docs/guides/auth/social-sign-in/auth-google)
5. In Supabase **Authentication → URL Configuration**, set **Site URL** to the FastAPI base URL and add the matching entry to **Redirect URLs**. The wildcard in the callback entry accommodates the unique `login_id` generated for each sign-in. [Supabase redirect URL settings](https://supabase.com/docs/guides/auth/redirect-urls)

| FastAPI environment | Site URL / `BACKEND_URL` | Supabase Redirect URLs entry |
| --- | --- | --- |
| Local | `http://localhost:8000` | `http://localhost:8000/auth/callback?login_id=*` |
| Hosted | `https://events-api.example.com` | `https://events-api.example.com/auth/callback?login_id=*` |

Replace the hosted example with your backend's public HTTPS URL. Use the same scheme, host, and port in `BACKEND_URL` and the Supabase redirect entry.

The backend checks the Google account's email against `admins`, `organisers`, and `students`, in that order. Add organisers through **Accounts → Manage organisers** and students through **Accounts → Import students**. Student import accepts UTF-8 CSV and Excel files (`.xlsx` and `.xls`) with one `name` column and one `email` column in the first row. For Excel, use the first sheet.

### 4. Configure the environment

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

### 5. Run locally

Start the backend, then launch the desktop app from another terminal:

```bash
python -m uvicorn backend:app --port 8000
```

```bash
python frontend.py
```

If your shell overrides `USER`, run `env -u USER python -m uvicorn backend:app --port 8000` in Bash to let the backend load the value from `.env`. API documentation is available at [localhost:8000/docs](http://localhost:8000/docs).

### Check Google sign-in

Click **Sign in with Google** and use the address you added to the `admins` table. After Google completes sign-in, the browser should show a confirmation and the desktop app should open the dashboard.

- **Google shows `redirect_uri_mismatch`**. Compare the Google client's authorized redirect URI with the callback copied from the Supabase Google provider page.
- **The browser lands on the backend root or the callback is unreachable**. Check the Supabase **Redirect URLs** entry and make sure `BACKEND_URL` points to the running FastAPI service.
- **Google sign-in succeeds but Events Manager denies access**. Check that the selected Google email is present in an app role table.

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
