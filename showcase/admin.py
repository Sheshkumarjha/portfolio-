from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import Article, Certificate, Enquiry, Project, Resume
from .forms import CertificateForm, ResumeForm
from .notifications import notify_owner


class PublicAdmin(admin.ModelAdmin):
    list_display = ["title", "position", "published"]
    list_editable = ["position", "published"]
    list_filter = ["published"]
    search_fields = ["title"]


@admin.register(Project)
class ProjectAdmin(PublicAdmin):
    search_fields = ["title", "stack", "summary"]
    fields = ["title", "summary", "stack", "illustration", "challenge", "solution",
              "example", "source_url", "demo_url", "position", "published"]


@admin.register(Article)
class BlogAdmin(PublicAdmin):
    search_fields = ["title", "topic", "body"]
    fields = ["title", "topic", "summary", "body", "snippet", "takeaway", "position", "published"]


@admin.register(Certificate)
class CertificatesAdmin(PublicAdmin):
    form = CertificateForm
    fields = ["title", "issuer", "issued", "credential_url", "document", "position", "published"]


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    form = ResumeForm
    list_display = ["label", "uploaded", "published", "public_copy"]
    list_editable = ["published"]
    list_filter = ["published"]

    def get_queryset(self, request):
        return super().get_queryset(request).defer("pdf")

    @admin.display(description="Live version")
    def public_copy(self, obj):
        active = Resume.objects.filter(published=True).values_list("pk", flat=True).first()
        if active == obj.pk:
            return format_html('<a href="{}">Download live PDF</a>', reverse("resume"))
        return "—"


@admin.register(Enquiry)
class MessagesAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "created", "notification", "handled"]
    readonly_fields = ["name", "email", "message", "created", "notification"]
    list_filter = ["notification", "handled", "created"]
    search_fields = ["name", "email", "message"]
    list_editable = ["handled"]
    actions = ["retry_notifications"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Retry unsent notifications", permissions=["change"])
    def retry_notifications(self, request, queryset):
        pending = queryset.exclude(notification=Enquiry.Status.SENT)
        sent = sum(notify_owner(row) for row in pending)
        self.message_user(request, f"{sent} notification(s) accepted by the email backend.")
