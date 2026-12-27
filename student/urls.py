from django.urls import path
from . import views

app_name = "student"

urlpatterns = [
    path("register/", views.student_register, name="register"),
    path("login/", views.student_login, name="login"),
    path("dashboard/", views.student_dashboard, name="dashboard"),
    path("profile/", views.student_profile, name="profile"),
    path("profile/edit/", views.student_profile_edit, name="profile_edit"),
    path("profile/cv/", views.cv_preview, name="cv_preview"),
    path("profile/cv/file/", views.cv_file, name="cv_file"),
    path("internships/", views.internship_list, name="internship_list"),
    path("internships/<int:pk>/", views.internship_detail, name="internship_detail"),
    path("internships/<int:pk>/apply/", views.apply_internship, name="apply"),
    path("applications/", views.application_history, name="applications"),
    path("notifications/", views.notifications_list, name="notifications"),
    path("notifications/<int:pk>/read/", views.mark_notification_read, name="mark_notification_read"),
    path("notifications/read-all/", views.mark_all_notifications_read, name="mark_all_read"),
]
