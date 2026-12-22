from django.contrib.auth.models import User
from django.db import models


class CompanyProfile(models.Model):
    """Profile for a company administrator managing internship vacancies."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="company_profile"
    )
    company_name = models.CharField(max_length=150)
    logo = models.ImageField(upload_to="company_logos/", blank=True, null=True)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField(blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["company_name"]

    def __str__(self):
        return self.company_name


class Internship(models.Model):
    """Internship vacancy posted by a company."""

    company = models.ForeignKey(
        CompanyProfile, on_delete=models.CASCADE, related_name="internships"
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    required_skills = models.CharField(max_length=300)
    duration = models.CharField(max_length=100)
    positions = models.PositiveIntegerField(default=1)
    deadline = models.DateField()
    requirements = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.company.company_name})"
