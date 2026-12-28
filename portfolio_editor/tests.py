from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.forms.models import model_to_dict
from django.test import TestCase, Client
from django.urls import reverse
from PIL import Image

from showcase.models import Article, Certificate, Project, Resume
from .models import Cover, Education, Experience, Profile, Skill


def test_file(color="green"):
    buf = BytesIO()
    Image.new("RGB", (64, 40), color=color).save(buf, format="PNG")
    return SimpleUploadedFile("photo.png", buf.getvalue(), content_type="image/png")


class EditorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_superuser("testedit", password=None)

    def setUp(self):
        self.client.force_login(self.owner)
        self.public = Client()

    def test_toolbar_permissions(self):
        self.assertNotContains(self.public.get("/"), 'aria-label="Edit portfolio"')
        response = self.client.get("/")
        self.assertContains(response, 'aria-label="Edit portfolio"')
        for model in ("skill", "experience", "education", "profile"):
            url = reverse("admin:portfolio_editor_" + model + "_changelist")
            self.assertEqual(self.public.get(url).status_code, 302)
            self.assertEqual(self.client.get(url).status_code, 200)
        user = get_user_model().objects.create_user("visitor", password=None)
        self.public.force_login(user)
        self.assertNotContains(self.public.get("/"), 'aria-label="Edit portfolio"')
        self.assertEqual(self.public.post(url, {}).status_code, 302)

    def test_profile_change(self):
        person = Profile.objects.get(pk=1)
        url = reverse("admin:portfolio_editor_profile_change", args=[1])
        self.assertContains(self.client.get(url), 'enctype="multipart/form-data"')
        fields = model_to_dict(person)
        fields.update(name="New & Better", greeting="Hello", linkedin="", github="",
                      email="contact@example.org", skills_label="My tools", _save="Save")
        self.assertEqual(self.client.post(url, {**fields, "photo": test_file()}).status_code, 302)
        page = self.public.get("/")
        for check in ["Hello New &amp; Better", "mailto:contact@example.org", "My tools", "data:image/jpeg;base64,"]:
            self.assertContains(page, check)
        self.assertNotContains(page, "GitHub profile")
        person.refresh_from_db()
        before = person.picture
        self.assertTrue(before)
        self.assertEqual(self.client.post(url, fields).status_code, 302)
        person.refresh_from_db()
        self.assertEqual(before, person.picture)
        self.assertEqual(self.client.post(url, {**fields, "remove_photo": "on"}).status_code, 302)
        person.refresh_from_db()
        self.assertFalse(person.picture)
        self.assertContains(self.public.get("/"), "headshot.webp")

    def test_drafts_and_sort(self):
        for name, fields in [
            ("skill", {"skills": "Django, Flask"}),
            ("education", {"institution": "College"}),
            ("experience", {"organization": "Company", "description": "Example", "dates": "2023"}),
        ]:
            add = reverse("admin:portfolio_editor_" + name + "_add")
            for state in ["shown", "draft"]:
                data = dict(fields, title=state + "-" + name, position=0, _save="Save")
                if state == "shown":
                    data["published"] = "on"
                self.assertEqual(self.client.post(add, data).status_code, 302)
            page = self.public.get("/")
            self.assertNotContains(page, "draft-" + name)
            self.assertContains(page, "shown-" + name)
        self.assertEqual(Skill.objects.filter(published=True).first().title, "shown-skill")

    def test_photos(self):
        for model, key in [(Certificate, "certificate"), (Article, "article"), (Project, "project")]:
            row = model.objects.filter(published=True).first()
            url = reverse("admin:showcase_" + key + "_change", args=[row.pk])
            fields = {k: v for k, v in model_to_dict(row).items() if v is not None}
            fields.update(published="on", _save="Save")
            self.assertEqual(self.client.post(url, dict(fields, photo=test_file())).status_code, 302)
            photo = Cover.objects.get(**{key: row})
            link = reverse("portfolio_photo", args=[photo.pk])
            self.assertContains(self.public.get("/"), link)
            self.assertEqual(self.public.get(link)["Content-Type"], "image/jpeg")
            self.assertContains(self.client.get(url), "data:image/jpeg;base64,")
            self.assertEqual(self.client.post(url, fields).status_code, 302)
            self.assertEqual(self.public.get(link).content, photo.picture)
            self.assertEqual(self.client.post(url, dict(fields, photo=test_file("red"))).status_code, 302)
            self.assertNotEqual(self.public.get(link).content, photo.picture)
            fields.pop("published")
            self.assertEqual(self.client.post(url, fields).status_code, 302)
            self.assertEqual(self.public.get(link).status_code, 404)
            self.assertNotContains(self.public.get("/"), link)
            self.assertEqual(self.client.post(url, dict(fields, remove_photo="on")).status_code, 302)
            self.assertFalse(Cover.objects.filter(pk=photo.pk).exists())

    def test_invalid_photo(self):
        url = reverse("admin:showcase_certificate_add")
        data = dict(title="Broken", issuer="Test", position=1, _save="Save",
                    photo=SimpleUploadedFile("evil.png", b"<script>bad</script>"))
        self.assertContains(self.client.post(url, data), "Use a valid PNG")
        self.assertFalse(Certificate.objects.filter(title="Broken").exists())

    def test_links_and_templates(self):
        out = self.public.get("/").content.decode()
        for identifier in ["ff80a28244382c21", "1553366e3eff8c05", "ac1eab3c0173db5a"]:
            self.assertEqual(out.count(identifier), 1)
        self.assertNotIn("{%", out)
        self.assertNotIn("{{", out)
        if Resume.objects.filter(published=True).exists():
            self.assertIn("View Resume", out)
            self.assertIn("Download Resume", out)
            self.assertTrue(self.client.get("/resume/")["Content-Disposition"].startswith("attachment"))
            self.assertTrue(self.client.get("/resume/?view=1")["Content-Disposition"].startswith("inline"))

    def test_contact_profile_content_renders(self):
        response = self.public.get("/")
        self.assertContains(response, "Get in touch.")
        self.assertContains(response, "mailto:kumarjhashesh@gmail.com")
        self.assertContains(response, "Have a Python role or a backend project in mind?")

    def test_hero_contact_button_replaces_resume_and_social_actions(self):
        html = self.public.get("/").content.decode()
        hero = html.split('<figure class="portrait"', 1)[0]
        contact = html.split('<footer id="contact">', 1)[1]

        self.assertIn('href="#contact">View Contact</a>', hero)
        self.assertNotIn("View projects", hero)
        self.assertNotIn("View Resume", hero)
        self.assertNotIn("Download Resume", hero)
        self.assertNotIn("GitHub profile", hero)
        self.assertNotIn("LinkedIn profile", hero)
        self.assertIn("Get in touch.", contact)
        self.assertIn("GitHub", contact)
        self.assertIn("LinkedIn", contact)
        if Resume.objects.filter(published=True).exists():
            self.assertIn("View Resume", contact)
            self.assertIn("Download Resume", contact)

    def test_export_with_photo(self):
        cert = Certificate.objects.filter(published=True).first()
        from .admin import encode_photo
        photo = Cover.objects.create(certificate=cert, picture=encode_photo(test_file()))
        with TemporaryDirectory() as folder:
            file = Path(folder) / "preview.html"
            call_command("export_preview", str(file))
            text = file.read_text(encoding="utf8")
            self.assertIn(photo.uri, text)
            self.assertNotIn('aria-label="Edit portfolio"', text)
            self.assertNotIn('/portfolio/photos/', text)

    def test_extra_section(self):
        create = reverse("admin:portfolio_editor_extrasection_add")
        self.assertEqual(self.client.get(create).status_code, 200)
        fields = {"title": "Open source work", "description": "Contributor <test>",
                  "position": "1", "link_text": "Read", "link": "https://example.org/articles",
                  "published": "on", "_save": "Save", "photo": test_file()}
        self.assertEqual(self.client.post(create, fields).status_code, 302)
        page = self.public.get("/")
        self.assertContains(page, "Open source work")
        self.assertContains(page, "Contributor &lt;test&gt;")
        self.assertContains(page, "https://example.org/articles")
        self.assertContains(page, "data:image/jpeg;base64,")
