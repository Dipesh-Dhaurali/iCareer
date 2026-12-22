from django.contrib import admin
from .models import CompanyProfile, Internship


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    list_display = ("company_name", "user", "email", "phone", "created_at")
    search_fields = ("company_name", "user__username", "email")
    list_filter = ("created_at",)


@admin.register(Internship)
class InternshipAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "positions", "deadline", "is_active", "created_at")
    search_fields = ("title", "company__company_name", "required_skills")
    list_filter = ("is_active", "deadline", "company")
