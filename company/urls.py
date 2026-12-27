from django.urls import path
from . import views

app_name = "company"

urlpatterns = [
    path("register/", views.company_register, name="register"),
    path("login/", views.company_login, name="login"),
    path("dashboard/", views.company_dashboard, name="dashboard"),
    path("profile/", views.company_profile, name="profile"),
    path("profile/edit/", views.company_profile_edit, name="profile_edit"),
    path("vacancies/", views.vacancy_list, name="vacancy_list"),
    path("vacancies/create/", views.vacancy_create, name="vacancy_create"),
    path("vacancies/<int:pk>/", views.vacancy_detail, name="vacancy_detail"),
    path("vacancies/<int:pk>/edit/", views.vacancy_edit, name="vacancy_edit"),
    path("vacancies/<int:pk>/toggle/", views.vacancy_toggle, name="vacancy_toggle"),
    path("vacancies/<int:pk>/delete/", views.vacancy_delete, name="vacancy_delete"),
    path("candidates/", views.candidate_list, name="candidate_list"),
    path("candidates/<int:pk>/", views.candidate_detail, name="candidate_detail"),
    path("candidates/<int:pk>/status/", views.update_application_status, name="update_status"),
    path("candidates/<int:pk>/cv/", views.download_candidate_cv, name="download_cv"),
    path("candidates/<int:pk>/cv/preview/", views.candidate_cv_preview, name="candidate_cv_preview"),
]
