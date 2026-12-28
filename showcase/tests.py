from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from pypdf import PdfWriter

from .models import Article, Certificate, Enquiry, Project, Resume


def pdf_file(title):
    pdf = PdfWriter()
    pdf.add_blank_page(width=200, height=300)
    pdf.add_metadata({"/Title": title})
    buf = BytesIO()
    pdf.write(buf)
    return SimpleUploadedFile("cv.pdf", buf.getvalue(), content_type="application/pdf")


class PortfolioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(username="testowner", password=None)

    def setUp(self):
        cache.clear()

    def test_home(self):
        r = self.client.get("/")
        self.assertContains(r, "Shesh Kumar Jha")
        self.assertContains(r, "Read case study", count=3)
        self.assertContains(r, "Intellipaat")
        self.assertContains(r, "Technical blog")
        self.assertContains(r, "Print / Save as PDF")

    def test_home_does_not_render_template_tags(self):
        response = self.client.get("/")
        self.assertNotContains(response, "{% include")
        self.assertNotContains(response, "{% elif")

    def test_anon_admin_denied(self):
        self.assertRedirects(self.client.get("/admin/"), "/admin/login/?next=/admin/")
        self.assertEqual(self.client.get("/admin/showcase/enquiry/").status_code, 302)

    def test_admin_content_screens(self):
        self.client.force_login(self.admin)
        for name in ("project", "article", "certificate", "resume", "enquiry"):
            self.assertEqual(self.client.get(reverse(f"admin:showcase_{name}_changelist")).status_code, 200)
            if name != "enquiry":
                self.assertEqual(self.client.get(reverse(f"admin:showcase_{name}_add")).status_code, 200)

    def test_admin_adds_and_publishes_project(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("admin:showcase_project_add"), {
            "title": "Team demo", "position": 1, "stack": "Python, Django", "summary": "Assign tasks",
            "illustration": "api", "published": "on", "_save": "Save",
        })
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        self.assertContains(self.client.get("/"), "Team demo")
        self.assertEqual(self.client.get("/api/projects/?q=assign").json()["count"], 1)

    def test_certificate_pdf_upload_renders_live_and_in_offline_preview(self):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            self.client.force_login(self.admin)
            response = self.client.post(reverse("admin:showcase_certificate_add"), {
                "title": "PDF certificate",
                "issuer": "Test issuer",
                "issued": "2026-12-22",
                "position": 1,
                "published": "on",
                "document": pdf_file("certificate"),
                "_save": "Save",
            })
            self.assertEqual(response.status_code, 302)
            certificate = Certificate.objects.get(title="PDF certificate")
            self.client.logout()

            page = self.client.get("/")
            self.assertEqual(page.headers["X-Frame-Options"], "SAMEORIGIN")
            self.assertContains(page, f'src="{certificate.document.url}"')
            self.assertContains(page, "Certificate PDF: PDF certificate")
            with TemporaryDirectory() as output_dir:
                preview = Path(output_dir) / "preview.html"
                call_command("export_preview", str(preview))
                source = preview.read_text(encoding="utf-8")
            self.assertIn("data:application/pdf;base64,", source)
            self.assertNotIn(certificate.document.url, source)

    def test_no_public_drafts(self):
        Project.objects.create(title="secret-project", summary="Hidden", stack="Hidden")
        Article.objects.create(title="secret-article", topic="Test", summary="Hidden", body="Hidden")
        Certificate.objects.create(title="secret-cert", issuer="Test")
        for url in ["/", "/api/projects/"]:
            self.assertNotContains(self.client.get(url), "secret-")

    def test_project_search(self):
        self.assertEqual(self.client.get("/api/projects/").json()["count"], 3)
        self.assertEqual(self.client.get("/api/projects/?q=fastAPI").json()["count"], 2)
        self.assertEqual(self.client.get("/api/projects/?q=Qdrant").json()["count"], 1)
        self.assertEqual(self.client.get("/api/projects/?q=absent12345").json(), {"count":0, "results":[]})
        self.assertEqual(self.client.get("/api/projects/", {"q":"a"*81}).status_code, 400)
        self.assertEqual(self.client.post("/api/projects/").status_code, 405)

    def test_content_escaped(self):
        Article.objects.create(title="<script>ALERT</script>", topic="Code", body="<div>text</div>", published=True)
        r = self.client.get("/")
        self.assertContains(r, "&lt;script&gt;ALERT&lt;/script&gt;")
        self.assertNotContains(r, "<div>text</div>")

    def test_resume_upload_replace_and_restore(self):
        self.assertEqual(self.client.get("/resume/").status_code, 404)
        self.client.force_login(self.admin)
        create = reverse("admin:showcase_resume_add")
        self.assertEqual(self.client.post(create, {"label":"first","upload":pdf_file("one"), "published":"on","_save":"Save"}).status_code, 302)
        first = self.client.get("/resume/")
        self.assertEqual(first["Content-Type"], "application/pdf")
        self.assertContains(self.client.get("/"), "Download résumé")
        self.assertEqual(self.client.post(create, {"label":"second","upload":pdf_file("two"), "published":"on","_save":"Save"}).status_code, 302)
        self.assertNotEqual(first.content, self.client.get("/resume/").content)
        second = Resume.objects.get(label="second")
        update = reverse("admin:showcase_resume_change", args=[second.pk])
        self.assertEqual(self.client.post(update, {"label":"second unpublished","_save":"Save"}).status_code, 302)
        self.assertEqual(first.content, self.client.get("/resume/").content)
        self.assertTrue(Resume.objects.get(pk=second.pk).pdf)
        Resume.objects.update(published=False)
        self.assertEqual(self.client.get("/resume/").status_code, 404)
        self.assertContains(self.client.get("/"), "Print / Save as PDF")

    def test_invalid_resume_never_saved(self):
        self.client.force_login(self.admin)
        create = reverse("admin:showcase_resume_add")
        for name, data in [("file.txt", b"invalid"), ("fake.pdf",b"plain text"), ("big.pdf",b"x"*(5*1024*1024+1))]:
            r = self.client.post(create, {"label":"bad","upload":SimpleUploadedFile(name,data),"_save":"Save"})
            self.assertEqual(r.status_code, 200)
            self.assertFalse(Resume.objects.exists())

    def test_preview_is_public_snapshot(self):
        Project.objects.create(title="private draft", stack="x", summary="test")
        Enquiry.objects.create(name="hidden-contact", email="hidden@example.org", message="Enquiry details")
        with TemporaryDirectory() as temp:
            out = Path(temp) / "preview.html"
            call_command("export_preview", str(out))
            source = out.read_text(encoding="utf-8")
        for private in ("private draft", "hidden-contact", "csrfmiddlewaretoken", "hidden@example.org"):
            self.assertNotIn(private, source)
        self.assertIn("offline-projects", source)
        self.assertIn("data:image/webp;base64", source)
        self.assertNotIn('src="/static/', source)


