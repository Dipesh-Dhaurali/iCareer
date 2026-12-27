import os
from functools import wraps
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from iCareer.utils import cv_content_type
from student.models import Application, Notification
from .forms import (
    ApplicationStatusForm,
    CompanyProfileForm,
    CompanyRegisterForm,
    InternshipForm,
)
from .models import CompanyProfile, Internship


def company_required(view_func):
    """Restrict access to authenticated users with a CompanyProfile."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in with a company account.")
            return redirect("company:login")
        if not hasattr(request.user, "company_profile"):
            messages.error(request, "Access denied. This section is for companies only.")
            if hasattr(request.user, "student_profile"):
                return redirect("student:dashboard")
            return redirect("landing")
        return view_func(request, *args, **kwargs)

    return _wrapped


def company_register(request):
    if request.user.is_authenticated and hasattr(request.user, "company_profile"):
        return redirect("company:dashboard")

    form = CompanyRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.create_user(
            username=form.cleaned_data["username"],
            email=form.cleaned_data["email"],
            password=form.cleaned_data["password"],
        )
        CompanyProfile.objects.create(
            user=user,
            company_name=form.cleaned_data["company_name"],
            email=form.cleaned_data["email"],
            phone=form.cleaned_data["phone"],
        )
        login(request, user)
        messages.success(request, "Company account created! Welcome to iCareer.")
        return redirect("company:dashboard")

    return render(request, "company/register.html", {"form": form})


def company_login(request):
    if request.user.is_authenticated and hasattr(request.user, "company_profile"):
        return redirect("company:dashboard")

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        user_obj = User.objects.filter(email__iexact=email).first() if email else None
        user = (
            authenticate(request, username=user_obj.username, password=password)
            if user_obj
            else None
        )
        if user is not None:
            if hasattr(user, "company_profile"):
                login(request, user)
                messages.success(request, f"Welcome back, {user.company_profile.company_name}!")
                return redirect("company:dashboard")
            messages.error(
                request, "This account is not a Company account. Please use Student Login."
            )
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, "company/login.html")


@company_required
def company_dashboard(request):
    company = request.user.company_profile
    vacancies = (
        company.internships.annotate(app_count=Count("applications"))
        .order_by("-created_at")
    )
    applications = Application.objects.select_related(
        "student", "internship"
    ).filter(internship__company=company)

    context = {
        "company": company,
        "total_vacancies": vacancies.count(),
        "active_vacancies": vacancies.filter(is_active=True).count(),
        "closed_vacancies": vacancies.filter(is_active=False).count(),
        "total_applicants": applications.count(),
        "pending_count": applications.filter(status=Application.STATUS_PENDING).count(),
        "shortlisted_count": applications.filter(
            status__in=[Application.STATUS_SHORTLISTED, Application.STATUS_SELECTED]
        ).count(),
        "rejected_count": applications.filter(status=Application.STATUS_REJECTED).count(),
        "recent_vacancies": vacancies[:5],
        "recent_applications": applications[:5],
    }
    return render(request, "company/dashboard.html", context)


@company_required
def company_profile(request):
    return render(
        request, "company/profile.html", {"company": request.user.company_profile}
    )


@company_required
def company_profile_edit(request):
    company = request.user.company_profile
    form = CompanyProfileForm(
        request.POST or None, request.FILES or None, instance=company
    )
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Company profile updated successfully.")
            return redirect("company:profile")
        messages.error(request, "Please correct the errors below.")

    return render(request, "company/profile_edit.html", {"form": form, "company": company})


@company_required
def vacancy_list(request):
    company = request.user.company_profile
    vacancies = company.internships.annotate(app_count=Count("applications")).order_by(
        "-created_at"
    )
    paginator = Paginator(vacancies, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "company/vacancy_list.html",
        {"vacancies": page_obj, "page_obj": page_obj},
    )


@company_required
def vacancy_create(request):
    company = request.user.company_profile
    form = InternshipForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            vacancy = form.save(commit=False)
            vacancy.company = company
            vacancy.save()
            messages.success(request, "Internship vacancy posted successfully.")
            return redirect("company:vacancy_list")
        messages.error(request, "Please correct the errors in the vacancy form.")

    return render(
        request,
        "company/vacancy_form.html",
        {"form": form, "page_title": "Post New Internship Vacancy"},
    )


@company_required
def vacancy_detail(request, pk):
    vacancy = get_object_or_404(
        Internship, pk=pk, company=request.user.company_profile
    )
    applicant_count = vacancy.applications.count()
    return render(
        request,
        "company/vacancy_detail.html",
        {"vacancy": vacancy, "applicant_count": applicant_count},
    )


@company_required
def vacancy_edit(request, pk):
    vacancy = get_object_or_404(
        Internship, pk=pk, company=request.user.company_profile
    )
    form = InternshipForm(request.POST or None, instance=vacancy)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Internship vacancy updated successfully.")
            return redirect("company:vacancy_detail", pk=vacancy.pk)
        messages.error(request, "Please correct the errors in the vacancy form.")

    return render(
        request,
        "company/vacancy_form.html",
        {"form": form, "vacancy": vacancy, "page_title": "Edit Internship Vacancy"},
    )


@company_required
@require_POST
def vacancy_toggle(request, pk):
    vacancy = get_object_or_404(
        Internship, pk=pk, company=request.user.company_profile
    )
    vacancy.is_active = not vacancy.is_active
    vacancy.save(update_fields=["is_active", "updated_at"])
    state_label = "activated" if vacancy.is_active else "deactivated"
    messages.success(request, f'Vacancy "{vacancy.title}" has been {state_label}.')
    return redirect("company:vacancy_list")


@company_required
@require_POST
def vacancy_delete(request, pk):
    vacancy = get_object_or_404(
        Internship, pk=pk, company=request.user.company_profile
    )
    title = vacancy.title
    vacancy.delete()
    messages.success(request, f'Vacancy "{title}" has been deleted.')
    return redirect("company:vacancy_list")


@company_required
def candidate_list(request):
    company = request.user.company_profile
    applications = Application.objects.select_related(
        "student", "student__user", "internship"
    ).filter(internship__company=company)

    vacancy_id = request.GET.get("vacancy", "").strip()
    status_filter = request.GET.get("status", "").strip()

    if vacancy_id.isdigit():
        applications = applications.filter(internship_id=int(vacancy_id))
    if status_filter:
        applications = applications.filter(status=status_filter)

    paginator = Paginator(applications, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)

    context = {
        "applications": page_obj,
        "page_obj": page_obj,
        "query_params": params.urlencode(),
        "vacancies": company.internships.all(),
        "status_choices": Application.STATUS_CHOICES,
        "selected_vacancy": vacancy_id,
        "selected_status": status_filter,
    }
    return render(request, "company/candidate_list.html", context)


@company_required
def candidate_detail(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("student", "student__user", "internship"),
        pk=pk,
        internship__company=request.user.company_profile,
    )
    status_form = ApplicationStatusForm(instance=application)
    return render(
        request,
        "company/candidate_detail.html",
        {"application": application, "status_form": status_form},
    )


@company_required
@require_POST
def update_application_status(request, pk):
    company = request.user.company_profile
    application = get_object_or_404(
        Application.objects.select_related("student", "internship"),
        pk=pk,
        internship__company=company,
    )
    old_status = application.status
    form = ApplicationStatusForm(request.POST, instance=application)

    if form.is_valid():
        updated_app = form.save()
        if updated_app.status != old_status:
            Notification.objects.create(
                student=updated_app.student,
                application=updated_app,
                message=(
                    f'Your application for "{updated_app.internship.title}" at '
                    f'{company.company_name} was updated to {updated_app.status}.'
                ),
            )
            messages.success(
                request, f"Application status updated to {updated_app.status}."
            )
        else:
            messages.info(request, "Application status remained unchanged.")
    else:
        messages.error(request, "Invalid status selected.")

    return redirect("company:candidate_detail", pk=application.pk)


@company_required
def candidate_cv_preview(request, pk):
    """Shared CV previewer page for a candidate's CV (company view)."""
    application = get_object_or_404(
        Application.objects.select_related("student", "internship"),
        pk=pk,
        internship__company=request.user.company_profile,
    )
    cv_field = application.student.cv
    if not cv_field:
        messages.warning(request, "This candidate has not uploaded a CV.")
        return redirect("company:candidate_detail", pk=application.pk)

    content_type = cv_content_type(cv_field.name)
    file_url = reverse("company:download_cv", args=[application.pk])
    return render(
        request,
        "cv_preview.html",
        {
            "cv_owner": application.student.full_name,
            "cv_is_image": content_type.startswith("image/"),
            "cv_file_url": file_url,
            "cv_download_url": file_url + "?download=1",
            "cv_back_url": reverse("company:candidate_detail", args=[application.pk]),
        },
    )


@company_required
def download_candidate_cv(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("student", "internship"),
        pk=pk,
        internship__company=request.user.company_profile,
    )
    cv_field = application.student.cv
    if not cv_field:
        raise Http404("Candidate has not uploaded a CV.")

    return FileResponse(
        cv_field.open("rb"),
        content_type=cv_content_type(cv_field.name),
        as_attachment=request.GET.get("download") == "1",
        filename=os.path.basename(cv_field.name),
    )
