from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from PIL import Image, UnidentifiedImageError
from pypdf import PdfReader

from .models import Certificate, Enquiry, Resume


class CertificateForm(forms.ModelForm):
    class Meta:
        model = Certificate
        fields = "__all__"
        labels = {"document": "Certificate PDF or image"}
        help_texts = {"document": "Upload a PDF, PNG, JPG, JPEG or WebP file."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["document"].widget.attrs["accept"] = ".pdf,.png,.jpg,.jpeg,.webp"

    def clean_document(self):
        upload = self.cleaned_data.get("document")
        if not upload:
            return upload

        extension = upload.name.rsplit(".", 1)[-1].lower()
        if extension == "pdf":
            if upload.read(5) != b"%PDF-":
                raise ValidationError("Choose a valid PDF.")
            upload.seek(0)
            try:
                pdf = PdfReader(upload)
                if pdf.is_encrypted or not len(pdf.pages):
                    raise ValueError("Unreadable PDF")
            except Exception as exc:
                raise ValidationError("Choose a readable PDF without a password.") from exc
        else:
            try:
                Image.open(upload).verify()
            except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
                raise ValidationError("Choose a valid image file.") from exc

        upload.seek(0)
        return upload


class ResumeForm(forms.ModelForm):
    upload = forms.FileField(
        label="Upload PDF", required=False, validators=[FileExtensionValidator(["pdf"])],
        help_text="Unencrypted PDF, maximum 5 MB. Leave empty to keep the PDF on an existing version.",
        widget=forms.ClearableFileInput(attrs={"accept": "application/pdf"}),
    )

    class Meta:
        model = Resume
        fields = ["label", "upload", "published"]

    def clean_upload(self):
        upload = self.cleaned_data.get("upload")
        if not upload:
            if self.instance._state.adding:
                raise forms.ValidationError("Select a PDF to upload.")
            return None
        if upload.size > 5 * 1024 * 1024:
            raise forms.ValidationError("The PDF must be 5 MB or smaller.")
        if upload.read(5) != b"%PDF-":
            raise forms.ValidationError("Choose a valid PDF.")
        upload.seek(0)
        try:
            pdf = PdfReader(upload)
            if pdf.is_encrypted or not len(pdf.pages):
                raise ValueError("Unreadable PDF")
        except Exception as exc:
            raise forms.ValidationError("Choose a readable PDF without a password.") from exc
        upload.seek(0)
        return upload

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.cleaned_data.get("upload"):
            instance.pdf = self.cleaned_data["upload"].read()
        if commit:
            instance.save()
        return instance


class ContactForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Enquiry
        fields = ["name", "email", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Your name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "you@company.com"}),
            "message": forms.Textarea(attrs={"rows": 4, "placeholder": "What would you like to discuss?"}),
        }

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("Please leave this field empty.")
        return ""
