import os
from functools import wraps
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from company.models import CompanyProfile, Internship
from iCareer.utils import cv_content_type
from .forms import ApplicationForm, StudentProfileForm, StudentRegisterForm
from .models import Application, Notification, StudentProfile


def student_required(view_func):
    """Restrict access to authenticated users with a StudentProfile."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in with a student account.")
            return redirect("student:login")
        if not hasattr(request.user, "student_profile"):
            messages.error(request, "Access denied. This section is for students only.")
            if hasattr(request.user, "company_profile"):
                return redirect("company:dashboard")
            return redirect("landing")
        return view_func(request, *args, **kwargs)

    return _wrapped


def student_register(request):
    if request.user.is_authenticated and hasattr(request.user, "student_profile"):
        return redirect("student:dashboard")

    form = StudentRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.create_user(
            username=form.cleaned_data["username"],
            email=form.cleaned_data["email"],
            password=form.cleaned_data["password"],
        )
        StudentProfile.objects.create(
            user=user,
            full_name=form.cleaned_data["full_name"],
        )
        login(request, user)
        messages.success(request, "Student account created! Welcome to iCareer.")
        return redirect("student:dashboard")

    return render(request, "student/register.html", {"form": form})


def student_login(request):
    if request.user.is_authenticated and hasattr(request.user, "student_profile"):
        return redirect("student:dashboard")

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
            if hasattr(user, "student_profile"):
                login(request, user)
                messages.success(request, f"Welcome back, {user.student_profile.full_name}!")
                return redirect("student:dashboard")
            messages.error(
                request, "This account is not a Student account. Please use Company Login."
            )
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, "student/login.html")


def _student_profile_completion(student):
    checks = [
        bool(student.full_name),
        bool(student.phone),
        bool(student.university),
        bool(student.degree),
        bool(student.skills),
        bool(student.cv),
    ]
    return int((sum(checks) / len(checks)) * 100)


@student_required
def student_dashboard(request):
    student = request.user.student_profile
    today = timezone.localdate()
    applications = student.applications.select_related("internship", "internship__company")
    unread_notifications = student.notifications.filter(is_read=False)[:5]
    recent_internships = (
        Internship.objects.select_related("company")
        .filter(is_active=True, deadline__gte=today)
        .order_by("-created_at")[:4]
    )

    context = {
        "student": student,
        "profile_completion": _student_profile_completion(student),
        "total_applications": applications.count(),
        "pending_count": applications.filter(status=Application.STATUS_PENDING).count(),
        "shortlisted_count": applications.filter(
            status=Application.STATUS_SHORTLISTED
        ).count(),
        "selected_count": applications.filter(status=Application.STATUS_SELECTED).count(),
        "rejected_count": applications.filter(status=Application.STATUS_REJECTED).count(),
        "unread_count": student.notifications.filter(is_read=False).count(),
        "unread_notifications": unread_notifications,
        "recent_applications": applications[:5],
        "recent_internships": recent_internships,
    }
    return render(request, "student/dashboard.html", context)


@student_required
def student_profile(request):
    student = request.user.student_profile
    return render(
        request,
        "student/profile.html",
        {
            "student": student,
            "profile_completion": _student_profile_completion(student),
        },
    )


@student_required
def student_profile_edit(request):
    student = request.user.student_profile
    form = StudentProfileForm(
        request.POST or None, request.FILES or None, instance=student
    )
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("student:profile")
        messages.error(request, "Please fix the errors in your profile form.")

    return render(request, "student/profile_edit.html", {"form": form, "student": student})


@student_required
def cv_preview(request):
    """Shared CV previewer page for the logged-in student's own CV."""
    student = request.user.student_profile
    if not student.cv:
        messages.warning(request, "You have not uploaded a CV yet.")
        return redirect("student:profile")

    content_type = cv_content_type(student.cv.name)
    file_url = reverse("student:cv_file")
    return render(
        request,
        "cv_preview.html",
        {
            "cv_owner": student.full_name,
            "cv_is_image": content_type.startswith("image/"),
            "cv_file_url": file_url,
            "cv_download_url": file_url + "?download=1",
            "cv_back_url": reverse("student:profile"),
        },
    )


