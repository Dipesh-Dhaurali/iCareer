from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from company.models import CompanyProfile, Internship


def landing_page(request):
    """Public landing page showing live stats and active internship openings."""
    today = timezone.localdate()
    active_internships = (
        Internship.objects.select_related("company")
        .filter(is_active=True, deadline__gte=today)
        .order_by("-created_at")[:6]
    )
    context = {
        "internships": active_internships,
        "total_internships": Internship.objects.filter(
            is_active=True, deadline__gte=today
        ).count(),
        "total_companies": CompanyProfile.objects.count(),
    }
    return render(request, "landing.html", context)


def public_internship_detail(request, pk):
    """Public detail view for an active internship."""
    internship = get_object_or_404(
        Internship.objects.select_related("company"),
        pk=pk,
        is_active=True,
    )
    return render(request, "public_internship_detail.html", {"internship": internship})


@require_POST
def logout_view(request):
    """Shared POST logout view."""
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("landing")
