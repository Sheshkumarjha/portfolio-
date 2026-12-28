"""Install only the portfolio Edit drawer and section sign-in changes.

Windows usage: put this file beside manage.py and run python Update_Edit_Menu.py.
Requires the existing Django portfolio_editor add-on. No credentials are stored.
"""
from pathlib import Path
from datetime import datetime
import os
import shutil
import subprocess
import sys
import tempfile

MIDDLEWARE_LINE = 'MIDDLEWARE.append("portfolio_editor.section_access.SectionGate")'
REGISTRATION = '''
# Portfolio editor
INSTALLED_APPS.append("portfolio_editor")
TEMPLATES[0]["DIRS"].insert(0, BASE_DIR / "portfolio_editor" / "templates")
ROOT_URLCONF = "portfolio_editor.urls"
'''
ROUTES = '''
# Edit drawer
from .section_access import SectionLogin, DashboardLogin

urlpatterns = [
    path("edit/administration/", DashboardLogin.as_view(), name="editor-dashboard"),
    path("edit/<slug:key>/", SectionLogin.as_view(), name="editor-login"),
    *urlpatterns,
]
'''
FILES = {
    'section_access.py': r'''"""Entry points for the portfolio drawer. Only existing staff accounts can edit."""
import time
from dataclasses import dataclass
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.views import LoginView
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.cache import add_never_cache_headers
from django.utils.translation import gettext_lazy as _


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    model: str
    icon: str
    permission: str = "change"

    def allowed(self, user):
        app, name = self.model.split(".")
        return user.has_perm(f"{app}.{self.permission}_{name}")

    def url(self):
        prefix = "admin:" + self.model.replace(".", "_")
        if self.key == "profile":
            return reverse(prefix + "_change", args=[1])
        return reverse(prefix + "_changelist")


SECTIONS = (
    Section("profile", "Profile & photo", "portfolio_editor.profile",
            "M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0"),
    Section("skills", "Skills", "portfolio_editor.skill",
            "M8 6l-6 6 6 6 M16 6l6 6-6 6 M14 3l-4 18"),
    Section("experience", "Experience", "portfolio_editor.experience",
            "M3 7h18v14H3z M8 7V3h8v4 M3 12q9 5 18 0 M12 13v3"),
    Section("education", "Education", "portfolio_editor.education",
            "M2 9l10-5 10 5-10 5z M6 11v6q6 5 12 0v-6 M22 9v7"),
    Section("projects", "Projects", "showcase.project",
            "M3 5h7l2 3h9v12H3z M3 11h18"),
    Section("blog", "Blog", "showcase.article",
            "M12 4H4v16h16v-8 M18 2l4 4-11 11H7v-4z M15 5l4 4"),
    Section("certificates", "Certificates", "showcase.certificate",
            "M19 9a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M8 15l-2 7 6-3 6 3-2-7 M9 9l2 2 4-4"),
    Section("resume", "Résumé", "showcase.resume",
            "M5 2h9l5 5v15H5z M14 2v6h5 M9 12h6 M9 16h6"),
    Section("extra", "Extra sections", "portfolio_editor.extrasection",
            "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M17.5 14v7 M14 17.5h7"),
    Section("inbox", "Inbox", "showcase.enquiry",
            "M3 5h18v14H3z M3 6l9 7 9-7", "view"),
)
BY_KEY = {s.key: s for s in SECTIONS}
BY_MODEL = {s.model: s for s in SECTIONS}
GRANT = "portfolio_editor_quick_edit"
MAX_AGE = 30 * 60


class SectionLogin(LoginView):
    """Always render a login form, even if another section was already unlocked."""
    template_name = "portfolio_editor/verify.html"
    authentication_form = AdminAuthenticationForm
    redirect_authenticated_user = False
    http_method_names = ["get", "post", "head", "options"]

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.section = BY_KEY.get(kwargs["key"])
        if self.section is None:
            raise Http404

    def get_context_data(self, **kwargs):
        return super().get_context_data(section=self.section, **kwargs)

    def get_redirect_url(self):
        # Never accept a user-controlled destination, including same-site URLs.
        return ""

    def get_success_url(self):
        return self.section.url()

    def form_valid(self, form):
        user = form.get_user()
        if not self.section.allowed(user):
            form.add_error(None, _("This account cannot edit this section."))
            return self.form_invalid(form)
        response = super().form_valid(form)
        self.request.session[GRANT] = {
            "key": self.section.key,
            "uid": str(user.pk),
            "until": int(time.time()) + MAX_AGE,
        }
        return response


class SectionGate:
    """Limit quick-edit sessions to one section. Normal admin logins stay separate."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(request, "_portfolio_private", False):
            add_never_cache_headers(response)
        return response

    def process_view(self, request, view, args, kwargs):
        grant = request.session.get(GRANT)
        if grant is None:
            return None
        match = request.resolver_match
        # Returning to the site or choosing a section locks the previous grant.
        if match.view_name in ("home", "contact", "editor-login"):
            request._portfolio_private = True
            if grant:
                request.session[GRANT] = {}
            return None
        if match.namespace != "admin":
            return None
        request._portfolio_private = True
        if match.url_name in ("logout", "jsi18n"):
            return None
        model_admin = getattr(view, "model_admin", None)
        section = BY_MODEL.get(model_admin.model._meta.label_lower) if model_admin else None
        if (section and grant.get("key") == section.key
                and grant.get("uid") == str(request.user.pk)
                and grant.get("until", 0) > time.time()
                and request.user.is_active and request.user.is_staff and section.allowed(request.user)):
            return None
        if request.method not in ("GET", "HEAD"):
            return HttpResponseForbidden("Section locked. Sign in again before saving.")
        if section:
            return redirect("editor-login", key=section.key)
        # Other admin functions require the standard admin sign-in.
        return redirect("editor-dashboard")


class DashboardLogin(LoginView):
    """Transition from a scoped login to the original administration site."""
    template_name = "portfolio_editor/verify.html"
    authentication_form = AdminAuthenticationForm
    redirect_authenticated_user = False
    extra_context = {"section": {"title": "Django administration"}}

    def get_redirect_url(self):
        return ""

    def get_success_url(self):
        return reverse("admin:index")

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session.pop(GRANT, None)
        return response
''',
    'templates/showcase/owner_bar.html': r'''{% if not offline %}
{% load edit_sections %}
{% edit_sections as sections %}
<style>
  .edit-fab {
    position:fixed; z-index:8; bottom:calc(1.5rem + env(safe-area-inset-bottom,0px));
    right:clamp(1rem,2.1vw,2rem); display:inline-flex; gap:.54rem; align-items:center;
    min-height:3rem; padding:.68rem 1.16rem; border-radius:2rem;
    color:white; background:#2456db; font-size:1rem; font-weight:650;
    box-shadow:0 6px 20px #122f851f,0 2px 5px #173eaa30; border:1px solid #ffffff36
  }
  .edit-fab:hover { background:#1945bb; transform:translateY(-2px) }
  .edit-fab .icon {width:1.08rem;height:1.08rem}
  #editor-drawer {
    position:fixed; inset:0 0 0 auto; margin:0; border:0; border-radius:1.25rem 0 0 1.25rem;
    width:min(92vw,23.75rem); max-width:none; height:100vh; height:100dvh; max-height:none;
    color:var(--ink); background:var(--paper); overflow:hidden; padding:0;
    box-shadow:-10px 0 56px #0d183628
  }
  #editor-drawer::backdrop {background:rgba(11,23,46,.46);backdrop-filter:blur(2px)}
  .editor-body {display:flex; flex-direction:column; height:100%}
  .editor-head {padding:calc(1.34rem + env(safe-area-inset-top,0px)) 1.3rem 1.2rem 1.45rem; border-bottom:1px solid var(--line)}
  .editor-head h2 {font-size:1.45rem; font-weight:720; letter-spacing:-.04em; line-height:1.28}
  .editor-head .close {display:grid; flex-shrink:0; color:var(--ink)}
  .editor-head p {margin-top:.35rem; color:var(--muted); font-size:.92rem; line-height:1.45}
  .editor-rows {flex:1; padding:.75rem .65rem; overflow-y:auto; overscroll-behavior:contain}
  .editor-entry {display:flex; align-items:center; gap:.8rem; color:var(--ink); padding:.54rem .8rem; min-height:3.32rem; font-size:.97rem; font-weight:590; border-radius:.72rem}
  .editor-entry:hover,.editor-entry:focus-visible {background:var(--light); color:var(--blue)}
  .editor-entry:focus-visible {outline-offset:-2px}
  .editor-entry .marker {display:grid; flex:none; place-items:center; width:2.18rem; height:2.18rem; border-radius:.65rem; color:var(--blue); background:#edf3ff}
  [data-theme=dark] .editor-entry .marker {background:#1d3055}
  .editor-entry .marker svg {width:1.15rem; height:1.15rem}
  .editor-entry .go {margin-left:auto; width:1rem; color:var(--muted)}
  .editor-rows>div:nth-child(5),.editor-rows>div:nth-child(10) {margin-top:.6rem; position:relative}
  .editor-rows>div:nth-child(5)::before,.editor-rows>div:nth-child(10)::before {content:""; position:absolute; left:.8rem; right:.8rem; height:1px; top:-.3rem; background:var(--line)}
  .editor-foot {display:flex; align-items:center; gap:.58rem; padding:1rem 1.4rem calc(1rem + env(safe-area-inset-bottom,0px)); font-size:.87rem; color:var(--muted); border-top:1px solid var(--line)}
  .editor-foot .icon {width:1rem;height:1rem}
  .editor-foot form {margin-left:auto}
  .editor-foot button {font-weight:650; color:var(--blue)}
  @media (prefers-reduced-motion:no-preference) {
    #editor-drawer[open] {animation:enterEditor .19s ease-out}
    @keyframes enterEditor {from {transform:translateX(100%)} to {transform:translateX(0)}}
  }
  @media(max-width:560px) {
    .edit-fab {min-height:2.82rem; padding:.6rem .95rem; bottom:calc(1rem + env(safe-area-inset-bottom,0px))}
    .editor-head {padding:1rem 1.15rem}
    .editor-head h2 {font-size:1.35rem}
    .editor-foot {padding-left:1.1rem;padding-right:1.1rem}
  }
  @media print { .edit-fab,#editor-drawer {display:none!important} }
</style>
<button type="button" class="edit-fab" data-open="editor-drawer" aria-haspopup="dialog" aria-controls="editor-drawer"
  aria-label="{% if request.user.is_active and request.user.is_staff %}Edit portfolio{% else %}Edit portfolio (sign-in required){% endif %}">
  <svg class="icon" aria-hidden="true" viewBox="0 0 24 24" stroke-linejoin="round" stroke-linecap="round">
    <path d="m15 5 4 4M4 16 17 3a2.8 2.8 0 0 1 4 4L8 20l-5 1z"/>
  </svg>
  Edit
</button>
<dialog id="editor-drawer" aria-labelledby="editor-title" aria-describedby="editor-hint">
  <div class="editor-body">
    <div class="editor-head">
      <div class="flex between">
        <h2 id="editor-title">Edit portfolio</h2>
        {% include "showcase/close.html" %}
      </div>
      <p id="editor-hint">Choose a section and sign in to edit it.</p>
    </div>
    <div class="editor-rows" role="list">
      {% for section in sections %}
      <div role="listitem">
        <a class="editor-entry" href="{% url 'editor-login' section.key %}">
          <span class="marker">
            <svg aria-hidden="true" viewBox="0 0 24 24" class="icon" stroke-linecap="round" stroke-linejoin="round"><path d="{{ section.icon }}"/></svg>
          </span>
          {{ section.title }}
          <svg class="icon go" aria-hidden="true" viewBox="0 0 24 24"><path d="m9 5 7 7-7 7"/></svg>
        </a>
      </div>
      {% endfor %}
    </div>
    <div class="editor-foot">
      <svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/></svg>
      Staff access only
      {% if request.user.is_authenticated %}
        <form method="post" action="{% url 'admin:logout' %}">{% csrf_token %}
          <input type="hidden" name="next" value="{% url 'home' %}">
          <button type="submit">Sign out</button>
        </form>
      {% endif %}
    </div>
  </div>
</dialog>
{% endif %}
''',
    'templates/portfolio_editor/verify.html': r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex,nofollow">
  <title>Sign in · {{ section.title }}</title>
  <script>
    try { document.documentElement.dataset.theme = localStorage.getItem("sj-theme") === "dark" ? "dark" : "light"; } catch {}
  </script>
  <style>
    :root { --paper:#fff; --ink:#15223c; --muted:#53627b; --line:#d5deee; --page:#f4f7fc; --blue:#2157e8; --tint:#edf3ff; --alert:#a82333 }
    [data-theme=dark] { color-scheme:dark; --paper:#131f34; --ink:#f1f5ff; --muted:#b4c4de; --line:#354760; --page:#0b1424; --blue:#97b8ff; --tint:#203657; --alert:#ffb6bb }
    * {box-sizing:border-box}
    body {margin:0; font:1rem/1.55 Inter,"Segoe UI",Arial,sans-serif; background:var(--page); color:var(--ink)}
    main {min-height:100vh; min-height:100dvh; display:grid; align-items:center; justify-items:center; padding:1.35rem 1rem 3rem}
    section {width:min(100%,26rem); min-width:0}
    a {display:inline-flex; align-items:center; gap:.4rem; font-size:.92rem; font-weight:600; text-decoration:none; color:var(--muted); margin-bottom:1.18rem}
    a:hover {color:var(--blue)}
    svg {width:1.2rem; height:1.2rem; fill:none; stroke:currentColor; stroke-width:1.8; stroke-linecap:round; stroke-linejoin:round}
    form {padding:clamp(1.4rem,6vw,2.15rem); background:var(--paper); border:1px solid var(--line); border-radius:1.2rem; box-shadow:0 12px 46px #142e6310}
    .identity {display:flex;gap:.68rem; align-items:center;color:var(--blue);font-size:.95rem;font-weight:650}
    .identity span {display:grid;place-items:center;width:2.3rem;height:2.3rem;border-radius:.68rem;background:var(--tint)}
    h1 {font-size:1.85rem; line-height:1.17; letter-spacing:-.04em; margin:1.4rem 0 .5rem}
    p {font-size:.94rem; color:var(--muted); margin:0 0 1.3rem}
    label {display:block; font-weight:610; font-size:.9rem; margin:1.02rem 0 .36rem}
    button,input {font:inherit; color:inherit}
    input {display:block; width:100%; border:1px solid var(--line); background:var(--paper); border-radius:.62rem; min-height:3rem; padding:.68rem .82rem}
    #id_password {padding-right:4.5rem}
    button {border:0; cursor:pointer; font-weight:650}
    .password {position:relative}
    .toggle {position:absolute;top:0;bottom:0;right:0; padding:0 .95rem;color:var(--blue); font-size:.88rem;background:none}
    .submit {display:flex;align-items:center; justify-content:center; gap:.55rem; width:100%; min-height:3.05rem; border-radius:.62rem; margin-top:1.55rem; background:#2157de; color:white}
    .submit:hover {background:#1948be}
    :focus-visible {outline:3px solid var(--blue); outline-offset:2px}
    .errorlist {font-size:.91rem; margin:.6rem 0; color:var(--alert); padding:0; list-style:none}
  </style>
</head>
<body>
  <main>
    <section>
      <a href="{% url 'home' %}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H4m7-7-7 7 7 7"/></svg>Back to portfolio</a>
      <form method="post" id="editor-login" action="{{ request.path }}">
        {% csrf_token %}
        <div class="identity">
          <span><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/></svg></span>
          {{ section.title }}
        </div>
        <h1>Sign in to edit</h1>
        <p>Enter your Django admin username and password to continue.</p>
        {% if form.non_field_errors %}<div role="alert">{{ form.non_field_errors }}</div>{% endif %}
        <label for="{{ form.username.id_for_label }}">Username</label>
        {{ form.username }}{{ form.username.errors }}
        <label for="{{ form.password.id_for_label }}">Password</label>
        <div class="password">
          {{ form.password }}
          <button type="button" class="toggle" id="reveal" aria-controls="id_password" aria-label="Show password" hidden>Show</button>
        </div>
        {{ form.password.errors }}
        <button type="submit" class="submit">Sign in<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg></button>
      </form>
    </section>
  </main>
  <script>
    const toggle = document.querySelector('#reveal');
    const password = document.querySelector('#id_password');
    toggle.hidden = false;
    function showPassword(show) {
      password.type = show ? 'text' : 'password';
      toggle.textContent = show ? 'Hide' : 'Show';
      toggle.setAttribute('aria-label', toggle.textContent + ' password');
    }
    toggle.addEventListener('click', () => showPassword(password.type === 'password'));
    window.addEventListener('pageshow', e => {
      if (e.persisted) { password.value = ''; showPassword(false); }
    });
  </script>
</body>
</html>
''',
    'templatetags/edit_sections.py': r'''from django import template
from ..section_access import SECTIONS

register = template.Library()


@register.simple_tag
def edit_sections():
    return SECTIONS
''',
    'test_edit_menu.py': r'''import secrets
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse
from .models import Skill
from .section_access import SECTIONS, GRANT


class MenuTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = secrets.token_urlsafe(32)
        cls.owner = get_user_model().objects.create_superuser("testeditor", password=cls.password)
        cls.creds = {"username": cls.owner.username, "password": cls.password}

    def test_all_sections_prompt_and_redirect_to_the_right_editor(self):
        home = self.client.get("/")
        self.assertContains(home, 'data-open="editor-drawer"', count=1)
        self.assertNotContains(home, '<aside class="owner-tools"')
        for section in SECTIONS:
            with self.subTest(key=section.key):
                url = reverse("editor-login", args=[section.key])
                self.assertContains(home, 'href="' + url + '"', count=1)
                prompt = self.client.get(url)
                self.assertContains(prompt, 'name="password"')
                self.assertContains(prompt, 'name="username"')
                self.assertNotContains(prompt, self.password)
                self.assertIn("no-store", prompt["Cache-Control"])
                result = self.client.post(url, dict(self.creds, next="/admin/auth/user/"))
                self.assertRedirects(result, section.url())
                self.assertEqual(self.client.session[GRANT]["key"], section.key)
                self.assertContains(self.client.get(url), 'name="password"')
                self.assertRedirects(self.client.get(section.url()), url)
        self.assertEqual(self.client.get("/edit/unknown/").status_code, 404)

    def test_ordinary_admin_session_still_prompts(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get("/edit/profile/"), 'name="password"')
        self.assertContains(self.client.get("/edit/profile/"), 'id="editor-login"')

    def test_session_scoped_to_one_section(self):
        self.assertRedirects(self.client.post("/edit/skills/", self.creds),
                             reverse("admin:portfolio_editor_skill_changelist"))
        self.assertRedirects(self.client.get(reverse("admin:showcase_project_changelist")), "/edit/projects/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get(reverse("admin:showcase_enquiry_changelist")), "/edit/inbox/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/admin/"), "/edit/administration/")
        self.assertEqual(self.client.post(reverse("admin:showcase_project_add"), {}).status_code, 403)
        self.assertRedirects(self.client.post("/edit/administration/", self.creds), "/admin/")
        self.assertNotIn(GRANT, self.client.session)

    def test_save_then_return_to_portfolio_locks_section(self):
        self.client.post("/edit/skills/", self.creds)
        add = reverse("admin:portfolio_editor_skill_add")
        fields = {"title": "New skills", "position": 2, "skills": "Python", "published":"on","_save":"Save"}
        self.assertEqual(self.client.get(add).status_code, 200)
        self.assertRedirects(self.client.post(add, fields), reverse("admin:portfolio_editor_skill_changelist"))
        self.assertContains(self.client.get("/"), "New skills")
        self.assertEqual(self.client.post(add, fields).status_code, 403)
        self.assertEqual(Skill.objects.filter(title="New skills").count(), 1)
        self.assertRedirects(self.client.get(add), "/edit/skills/")

    def test_invalid_credentials_or_insufficient_permissions(self):
        address = "/edit/skills/"
        self.assertContains(self.client.post(address, dict(self.creds, password="bad")), 'role="alert"')
        user = get_user_model().objects.create_user("restricted",password=self.password)
        for staff, active in [(False, True), (True, False), (True, True)]:
            user.is_staff, user.is_active = staff, active
            user.save()
            result = self.client.post(address, dict(self.creds,username=user.username))
            self.assertContains(result, 'role="alert"')
            self.assertNotIn(GRANT, self.client.session)
        user.user_permissions.add(Permission.objects.get(codename="change_skill"))
        self.assertRedirects(self.client.post(address, dict(self.creds, username=user.username)),
                             reverse("admin:portfolio_editor_skill_changelist"))

    def test_login_requires_csrf_even_if_already_signed_in(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.owner)
        url = "/edit/skills/"
        c.get(url)
        self.assertEqual(c.post(url, self.creds).status_code, 403)
        result = c.post(url, dict(self.creds,csrfmiddlewaretoken=c.cookies["csrftoken"].value))
        self.assertRedirects(result, reverse("admin:portfolio_editor_skill_changelist"))
        self.assertEqual(c.post(url, self.creds).status_code, 403)

    def test_expiration_and_logout(self):
        self.client.post("/edit/projects/", self.creds)
        state = self.client.session
        state[GRANT] = {**state[GRANT], "until": 0}
        state.save()
        self.assertRedirects(self.client.get(reverse("admin:showcase_project_changelist")), "/edit/projects/")
        self.assertRedirects(self.client.post(reverse("admin:logout"), {"next": "/"}), "/")
        self.assertNotIn(GRANT, self.client.session)
''',
}


def project_folder():
    for root in [Path(__file__).resolve().parent, Path.cwd().resolve()]:
        if (root / "manage.py").is_file() and (root / "config/settings.py").is_file():
            return root
    raise ValueError("Move this script into the SheshPortfolio folder beside manage.py and run it again.")


def replace(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile("wb", dir=path.parent, delete=False) as f:
        f.write(data)
    temp = Path(f.name)
    try:
        if path.exists():
            shutil.copymode(path, temp)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def install():
    root = project_folder()
    app = root / "portfolio_editor"
    if not all((app / p).is_file() for p in ["apps.py", "urls.py", "models.py",
        "templatetags/portfolio_content.py", "templates/showcase/index.html",
        "templates/showcase/owner_bar.html", "migrations/0003_extrasection.py"]):
        raise ValueError("The portfolio_editor app must be installed beside manage.py first. "
                         "Check that portfolio_editor/apps.py exists without a second nested portfolio_editor folder.")
    index = (app / "templates/showcase/index.html").read_text(encoding="utf-8-sig")
    if "showcase/owner_bar.html" not in index:
        raise ValueError("This custom index does not include showcase/owner_bar.html. No files changed.")
    cfg = root / "config/settings.py"
    urls = app / "urls.py"
    config = cfg.read_text(encoding="utf-8")
    routes = urls.read_text(encoding="utf-8")
    if "portfolio_editor" not in config:
        config += "\n" + REGISTRATION
    if "portfolio_editor.urls" not in config:
        raise ValueError("The project has a custom ROOT_URLCONF. No files changed.")
    if "portfolio_editor.section_access.SectionGate" not in config:
        config += "\n" + MIDDLEWARE_LINE + "\n"
    if 'editor-login' not in routes and 'editor-dashboard' not in routes:
        routes += "\n" + ROUTES
    elif 'editor-login' not in routes or 'editor-dashboard' not in routes or 'section_access' not in routes:
        raise ValueError("Existing custom edit routes were found. No files changed.")
    plan = {app / rel: data.encode("utf8") for rel, data in FILES.items()}
    for target, contents in [(cfg, config), (urls, routes)]:
        if target.read_text(encoding="utf8") != contents:
            raw = target.read_bytes()
            if b"\r\n" in raw:
                contents = contents.replace("\n", "\r\n")
            plan[target] = contents.encode("utf8")
    for path, data in plan.items():
        if not path.resolve().is_relative_to(root):
            raise ValueError("Unexpected file location, installation stopped.")
        if path.suffix == ".py":
            compile(data, str(path), "exec")
    changed = {p: b for p, b in plan.items() if not p.exists() or b != p.read_bytes()}
    if not changed:
        print("The Edit menu is already installed. Start your site with python start.py")
        return
    backups = Path.home() / "PortfolioBackups"
    backups.mkdir(exist_ok=True, mode=0o700)
    backup = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("EditMenu-%Y%m%d-%H%M%S-"), dir=backups))
    print("Project:", root)
    print("Backup:", backup, flush=True)
    for path in changed:
        if path.is_file():
            copy = backup / path.relative_to(root)
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, copy)
    (backup / "changed-files.txt").write_text(
        "\n".join(str(p.relative_to(root)) for p in changed) + "\n", encoding="utf8")
    applied = []
    try:
        for path, contents in changed.items():
            replace(path, contents)
            applied.append(path)
        python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        if python.exists() and subprocess.run(
            [str(python), "-c", "import django, PIL, dotenv, whitenoise, pypdf"],
            cwd=root, env=env, stderr=subprocess.DEVNULL).returncode == 0:
            subprocess.run([str(python), "manage.py", "check"], check=True, cwd=root, env=env)
            verify = ("from django.urls import reverse; from django.template.loader import get_template; "
                      "from django.conf import settings; "
                      "assert 'portfolio_editor.section_access.SectionGate' in settings.MIDDLEWARE; "
                      "reverse('editor-login', args=['skills']); "
                      "get_template('showcase/owner_bar.html'); get_template('portfolio_editor/verify.html')")
            subprocess.run([str(python), "manage.py", "shell", "-c", verify], check=True, cwd=root, env=env)
        else:
            print("The environment needs setup. Make sure requirements.txt includes Pillow before running start.py.")
    except (Exception, KeyboardInterrupt):
        for path in reversed(applied):
            old = backup / path.relative_to(root)
            if old.is_file():
                replace(path, old.read_bytes())
            else:
                path.unlink(missing_ok=True)
        print("Update rolled back. See the error above.")
        raise
    print("Edit menu installed. Run: python start.py")
    print("Open http://127.0.0.1:8000/ and click Edit in the lower right.")


if __name__ == "__main__":
    try:
        install()
    except (Exception, KeyboardInterrupt) as error:
        print("Could not finish.", error)
        sys.exit(1)
