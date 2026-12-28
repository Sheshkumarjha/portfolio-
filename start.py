"""Local development launcher. Run from a terminal with Python 3.11 or newer."""
import os
import subprocess
import sys
import venv
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV = BASE / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def invoke(*args):
    subprocess.run([str(PYTHON), *args], cwd=BASE, check=True)


def main():
    if sys.version_info < (3, 11):
        sys.exit("Please use Python 3.11 or newer. Python 3.12 is recommended.")
    if not PYTHON.exists():
        print("Creating the project virtual environment...", flush=True)
        venv.create(ENV, with_pip=True)
    marker = ENV / "installed-requirements.txt"
    requirements = (BASE / "requirements.txt").read_bytes()
    if not marker.is_file() or marker.read_bytes() != requirements:
        invoke("-m", "pip", "install", "-r", "requirements.txt", "--disable-pip-version-check")
        marker.write_bytes(requirements)
    invoke("manage.py", "migrate", "--noinput")
    invoke("manage.py", "check")
    if "--check" in sys.argv:
        return
    invoke("manage.py", "ensure_owner")
    print("\nWebsite     http://127.0.0.1:8000/\nAdmin       http://127.0.0.1:8000/admin/\n"
          "Press Ctrl+C to stop.\n", flush=True)
    invoke("manage.py", "runserver", "127.0.0.1:8000")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped.")
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
