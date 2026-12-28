# Shesh Kumar Jha · Python Backend Portfolio

## How to Start on Windows

1. Extract the ZIP file and open the **SheshPortfolio** folder. Python 3.12 is recommended. An internet connection is required to install packages for the first time.
2. Double-click **Start_Windows.bat**, or run `py -3 start.py` in the terminal from this folder. If the Python launcher is unavailable, use `python start.py`.
3. On the first run, enter a username, email address, and password. The password characters will not be displayed while typing. No default admin password is created.
4. Keep the terminal open. Open [Portfolio](http://127.0.0.1:8000/) and [Django Admin](http://127.0.0.1:8000/admin/) in your browser. Press Ctrl+C to stop the server.
5. Use the same launcher for subsequent starts. Your data will remain in the local SQLite database.

On macOS or Linux, run `python3 start.py` from the project folder. The launcher creates a local virtual environment and applies migrations. For public deployment, follow the separate steps below.

## Updating Content Without Code Changes

Log in to the admin panel and choose one of the sections below. Refresh the website to view changes.

| Admin section    | Instructions                                                                                                                                                                                     |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Projects         | Under **Add project**, enter the title, summary, comma-separated skills, and illustration. The challenge, solution, example, GitHub, and demo links are optional. Select **Published** and save. |
| Blog posts       | Enter the topic, title, summary, and body. Separate paragraphs with a blank line. A code snippet is optional. Select **Published** and save.                                                     |
| Certifications   | Enter the course, issuer, optional date, verification URL, and upload a public certificate PDF or image. Select **Published**.                                                                   |
| Résumés          | Under **Add résumé**, enter a label and upload a password-free PDF up to 5 MB. Select **Published** and save. The latest published PDF will be available through the hero button.                |
| Contact messages | Read visitor messages and select **Handled** after replying. Email delivery status is also displayed in this section.                                                                            |

A smaller number in **Position** appears first. Leave **Published** unchecked for drafts. Unpublishing the latest PDF restores the previous published copy. If all PDFs are unpublished, the website displays its built-in printable résumé. The original application PDF is not included in this package. Review personal details in your public PDF before uploading it.

## Using the API Demo

In the **API demo** section, search for `FastAPI`, then select **Run request**. The starter data contains two matching projects. Searching for `Qdrant` returns one result, while `NoMatchingSkill` returns zero. Use **Show all projects** to display the complete published list. Use **Open JSON** to view the raw response in the browser.

- [All published projects](http://127.0.0.1:8000/api/projects/)
- [Search for FastAPI](http://127.0.0.1:8000/api/projects/?q=FastAPI)

Search checks the title, summary, and technologies. The query is limited to 80 characters. Draft projects, email addresses, and contact messages are not included in this API.

## Contact Form and Email

By default, messages are saved under **Contact messages**. Use your SMTP provider's details to enable actual notifications.

1. Copy `.env.example` in the project folder and rename the copy to `.env`.
2. Fill in `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and `DEFAULT_FROM_EMAIL` according to your provider. Use the SMTP credentials supplied by the provider. The receiving address is configured with `CONTACT_TO`, and the sender must be authorized by the provider.
3. For STARTTLS, the usual settings are port 587, `EMAIL_USE_TLS=1`, and `EMAIL_USE_SSL=0`. If the provider requires implicit TLS, use its port with `EMAIL_USE_TLS=0` and `EMAIL_USE_SSL=1`.
4. Restart the server and send a test inquiry from your own address. In the admin panel, **Email accepted** means that the SMTP backend accepted the notification. Check inbox delivery separately.
5. If **Saved only** or **Delivery failed** is shown, verify the settings. Select the message and run the **Retry unsent notifications** action. The notification's Reply-To address is the visitor's validated email address.

Do not upload credentials, private PDFs, the SQLite database, or the development key to GitHub. The form uses CSRF validation, one hidden spam field, and a local limit of five accepted submissions per IP address every 10 minutes. Configure per-client limits at the gateway in production when using multiple workers or proxies. The local cache is separate for each process.

## Offline Preview

Open `Portfolio_Preview.html` directly in Chrome. The theme, projects, articles, sample search, and printable résumé work offline. The Contact button opens an email draft. The live API, admin login, uploaded PDFs, and message storage are provided by the Django application.

The offline preview is a snapshot. After editing content in the admin panel, run the following command from the project folder to create a new snapshot. It replaces the existing preview.

```powershell
.\.venv\Scripts\python.exe manage.py export_preview
```

Uploaded certificate PDFs and images are served from `/media/` on the live site. When creating the offline preview, published certificate files are embedded in the HTML. In production, place `MEDIA_ROOT` on persistent storage and configure a web server or storage service to serve `MEDIA_URL`. For embedded PDFs, allow `X-Frame-Options: SAMEORIGIN` on media responses.

## Commands and Troubleshooting

If port 8000 is busy, stop the launcher with Ctrl+C and run this command. Also use port 8001 in the browser URL.

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

Use your actual username to reset the password.

```powershell
.\.venv\Scripts\python.exe manage.py changepassword YOUR_USERNAME
```

If you prefer manual setup, run these commands from the project folder.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Run tests with `.\.venv\Scripts\python.exe manage.py test`. Tests use an isolated database and an in-memory email backend.

## Public Hosting

The local address runs on your computer. The full version requires Python WSGI hosting, a persistent database, and HTTPS. You can share the offline HTML preview through static hosting, but it will not include Django Admin or server-side features.

Before publishing, review your profile photo, email address, project descriptions, articles, and verification links. Do not make company private code, logs, or customer records public. This project uses SQLite for the local demo. For PostgreSQL in production, install `production.txt` and configure `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`, and `POSTGRES_SSLMODE`. Running migrations on a new database creates starter content. Local changes and admin accounts are not transferred automatically.

In your host environment, set `DEBUG=0`, a unique long random `SECRET_KEY`, `ALLOWED_HOSTS` with the exact hostname, and, where required, `CSRF_TRUSTED_ORIGINS` with the HTTPS origin. Use `TRUST_HTTPS_PROXY=1` only when a trusted proxy removes the incoming forwarding header and sets the HTTPS value itself. WhiteNoise serves static assets. Maintain regular database backups and delete outdated contact messages.

Django deployment checks may report HSTS warnings W005 and W021 for subdomains and preloading. These options are disabled by default. Verify HTTPS support for your domain and all subdomains before enabling these settings.

Run these commands for the build and release process on a Linux host.

```bash
python -m pip install -r production.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py check --deploy
```

Run `python manage.py createsuperuser` once from the server console. You can use Gunicorn to start the application.

```bash
gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}"
```

[The Django deployment guide](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) and [email configuration documentation](https://docs.djangoproject.com/en/5.2/topics/email/) are useful while configuring the host.

## Code Map

- `config/settings.py` contains database, email, and environment settings.
- `showcase/models.py`, `admin.py`, and `forms.py` handle content management and validation.
- `showcase/views.py` contains the home page, API, PDF, and contact endpoints.
- `showcase/templates/showcase/` contains the portfolio HTML and built-in résumé.
- `showcase/static/showcase/` contains the photo, CSS, and JavaScript.
- `showcase/migrations/0002_portfolio_content.py` contains starter projects, articles, and certificates. Use the admin panel to update the data.
