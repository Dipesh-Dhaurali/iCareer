from functools import wraps
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from company.models import CompanyProfile, Internship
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
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if hasattr(user, "student_profile"):
                login(request, user)
                messages.success(request, f"Welcome back, {user.student_profile.full_name}!")
                return redirect("student:dashboard")
            messages.error(
                request, "This account is not a Student account. Please use Company Login."
            )
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, "student/login.html")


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
        "total_applications": applications.count(),
        "pending_count": applications.filter(status=Application.STATUS_PENDING).count(),
        "shortlisted_count": applications.filter(
            status=Application.STATUS_SHORTLISTED
        ).count(),
        "selected_count": applications.filter(status=Application.STATUS_SELECTED).count(),
        "unread_count": student.notifications.filter(is_read=False).count(),
        "unread_notifications": unread_notifications,
        "recent_internships": recent_internships,
    }
    return render(request, "student/dashboard.html", context)


@student_required
def student_profile(request):
    return render(
        request, "student/profile.html", {"student": request.user.student_profile}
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
    context = {
        "internships": internships,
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
    return render(request, "student/applications.html", {"applications": applications})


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
