"""One fixed-duration login for the portfolio drawer and Django administration."""
from dataclasses import dataclass
from datetime import timedelta

from django.contrib.auth import logout
from django.contrib.auth.signals import user_logged_in
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.views import LoginView
from django.dispatch import receiver
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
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
MAX_AGE = 30 * 60
DEADLINE = "portfolio_staff_expires_at"


@receiver(user_logged_in, dispatch_uid="portfolio_editor.fixed_staff_expiry")
def start_staff_session(sender, request, user, **kwargs):
    """A real login starts the clock. Visiting or saving a section never resets it."""
    if request is None or not user.is_active or not user.is_staff:
        return
    end = timezone.now() + timedelta(seconds=MAX_AGE)
    request.session.pop("portfolio_editor_quick_edit", None)
    request.session[DEADLINE] = end.timestamp()
    # A fixed datetime, so subsequent session changes cannot slide the deadline.
    request.session.set_expiry(end)


class SectionGate:
    """Expire old staff sessions and pass remaining server time to the UI."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.editor_remaining_ms = 0
        if request.user.is_authenticated and request.user.is_staff:
            end = request.session.get(DEADLINE)
            left = end - timezone.now().timestamp() if isinstance(end, (int, float)) else 0
            if not request.user.is_active or left <= 0 or left > MAX_AGE:
                # This also drops sessions created before the fixed timer was installed.
                logout(request)
            else:
                request.editor_remaining_ms = max(1, int(left * 1000))
        response = self.get_response(request)
        if request.editor_remaining_ms or request.user.is_authenticated:
            add_never_cache_headers(response)
        return response


class DashboardLogin(LoginView):
    template_name = "portfolio_editor/verify.html"
    authentication_form = AdminAuthenticationForm
    http_method_names = ["get", "post", "head", "options"]
    section = None

    def get_context_data(self, **kwargs):
        return super().get_context_data(section=self.section or {"title": "Django administration"}, **kwargs)

    def get_redirect_url(self):
        # Only use a destination from the server-side menu.
        return ""

    def get_success_url(self):
        return self.section.url() if self.section else reverse("admin:index")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_active and request.user.is_staff:
            if self.section and not self.section.allowed(request.user):
                return HttpResponseForbidden("Your account does not have access to this section.")
            return redirect(self.get_success_url())
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        if self.section and not self.section.allowed(form.get_user()):
            form.add_error(None, _("Your account does not have access to this section."))
            return self.form_invalid(form)
        return super().form_valid(form)


class SectionLogin(DashboardLogin):
    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.section = BY_KEY.get(kwargs["key"])
        if self.section is None:
            raise Http404
