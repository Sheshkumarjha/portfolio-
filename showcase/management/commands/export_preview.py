import base64
import mimetypes
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.template.loader import render_to_string
from showcase.forms import ContactForm
from showcase.views import public_context, project_data


class Command(BaseCommand):
    help = "Create a portable HTML snapshot of published items. Uploaded PDFs and messages stay private."

    def add_arguments(self, parser):
        parser.add_argument("output", nargs="?", default="Portfolio_Preview.html")

    def handle(self, *args, **options):
        target = Path(options["output"])
        if target.suffix.lower() != ".html":
            raise CommandError("Choose an .html file")
        assets = settings.BASE_DIR / "showcase" / "static" / "showcase"
        data = public_context()
        for certificate in data["certificates"]:
            certificate.offline_document = ""
            if certificate.document:
                content_type = mimetypes.guess_type(certificate.document.name)[0]
                if not content_type or not content_type.startswith("image/"):
                    if content_type != "application/pdf":
                        raise CommandError(f"Cannot embed certificate file: {certificate.document.name}")
                with certificate.document.open("rb") as document_file:
                    encoded = base64.b64encode(document_file.read()).decode("ascii")
                certificate.offline_document = f"data:{content_type};base64,{encoded}"
        data.update(
            offline=True, form=ContactForm(), has_resume=False,
            demo_records=[project_data(row) for row in data["projects"]],
            portrait="data:image/webp;base64," + base64.b64encode((assets / "headshot.webp").read_bytes()).decode(),
            embedded_css=(assets / "portfolio.css").read_text(encoding="utf-8"),
            embedded_js=(assets / "portfolio.js").read_text(encoding="utf-8"),
        )
        output = render_to_string("showcase/index.html", data)
        target.write_text(output, encoding="utf-8")
        self.stdout.write(f"Saved {target}")
