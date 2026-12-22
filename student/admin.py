from django.contrib import admin
from .models import Application, Notification, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "university", "degree", "phone")
    search_fields = ("full_name", "user__username", "user__email", "university", "skills")
    list_filter = ("degree", "created_at")


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("student", "internship", "status", "applied_at")
    search_fields = (
        "student__full_name",
        "internship__title",
        "internship__company__company_name",
    )
    list_filter = ("status", "applied_at")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("student", "message", "is_read", "created_at")
    search_fields = ("student__full_name", "message")
    list_filter = ("is_read", "created_at")
