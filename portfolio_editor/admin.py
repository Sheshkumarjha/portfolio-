from io import BytesIO
from PIL import Image, ImageOps
from django import forms
from django.contrib import admin
from django.utils.html import format_html
from django.core.exceptions import ValidationError
from showcase.models import Certificate, Project, Article
from showcase.admin import CertificatesAdmin, ProjectAdmin, BlogAdmin
from .models import Profile, Skill, Experience, Education, Cover, ExtraSection


def encode_photo(file):
    if file.size > 5 * 1024**2:
        raise ValidationError("Choose a photo smaller than 5 MB.")
    try:
        with Image.open(file, formats=("JPEG","PNG","WEBP")) as img:
            if img.width * img.height > 20000000:
                raise ValidationError("Image exceeds 20 megapixels. Resize it before uploading.")
            image = ImageOps.exif_transpose(img)
            image.thumbnail((1700, 1700), Image.Resampling.LANCZOS)
            rgba = image.convert("RGBA")
            flat = Image.new("RGB", rgba.size, "white")
            flat.paste(rgba,mask=rgba.getchannel("A"))
            buf=BytesIO()
            flat.save(buf, format="JPEG", quality=90, optimize=True)
            return buf.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as err:
        raise ValidationError("Use a valid PNG, JPG or WebP image.") from err


class PhotoForm(forms.ModelForm):
    photo = forms.FileField(required=False,help_text="JPG, PNG or WebP, up to 5 MB. Leave blank to keep your saved image.",
                            widget=forms.FileInput(attrs={"accept":"image/jpeg,image/png,image/webp"}))
    remove_photo = forms.BooleanField(required=False,help_text="Remove the current image and use the default design.")

    def clean(self):
        data = super().clean()
        if data.get("photo") and data.get("remove_photo"):
            raise ValidationError("Choose either upload or remove.")
        if data.get("photo"):
            try:
                self.instance.picture=encode_photo(data["photo"])
            except ValidationError as exc:
                self.add_error("photo",exc)
        elif data.get("remove_photo"):
            self.instance.picture=b""
        return data


class ProfileForm(PhotoForm):
    class Meta:
        model = Profile
        exclude = ["picture"]


class PhotoPreview:
    @admin.display(description="Saved image")
    def preview(self,obj):
        if not obj or not getattr(obj,"picture",None):
            return "Default"
        return format_html('<img alt="Saved image" src="{}" style="max-width:100%;width:230px;height:140px;object-fit:contain">',obj.uri)


@admin.register(Profile)
class ProfileAdmin(PhotoPreview,admin.ModelAdmin):
    form=ProfileForm
    readonly_fields=("preview",)
    fieldsets=(
        ("Introduction",{"fields":("name","brand","greeting","title","accent","location","description")}),
        ("Profile picture",{"fields":("preview","photo","remove_photo")}),
        ("Contact and links",{"fields":("email","linkedin","github","contact_heading","invitation")}),
        ("Section headings",{"fields":("projects_label","experience_label","education_label","skills_label","blog_label","certificate_label")}),
        ("API demonstration",{"fields":("demo_title","demo_description","demo_query")}),
    )

    def has_add_permission(self,request):
        return not Profile.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self,request,obj=None):
        return False


@admin.register(Skill,Experience,Education)
class EntryAdmin(admin.ModelAdmin):
    list_display=("title","position","published")
    list_editable=("position","published")
    list_filter=("published",)
    search_fields=("title",)
    ordering=("position","pk")


# Keep the existing admin groups, permissions, list fields and edit forms.
def with_photo(model,base,fk):
    class ContentForm(PhotoForm):
        class Meta:
            model = None
            fields = "__all__"

        def _save_m2m(self):
            super()._save_m2m()
            ref={fk:self.instance}
            if self.cleaned_data.get("photo"):
                Cover.objects.update_or_create(**ref,defaults={"picture":self.instance.picture})
            elif self.cleaned_data.get("remove_photo"):
                Cover.objects.filter(**ref).delete()

    class WithPicture(PhotoPreview,base):
        form=ContentForm
        readonly_fields=("preview",)
        fields=[*base.fields,"preview","photo","remove_photo"]

        @admin.display(description="Saved image")
        def preview(self,obj):
            return super().preview(getattr(obj,"portfolio_photo",None))

    admin.site.unregister(model)
    admin.site.register(model,WithPicture)


with_photo(Certificate,CertificatesAdmin,"certificate")
with_photo(Article,BlogAdmin,"article")
with_photo(Project,ProjectAdmin,"project")


@admin.register(ExtraSection)
class ExtraAdmin(PhotoPreview, EntryAdmin):
    form = PhotoForm
    readonly_fields = ("preview",)
    fields = ("title", "description", "link_text", "link", "preview", "photo", "remove_photo",
              "position", "published")
