"""Prepare a private ZIP for the FIRST PythonAnywhere deployment of SheshPortfolio.

Put beside manage.py and run on your PC: python Prepare_Portfolio.py
Uses the standard library only. No uploads, source edits, or database writes
to your project. The ZIP contains your portfolio code and public portfolio
content. Review the published data and source before uploading it privately.
Use the online editor after launch. Do not use this ZIP to replace a live DB.
"""
from contextlib import closing
from pathlib import Path
import os
import re
import sqlite3
import sys
import tempfile
import zipfile

FOLDER = "SheshPortfolio"
SERVER_SETUP = r'''#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"
test -f db.sqlite3 || { echo 'The packaged database is missing.'; exit 1; }
test -f manage.py || exit 1
if [ ! -f .venv/bin/python ]; then
    if command -v virtualenv >/dev/null 2>&1; then
        virtualenv --python=python3.12 .venv
    else
        python3.12 -m venv .venv
    fi
fi
PY="$PWD/.venv/bin/python"
"$PY" -m pip install --no-cache-dir -r requirements.txt Pillow
if [ ! -f .env ]; then
    "$PY" - <<'SETTINGS'
from pathlib import Path
import secrets, getpass
host = getpass.getuser().lower() + ".pythonanywhere.com"
with Path(".env").open("x", encoding="utf-8") as f:
    f.write("DEBUG=0\nSECRET_KEY=" + secrets.token_urlsafe(64) + "\n")
    f.write("ALLOWED_HOSTS=" + host + "\nCSRF_TRUSTED_ORIGINS=https://" + host + "\n")
SETTINGS
fi
chmod 600 .env db.sqlite3
mkdir -p media
# Static file handlers need read access to the two public asset directories only.
umask 022
"$PY" manage.py migrate --noinput
"$PY" manage.py collectstatic --noinput --verbosity 0
"$PY" manage.py check --deploy
"$PY" manage.py shell -v 0 -c '
from django.conf import settings
from django.test import Client
from django.urls import reverse
if settings.DEBUG or not settings.ALLOWED_HOSTS:
    raise SystemExit("Check production environment settings before going live.")
client = Client(HTTP_HOST=settings.ALLOWED_HOSTS[0])
for url in ("/", reverse("project_api"), reverse("admin:login")):
    response = client.get(url, secure=True)
    if response.status_code not in (200,301,302):
        raise SystemExit(f"Check {url}: HTTP {response.status_code}")
    print("Checked", url, response.status_code)
'
echo "Create the new Django admin (use a strong, unique password)."
"$PY" manage.py ensure_owner
printf '\n--- PythonAnywhere > Web > Manual configuration > Python 3.12 ---\n'
echo "Source code and working directory: $PWD"
echo "Virtualenv: $PWD/.venv"
echo "Static files: /static/ -> $PWD/staticfiles"
echo "Public certificate media: /media/ -> $PWD/media"
printf '\nPaste these lines in the WSGI file linked on the Web tab:\n\n'
echo 'import os, sys'
echo "sys.path.insert(0, '$PWD')"
echo "os.environ['DEBUG'] = '0'"
echo 'from config.wsgi import application'
printf '\nEnable Force HTTPS, save and Reload. Your host is:\n'
grep '^ALLOWED_HOSTS=' .env
'''