@override_settings(NOTIFICATIONS_ENABLED=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   CONTACT_TO="owner@example.org", DEFAULT_FROM_EMAIL="contact@example.org")
class ContactTests(TestCase):
    fields = {"name":"Test", "email":"visitor@example.org", "message":"A Django project."}

    def setUp(self):
        cache.clear()

    def test_single_notification_and_redirect(self):
        r = self.client.post("/contact/", self.fields, follow=True)
        self.assertContains(r, "I’ve received your message")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["owner@example.org"])
        self.assertEqual(mail.outbox[0].reply_to, ["visitor@example.org"])
        self.assertEqual(Enquiry.objects.get().notification, "sent")
        self.assertNotContains(self.client.get("/"), "I’ve received your message")

    def test_contact_rejects_invalid_or_bot(self):
        for edits in [{"email":"invalid"}, {"message":"    "}, {"website":"spam"}, {"message":"a"*3001}]:
            self.assertEqual(self.client.post("/contact/", self.fields | edits).status_code,400)
        self.assertFalse(Enquiry.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(NOTIFICATIONS_ENABLED=False)
    def test_local_inbox(self):
        self.assertEqual(self.client.post("/contact/", self.fields).status_code, 302)
        self.assertEqual(Enquiry.objects.get().notification, "saved")
        self.assertEqual(len(mail.outbox), 0)

    @patch("showcase.notifications.EmailMessage.send", side_effect=OSError("simulated error"))
    def test_smtp_failure_keeps_message(self, send):
        with self.assertLogs("showcase.notifications", level="WARNING"):
            self.client.post("/contact/", self.fields)
        self.assertEqual(Enquiry.objects.get().notification, "failed")

    def test_send_limit(self):
        for _ in range(5):
            self.assertEqual(self.client.post("/contact/", self.fields).status_code, 302)
        self.assertEqual(self.client.post("/contact/", self.fields).status_code, 429)
        self.assertEqual(Enquiry.objects.count(), 5)

    def test_csrf_required(self):
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post("/contact/", self.fields).status_code,403)
        c.get("/")
        self.assertEqual(c.post("/contact/", self.fields | {"csrfmiddlewaretoken": c.cookies["csrftoken"].value}).status_code,302)