@student_required
def cv_file(request):
    """Serve the student's own CV inline (or as a download with ?download=1)."""
    student = request.user.student_profile
    if not student.cv:
        raise Http404("No CV uploaded.")

    return FileResponse(
        student.cv.open("rb"),
        content_type=cv_content_type(student.cv.name),
        as_attachment=request.GET.get("download") == "1",
        filename=os.path.basename(student.cv.name),
    )


@student_required
def internship_list(request):
    student = request.user.student_profile
    today = timezone.localdate()
    internships = (
        Internship.objects.select_related("company")
        .filter(is_active=True, deadline__gte=today)
        .order_by("-created_at")
    )

    query = request.GET.get("q", "").strip()
    company_id = request.GET.get("company", "").strip()

    if query:
        internships = internships.filter(
            Q(title__icontains=query)
            | Q(required_skills__icontains=query)
            | Q(company__company_name__icontains=query)
        )
    if company_id.isdigit():
        internships = internships.filter(company_id=int(company_id))

    applied_ids = set(
        student.applications.values_list("internship_id", flat=True)
    )
    paginator = Paginator(internships, 9)
    page_obj = paginator.get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)

    context = {
        "internships": page_obj,
        "page_obj": page_obj,
        "query_params": params.urlencode(),
        "companies": CompanyProfile.objects.all(),
        "applied_ids": applied_ids,
        "query": query,
        "selected_company": company_id,
    }
    return render(request, "student/internship_list.html", context)


@student_required
def internship_detail(request, pk):
    student = request.user.student_profile
    internship = get_object_or_404(
        Internship.objects.select_related("company"), pk=pk
    )
    existing_application = Application.objects.filter(
        student=student, internship=internship
    ).first()
    if not internship.is_active and not existing_application:
        from django.http import Http404

        raise Http404("Internship vacancy is not active.")
    form = ApplicationForm()
    return render(
        request,
        "student/internship_detail.html",
        {
            "internship": internship,
            "existing_application": existing_application,
            "form": form,
            "is_expired": internship.deadline < timezone.localdate(),
        },
    )


@student_required
@require_POST
def apply_internship(request, pk):
    student = request.user.student_profile
    internship = get_object_or_404(Internship, pk=pk, is_active=True)

    if internship.deadline < timezone.localdate():
        messages.error(request, "The application deadline for this internship has passed.")
        return redirect("student:internship_detail", pk=pk)

    if Application.objects.filter(student=student, internship=internship).exists():
        messages.warning(request, "You have already applied for this internship.")
        return redirect("student:internship_detail", pk=pk)

    form = ApplicationForm(request.POST)
    if form.is_valid():
        try:
            application = form.save(commit=False)
            application.student = student
            application.internship = internship
            application.save()
            messages.success(
                request, f'Application submitted for "{internship.title}"!'
            )
        except IntegrityError:
            messages.warning(request, "You have already applied for this internship.")
    else:
        messages.error(request, "Could not submit application. Please try again.")

    return redirect("student:applications")


@student_required
def application_history(request):
    applications = request.user.student_profile.applications.select_related(
        "internship", "internship__company"
    )
    status_filter = request.GET.get("status", "").strip()
    if status_filter:
        applications = applications.filter(status=status_filter)

    paginator = Paginator(applications, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)

    return render(
        request,
        "student/applications.html",
        {
            "applications": page_obj,
            "page_obj": page_obj,
            "query_params": params.urlencode(),
            "status_choices": Application.STATUS_CHOICES,
            "selected_status": status_filter,
        },
    )


@student_required
def notifications_list(request):
    notifications = request.user.student_profile.notifications.select_related(
        "application", "application__internship"
    )
    return render(
        request, "student/notifications.html", {"notifications": notifications}
    )


@student_required
@require_POST
def mark_notification_read(request, pk):
    notification = get_object_or_404(
        Notification, pk=pk, student=request.user.student_profile
    )
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    messages.success(request, "Notification marked as read.")
    return redirect("student:notifications")


@student_required
@require_POST
def mark_all_notifications_read(request):
    request.user.student_profile.notifications.filter(is_read=False).update(
        is_read=True
    )
    messages.success(request, "All notifications marked as read.")
    return redirect("student:notifications")
