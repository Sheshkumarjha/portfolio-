import base64
from django.db import models
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError

web = URLValidator(schemes=["http", "https"])


class WithPhoto(models.Model):
    picture = models.BinaryField(blank=True, default=bytes)

    class Meta:
        abstract = True

    @property
    def uri(self):
        if self.picture:
            return "data:image/jpeg;base64," + base64.b64encode(bytes(self.picture)).decode("ascii")
        return ""


class Profile(WithPhoto):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    name = models.CharField(max_length=90, default="Shesh Kumar Jha")
    brand = models.CharField("Header name", max_length=50, default="Shesh Jha")
    greeting = models.CharField(max_length=40, default="Hi, I’m")
    title = models.CharField("Role, first line", max_length=80, default="Python Backend")
    accent = models.CharField("Role, second line", max_length=70, default="Developer", blank=True)
    description = models.TextField("Introduction", max_length=700, default=(
        "I build REST APIs with Django and FastAPI, automate web crawling, and turn documents into searchable data."
    ))
    location = models.CharField(max_length=70, default="Gurugram, India")
    email = models.EmailField("Public email", default="kumarjhashesh@gmail.com",
                              help_text="Displayed on your portfolio. Notification delivery uses the server's CONTACT_TO setting.")
    github = models.URLField("GitHub", validators=[web], default="https://github.com/Sheshkumarjha", blank=True)
    linkedin = models.URLField("LinkedIn", validators=[web], default="https://www.linkedin.com/in/sheshkumarjha", blank=True)
    contact_heading = models.CharField(max_length=80, default="Get in touch.")
    invitation = models.TextField("Contact introduction", max_length=450,
                                  default="Have a Python role or a backend project in mind? Tell me a little about it.")
    projects_label = models.CharField(max_length=58, default="Selected projects")
    experience_label = models.CharField(max_length=58, default="Experience")
    skills_label = models.CharField(max_length=58, default="Skills")
    blog_label = models.CharField(max_length=58, default="Technical blog")
    certificate_label = models.CharField(max_length=58, default="Certifications")
    education_label = models.CharField(max_length=58, default="Education")
    demo_title = models.CharField(max_length=90, default="Search my projects")
    demo_description = models.TextField(max_length=400, default="Enter a framework or skill to see which projects use it. Try FastAPI, Playwright, or Qdrant.")
    demo_query = models.CharField(max_length=80, default="FastAPI", blank=True)

    class Meta:
        verbose_name_plural = "Profile & page text"

    def __str__(self):
        return self.name


class Entry(models.Model):
    title = models.CharField(max_length=130)
    position = models.PositiveIntegerField(default=10,help_text="Lower numbers appear first.")
    published = models.BooleanField(default=False,help_text="Tick to show this on the website.")

    class Meta:
        abstract = True
        ordering = ["position","pk"]

    def __str__(self):
        return self.title


class Skill(Entry):
    skills = models.TextField(help_text="Separate skills with commas, for example Python, FastAPI, Django.")

    class Meta(Entry.Meta):
        verbose_name = "skill group"


class Experience(Entry):
    organization = models.CharField("Company",max_length=180)
    dates = models.CharField("Dates",max_length=90)
    description = models.TextField()

    class Meta(Entry.Meta):
        verbose_name_plural = "Work experience"


class Education(Entry):
    institution = models.CharField(max_length=180)
    dates = models.CharField(max_length=90, blank=True)
    details = models.TextField(blank=True)

    class Meta(Entry.Meta):
        verbose_name_plural = "Education"


class Cover(WithPhoto):
    project = models.OneToOneField("showcase.Project", related_name="portfolio_photo", null=True,blank=True,on_delete=models.CASCADE)
    certificate = models.OneToOneField("showcase.Certificate", related_name="portfolio_photo", null=True,blank=True,on_delete=models.CASCADE)
    article = models.OneToOneField("showcase.Article", related_name="portfolio_photo", null=True,blank=True,on_delete=models.CASCADE)

    def clean(self):
        if sum(bool(v) for v in (self.project_id,self.certificate_id,self.article_id))!=1:
            raise ValidationError("Choose exactly one portfolio entry.")


class ExtraSection(Entry, WithPhoto):
    description = models.TextField("Text", help_text="Enter plain text. Blank lines separate paragraphs.")
    link_text = models.CharField("Button label", max_length=60, blank=True)
    link = models.URLField("Button URL", max_length=500, validators=[web], blank=True)

    class Meta(Entry.Meta):
        verbose_name = "extra section"

    def clean(self):
        super().clean()
        if bool(self.link_text) != bool(self.link):
            raise ValidationError("Enter both a button label and URL, or leave both empty.")
