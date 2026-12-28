from django.core.validators import FileExtensionValidator, URLValidator
from django.db import models

web_url = URLValidator(schemes=["http", "https"])
certificate_file = FileExtensionValidator(["pdf", "png", "jpg", "jpeg", "webp"])


class PublicItem(models.Model):
    title = models.CharField(max_length=120)
    position = models.PositiveIntegerField(default=10, help_text="Lower numbers appear first.")
    published = models.BooleanField(default=False, help_text="Show this item on the public page.")

    class Meta:
        abstract = True
        ordering = ["position", "-pk"]

    def __str__(self):
        return self.title


class Project(PublicItem):
    ART = [("crawling", "Web crawling"), ("search", "Document search"),
           ("carbon", "Sustainability"), ("api", "Backend API")]
    illustration = models.CharField(max_length=15, choices=ART, default="api")
    summary = models.TextField(max_length=500)
    stack = models.CharField(max_length=240, help_text="Separate technologies with commas.")
    challenge = models.TextField(blank=True)
    solution = models.TextField(blank=True)
    example = models.TextField(blank=True)
    source_url = models.URLField(blank=True, validators=[web_url],
                                 help_text="Only for a repository you can share.")
    demo_url = models.URLField(blank=True, validators=[web_url])

    @property
    def technologies(self):
        return [item.strip() for item in self.stack.split(",") if item.strip()]


class Article(PublicItem):
    topic = models.CharField(max_length=55)
    summary = models.TextField(max_length=400)
    body = models.TextField(help_text="Plain text. Separate paragraphs with a blank line.")
    snippet = models.TextField(blank=True, help_text="Optional code example. Display only.")
    takeaway = models.TextField(blank=True)

    class Meta(PublicItem.Meta):
        verbose_name = "blog post"


class Certificate(PublicItem):
    issuer = models.CharField(max_length=120)
    issued = models.DateField(blank=True, null=True)
    credential_url = models.URLField(blank=True, validators=[web_url])
    document = models.FileField(upload_to="certificates/", blank=True, validators=[certificate_file])

    class Meta(PublicItem.Meta):
        verbose_name = "certification"

    @property
    def is_pdf(self):
        return self.document.name.lower().endswith(".pdf")


class Resume(models.Model):
    label = models.CharField(max_length=100, help_text="Private label for this version.")
    pdf = models.BinaryField(editable=False)
    uploaded = models.DateTimeField(auto_now_add=True)
    published = models.BooleanField(default=False, help_text=(
        "The newest published version is downloadable by anyone. Remove private details first."
    ))

    class Meta:
        ordering = ["-uploaded", "-pk"]
        verbose_name = "résumé"

    def __str__(self):
        return self.label


class Enquiry(models.Model):
    class Status(models.TextChoices):
        SAVED = "saved", "Saved only"
        SENT = "sent", "Email accepted"
        FAILED = "failed", "Delivery failed"

    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField(max_length=3000)
    created = models.DateTimeField(auto_now_add=True)
    notification = models.CharField(max_length=12, choices=Status.choices, default=Status.SAVED)
    handled = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created"]
        verbose_name = "contact message"

    def __str__(self):
        return f"Message from {self.name}"
