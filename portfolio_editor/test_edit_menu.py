from datetime import timedelta
from secrets import token_urlsafe
from unittest.mock import patch
from django.contrib.auth import get_user_model, SESSION_KEY
from django.contrib.auth.models import Permission
from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Skill
from .section_access import SECTIONS, DEADLINE


class SessionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pw = token_urlsafe(28)
        cls.owner = get_user_model().objects.create_superuser("testeditorsession", password=cls.pw)
        cls.creds = {"username": cls.owner.username, "password": cls.pw}

    def test_drawer_with_single_login(self):
        home = self.client.get("/")
        self.assertContains(home, 'data-open="editor-drawer"', count=1)
        self.assertNotContains(home, 'id="edit-clock"')
        for section in SECTIONS:
            url = reverse("editor-login", args=[section.key])
            self.assertContains(home, 'href="' + url + '"')
            prompt = self.client.get(url)
            self.assertContains(prompt, 'name="password"')
            self.assertContains(prompt, 'name="username"')
            self.assertIn("no-store", prompt["Cache-Control"])
        login = self.client.post("/edit/skills/", dict(self.creds, next="/admin/auth/user/"))
        self.assertRedirects(login, reverse("admin:portfolio_editor_skill_changelist"))
        deadline = self.client.session[DEADLINE]
        self.assertContains(self.client.get("/"), 'id="edit-clock"', count=1)
        for section in SECTIONS:
            with self.subTest(key=section.key):
                result = self.client.get(reverse("editor-login", args=[section.key]))
                self.assertRedirects(result, section.url())
                self.assertContains(self.client.get(section.url()), 'id="edit-clock"', count=1)
                self.assertEqual(self.client.session[DEADLINE], deadline)
        self.assertRedirects(self.client.get("/edit/administration/"), "/admin/")
        self.assertEqual(self.client.get("/edit/unknown/").status_code, 404)

    def test_fixed_deadline_even_after_edit_and_session_writes(self):
        start = timezone.now().replace(microsecond=0)
        with patch("django.utils.timezone.now", return_value=start):
            self.client.post("/edit/profile/", self.creds)
            saved = self.client.session
            key = saved.session_key
            expected = start + timedelta(minutes=30)
            self.assertEqual(saved.get_expiry_date(), expected)
            self.assertEqual(Session.objects.get(pk=key).expire_date, expected)
        with patch("django.utils.timezone.now", return_value=start + timedelta(minutes=21)):
            state = self.client.session
            state["other_data"] = "A write does not reset the expiry."
            state.save()
            self.assertEqual(Session.objects.get(pk=key).expire_date, expected)
            add = reverse("admin:portfolio_editor_skill_add")
            data = {"title":"Added skill", "skills":"Python", "position":1, "published":"on", "_save":"Save"}
            self.assertRedirects(self.client.post(add, data), reverse("admin:portfolio_editor_skill_changelist"))
            self.assertContains(self.client.get("/"), 'data-left="540000"')
            self.assertEqual(Session.objects.get(pk=key).expire_date, expected)
        with patch("django.utils.timezone.now", return_value=expected - timedelta(seconds=1)):
            self.assertRedirects(self.client.get("/edit/projects/"), reverse("admin:showcase_project_changelist"))
            self.assertContains(self.client.get("/admin/"), 'data-left="1000"')
        with patch("django.utils.timezone.now", return_value=expected):
            self.assertContains(self.client.get("/edit/skills/"), 'name="password"')
            self.assertNotIn(SESSION_KEY, self.client.session)
            self.assertRedirects(self.client.get("/admin/"), "/admin/login/?next=/admin/")
            self.assertNotIn(self.client.post(add, data).status_code, (200, 201))
            self.assertEqual(Skill.objects.filter(title="Added skill").count(),1)
            self.assertNotContains(self.client.get("/"), 'id="edit-clock"')
            self.assertRedirects(self.client.post("/edit/skills/", self.creds), reverse("admin:portfolio_editor_skill_changelist"))
            self.assertEqual(self.client.session.get_expiry_date(), expected+timedelta(minutes=30))

    def test_standard_admin_login_and_manual_sign_out(self):
        start = timezone.now()
        with patch("django.utils.timezone.now",return_value=start):
            self.assertRedirects(self.client.post("/admin/login/", dict(self.creds, next="/admin/")), "/admin/")
            self.assertEqual(self.client.session.get_expiry_date(), start + timedelta(minutes=30))
            self.assertRedirects(self.client.get("/edit/resume/"), reverse("admin:showcase_resume_changelist"))
            self.assertRedirects(self.client.post(reverse("admin:logout"), {"next":"/"}), "/")
            self.assertNotIn(SESSION_KEY, self.client.session)
            self.assertContains(self.client.get("/edit/inbox/"), 'name="password"')

    def test_permissions_still_apply(self):
        for staff, active in [(False, True), (True, False), (True, True)]:
            user = get_user_model().objects.create_user("restricted%s%s" % (staff,active),
                password=self.pw, is_staff=staff, is_active=active)
            creds = dict(self.creds, username=user.username)
            self.assertContains(self.client.post("/edit/skills/", creds), 'role="alert"')
            self.assertNotIn(SESSION_KEY, self.client.session)
        user.user_permissions.add(Permission.objects.get(codename="change_skill"))
        self.assertRedirects(self.client.post("/edit/skills/", creds), reverse("admin:portfolio_editor_skill_changelist"))
        self.assertNotContains(self.client.get("/"), 'href="/edit/projects/"')
        self.assertEqual(self.client.get("/edit/projects/").status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:showcase_project_changelist")).status_code, 403)
        self.assertRedirects(self.client.get("/edit/skills/"), reverse("admin:portfolio_editor_skill_changelist"))

    def test_login_csrf_and_bad_password(self):
        c = Client(enforce_csrf_checks=True)
        c.get("/edit/skills/")
        self.assertEqual(c.post("/edit/skills/", self.creds).status_code, 403)
        data = dict(self.creds, csrfmiddlewaretoken=c.cookies["csrftoken"].value)
        self.assertContains(c.post("/edit/skills/", dict(data,password="wrong")), 'role="alert"')
        self.assertNotIn(SESSION_KEY, c.session)
        self.assertRedirects(c.post("/edit/skills/", data), reverse("admin:portfolio_editor_skill_changelist"))

    def test_old_login_without_deadline_must_reauthenticate(self):
        self.client.force_login(self.owner)
        state = self.client.session
        state.pop(DEADLINE,None)
        state["portfolio_editor_quick_edit"] = {"key":"projects"}
        state.set_expiry(None)
        state.save()
        self.assertContains(self.client.get("/edit/skills/"), 'name="password"')
        self.assertNotIn(SESSION_KEY, self.client.session)
