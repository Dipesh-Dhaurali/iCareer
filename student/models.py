from django.contrib.auth.models import User
from django.db import models
from company.models import Internship


class StudentProfile(models.Model):
    """Profile for a student browsing and applying for internships."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="student_profile"
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    profile_image = models.ImageField(upload_to="student_images/", blank=True, null=True)
    address = models.CharField(max_length=255, blank=True)
    university = models.CharField(max_length=200, blank=True)
    degree = models.CharField(max_length=150, blank=True)
    semester_or_year = models.CharField(max_length=50, blank=True)
    skills = models.CharField(max_length=300, blank=True)
    bio = models.TextField(blank=True)
    cv = models.FileField(upload_to="student_cvs/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name"]

    @property
    def unread_notifications_count(self):
        return self.notifications.filter(is_read=False).count()

    def __str__(self):
        return self.full_name


class Application(models.Model):
    """Internship application submitted by a student."""

    STATUS_PENDING = "Pending"
    STATUS_SHORTLISTED = "Shortlisted"
    STATUS_SELECTED = "Selected"
    STATUS_REJECTED = "Rejected"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_SHORTLISTED, "Shortlisted"),
        (STATUS_SELECTED, "Selected"),
        (STATUS_REJECTED, "Rejected"),
    ]

    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="applications"
    )
    internship = models.ForeignKey(
        Internship, on_delete=models.CASCADE, related_name="applications"
    )
    cover_note = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "internship"],
                name="unique_student_application",
            )
        ]

    def __str__(self):
        return f"{self.student.full_name} -> {self.internship.title} ({self.status})"


class Notification(models.Model):
    """In-app notification sent to a student when an application status changes."""

    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="notifications"
    )
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="notifications"
    )
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Notification for {self.student.full_name}: {self.message[:40]}"