KEEP = {
    "django_migrations": "", "django_content_type": "", "auth_permission": "",
    "portfolio_editor_profile": "",
    "showcase_article": "WHERE published = 1",
    "showcase_project": "WHERE published = 1",
    "showcase_certificate": "WHERE published = 1",
    "showcase_resume": "WHERE published = 1 ORDER BY uploaded DESC, id DESC LIMIT 1",
    "portfolio_editor_experience": "WHERE published = 1",
    "portfolio_editor_skill": "WHERE published = 1",
    "portfolio_editor_education": "WHERE published = 1",
    "portfolio_editor_extrasection": "WHERE published = 1",
    "portfolio_editor_cover": """WHERE project_id IN (SELECT id FROM showcase_project WHERE published=1)
        OR article_id IN (SELECT id FROM showcase_article WHERE published=1)
        OR certificate_id IN (SELECT id FROM showcase_certificate WHERE published=1)""",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def public_snapshot(source, destination):
    # Build a NEW database. Copy schema, migrations and selected rows only.
    # Auth users, sessions, enquiries and unpublished entries never enter it.
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as old, \
            closing(sqlite3.connect(destination)) as new:
        old.execute("PRAGMA query_only=ON")
        old.execute("BEGIN")
        tables = dict(old.execute("""SELECT name, sql FROM sqlite_master
            WHERE type='table' AND name NOT LIKE 'sqlite_%' AND sql IS NOT NULL"""))
        missing = sorted(set(KEEP) - tables.keys())
        require(not missing, "Missing tables: " + ", ".join(missing) +
                ". Confirm this is your current SQLite portfolio with the editor installed.")
        for sql in tables.values():
            new.execute(sql)
        for name, clause in KEEP.items():
            rows = old.execute(f'SELECT * FROM "{name}" {clause}')
            params = ", ".join("?" for _ in rows.description)
            new.executemany(f'INSERT INTO "{name}" VALUES ({params})', rows)
        for (sql,) in old.execute("SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL"):
            new.execute(sql)
        new.commit()
        require(new.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "Database integrity check failed.")
        require(new.execute("PRAGMA foreign_key_check").fetchone() is None,
                "A custom model depends on private data. Review foreign keys before deploying.")
        for table in ("showcase_project","showcase_article","showcase_certificate","showcase_resume"):
            print(table, new.execute("SELECT count(*) FROM "+table).fetchone()[0])
        fields = {r[1] for r in new.execute("PRAGMA table_info(showcase_certificate)")}
        if "document" in fields:
            return {s for (s,) in new.execute("SELECT document FROM showcase_certificate") if s}
        return set()


def files(root, docs):
    for name in ("manage.py", "requirements.txt"):
        yield root / name
    static_types = {".css",".js",".jpg",".jpeg",".png",".webp",".svg",".ico",".woff",".woff2",".ttf"}
    for name in ("config", "showcase", "portfolio_editor"):
        for path in (root / name).rglob("*"):
            parts = path.relative_to(root).parts
            if any(part.startswith(".") or part in ("__pycache__","tests","venv","node_modules") for part in parts):
                continue
            if not path.is_file() or path.is_symlink():
                continue
            if path.suffix == ".py" and not path.name.startswith("test"):
                yield path
            elif "templates" in parts and path.suffix == ".html":
                yield path
            elif "static" in parts and path.suffix.lower() in static_types:
                yield path
    media = (root / "media").resolve()
    for name in sorted(docs):
        path = (media / name).resolve()
        require(path.is_relative_to(media) and path.is_file() and
                path.suffix.lower() in {".png",".jpg",".jpeg",".webp",".pdf"},
                "Check this public certificate file: " + name)
        yield path


def main():
    root = Path(__file__).resolve().parent
    for name in ("manage.py","db.sqlite3","showcase/management/commands/ensure_owner.py","config/settings.py","config/wsgi.py","requirements.txt",
                 "showcase/models.py","portfolio_editor/templates/showcase/index.html"):
        require((root / name).is_file(), f"{name} missing. Place Prepare_Portfolio.py beside manage.py.")
    env_file = root / ".env"
    env = env_file.read_text(encoding="utf-8-sig") if env_file.exists() else ""
    require(not os.getenv("POSTGRES_DB") and not re.search(
        r"(?m)^\s*(?:export\s+)?POSTGRES_DB[ \t]*=[ \t]*[^#\s]+", env),
        "This helper expects local SQLite. Check POSTGRES_DB if you use PostgreSQL.")
    settings = (root/"config/settings.py").read_text(encoding="utf-8-sig")
    require("portfolio_editor" in settings and "load_dotenv" in settings and "ALLOWED_HOSTS" in settings,
            "Expected the SheshPortfolio editor and environment settings in config/settings.py.")
    output = root.parent / "SheshDeploy.zip"
    require(not output.exists(), "Move or rename the previous ZIP first: " + str(output))
    with tempfile.TemporaryDirectory(dir=root.parent,prefix="private-portfolio-") as tmp:
        clean = Path(tmp) / "db.sqlite3"
        docs = public_snapshot(root / "db.sqlite3", clean)
        staged = Path(tmp) / "SheshDeploy.zip"
        with zipfile.ZipFile(staged,"x",compression=zipfile.ZIP_DEFLATED) as z:
            for path in files(root,docs):
                require(path.resolve().is_relative_to(root), "Unexpected file outside the project: " + str(path))
                z.write(path, FOLDER + "/" + path.relative_to(root).as_posix())
            z.write(clean,FOLDER + "/db.sqlite3")
            z.writestr(FOLDER + "/setup.sh", SERVER_SETUP.replace("\r\n","\n"))
        with zipfile.ZipFile(staged) as z:
            require(z.testzip() is None,"ZIP validation failed.")
        require(staged.stat().st_size < 100*1024*1024, "ZIP exceeds the size for a single web upload.")
        require(not output.exists(), "A file already exists at " + str(output))
        staged.rename(output)
    print("Public certificate files:",len(docs))
    print("Created:",output)
    print("First deployment only. Review the ZIP and upload it privately to PythonAnywhere Files.")
    print("Never publish the ZIP, the database or a .env file on GitHub.")


if __name__=="__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error, zipfile.BadZipFile) as exc:
        sys.exit("Stopped: " + str(exc))
