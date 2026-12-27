from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from student.models import Application
from .models import CompanyProfile, Internship


class CompanyRegisterForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Username"}),
    )
    company_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Company Name"}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "Company Email"}),
    )
    phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Phone Number"}),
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


class CompanyProfileForm(forms.ModelForm):
    class Meta:
        model = CompanyProfile
        fields = ["company_name", "logo", "email", "phone", "address", "description"]
        widgets = {
            "company_name": forms.TextInput(attrs={"class": "form-control"}),
            "logo": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")
        if logo and hasattr(logo, "size"):
            if logo.size > 3 * 1024 * 1024:
                raise forms.ValidationError("Company logo must be 3 MB or smaller.")
            ext = logo.name.lower().rsplit(".", 1)[-1] if "." in logo.name else ""
            if ext not in {"jpg", "jpeg", "png", "webp"}:
                raise forms.ValidationError("Logo must be a JPG, PNG, or WEBP image.")
        return logo


class InternshipForm(forms.ModelForm):
    class Meta:
        model = Internship
        fields = [
            "title",
            "description",
            "required_skills",
            "duration",
            "positions",
            "deadline",
            "requirements",
            "is_active",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "required_skills": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., Python, Django, SQL"}
            ),
            "duration": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., 3 Months"}
            ),
            "positions": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "deadline": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "requirements": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_positions(self):
        positions = self.cleaned_data.get("positions")
        if positions is not None and positions < 1:
            raise forms.ValidationError("Number of positions must be at least 1.")
        return positions

    def clean(self):
        cleaned = super().clean()
        deadline = cleaned.get("deadline")
        is_active = cleaned.get("is_active")
        if deadline and is_active and deadline < timezone.localdate():
            self.add_error(
                "deadline", "An active vacancy cannot have a deadline in the past."
            )
        return cleaned


class ApplicationStatusForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["status"]
        widgets = {
            "status": forms.Select(attrs={"class": "form-select"}),
        }
