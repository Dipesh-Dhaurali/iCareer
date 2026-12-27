from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import Application, StudentProfile

MAX_CV_SIZE = 5 * 1024 * 1024  # 5 MB
CV_ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "webp", "gif", "bmp"}


class StudentRegisterForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Username"}),
    )
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Full Name"}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "Email Address"}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Password"}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Confirm Password"}
        ),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        confirm = cleaned.get("confirm_password")
        if password and confirm and password != confirm:
            self.add_error("confirm_password", "Passwords do not match.")
        if password:
            try:
                validate_password(password)
            except ValidationError as exc:
                self.add_error("password", exc)
        return cleaned


class StudentProfileForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )

    class Meta:
        model = StudentProfile
        fields = [
            "full_name",
            "email",
            "phone",
            "profile_image",
            "address",
            "university",
            "degree",
            "semester_or_year",
            "skills",
            "bio",
            "cv",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "profile_image": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/*"}
            ),
            "address": forms.TextInput(attrs={"class": "form-control"}),
            "university": forms.TextInput(attrs={"class": "form-control"}),
            "degree": forms.TextInput(attrs={"class": "form-control"}),
            "semester_or_year": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., 6th Semester / 3rd Year"}
            ),
            "skills": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., Python, HTML, Bootstrap"}
            ),
            "bio": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "cv": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                    "accept": ".pdf,.png,.jpg,.jpeg,.webp,.gif,.bmp,application/pdf,image/*",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.user_id:
            self.fields["email"].initial = self.instance.user.email

    def save(self, commit=True):
        profile = super().save(commit=False)
        if profile.user_id and "email" in self.cleaned_data:
            profile.user.email = self.cleaned_data["email"]
            if commit:
                profile.user.save(update_fields=["email"])
        if commit:
            profile.save()
        return profile

    def clean_profile_image(self):
        image = self.cleaned_data.get("profile_image")
        if image and hasattr(image, "size"):
            if image.size > 3 * 1024 * 1024:
                raise forms.ValidationError("Profile image must be 3 MB or smaller.")
            ext = image.name.lower().rsplit(".", 1)[-1] if "." in image.name else ""
            if ext not in {"jpg", "jpeg", "png", "webp"}:
                raise forms.ValidationError("Profile image must be JPG, PNG, or WEBP.")
        return image

    def clean_cv(self):
        cv = self.cleaned_data.get("cv")
        # Only validate newly uploaded files (existing FieldFile has no content_type)
        if cv and hasattr(cv, "content_type"):
            ext = cv.name.lower().rsplit(".", 1)[-1] if "." in cv.name else ""
            if ext not in CV_ALLOWED_EXTENSIONS:
                raise forms.ValidationError(
                    "CV must be a PDF or an image file (PNG, JPG, JPEG, WEBP, GIF, BMP)."
                )
            if cv.size > MAX_CV_SIZE:
                raise forms.ValidationError("CV file size must not exceed 5 MB.")
            if ext == "pdf":
                header = cv.read(4)
                cv.seek(0)
                if header != b"%PDF":
                    raise forms.ValidationError(
                        "Uploaded file is not a valid PDF document."
                    )
        return cv


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["cover_note"]
        widgets = {
            "cover_note": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Write a brief note about why you are a good fit (optional)...",
                }
            )
        }
