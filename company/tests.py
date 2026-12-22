import tempfile
from datetime import timedelta
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from student.models import Application, Notification, StudentProfile
from .models import CompanyProfile, Internship


class CompanyFlowTests(TestCase):
    def setUp(self):
        self.company_user = User.objects.create_user(
            username="techco", email="hr@techco.com", password="StrongPassword123!"
        )
        self.company = CompanyProfile.objects.create(
            user=self.company_user,
            company_name="TechCo",
            email="hr@techco.com",
            phone="9876543210",
        )
        self.other_user = User.objects.create_user(
            username="otherco", email="hr@other.com", password="StrongPassword123!"
        )
        self.other_company = CompanyProfile.objects.create(
            user=self.other_user,
            company_name="OtherCo",
            email="hr@other.com",
            phone="1112223333",
        )
        self.student_user = User.objects.create_user(
            username="stu1", password="StrongPassword123!"
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user, full_name="Sam Student"
        )

    def test_company_profile_edit_and_vacancy_crud(self):
        self.client.force_login(self.company_user)

        # Company cannot access student dashboard
        resp = self.client.get(reverse("student:dashboard"))
        self.assertRedirects(resp, reverse("company:dashboard"))

        # Edit company profile
        resp = self.client.post(
            reverse("company:profile_edit"),
            {
                "company_name": "TechCo Updated",
                "email": "careers@techco.com",
                "phone": "9876543210",
                "address": "123 Tech Ave",
                "description": "Software engineering",
            },
        )
        self.assertRedirects(resp, reverse("company:profile"))
        self.company.refresh_from_db()
        self.assertEqual(self.company.company_name, "TechCo Updated")

        # Past deadline rejected for active vacancy
        resp = self.client.post(
            reverse("company:vacancy_create"),
            {
                "title": "Past Deadline Intern",
                "description": "Test",
                "required_skills": "Python",
                "duration": "3 Months",
                "positions": 1,
                "deadline": (timezone.localdate() - timedelta(days=1)).isoformat(),
                "requirements": "None",
                "is_active": True,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Internship.objects.filter(title="Past Deadline Intern").exists())

        # Create valid vacancy
        future_deadline = (timezone.localdate() + timedelta(days=10)).isoformat()
        resp = self.client.post(
            reverse("company:vacancy_create"),
            {
                "title": "Frontend Intern",
                "description": "Bootstrap & JS",
                "required_skills": "HTML, CSS, JS",
                "duration": "3 Months",
                "positions": 2,
                "deadline": future_deadline,
                "requirements": "Portfolio",
                "is_active": True,
            },
        )
        self.assertRedirects(resp, reverse("company:vacancy_list"))
        vacancy = Internship.objects.get(title="Frontend Intern")

        # Edit vacancy
        resp = self.client.post(
            reverse("company:vacancy_edit", args=[vacancy.pk]),
            {
                "title": "Frontend Intern Updated",
                "description": "Bootstrap & Vanilla JS",
                "required_skills": "HTML, CSS, JS",
                "duration": "4 Months",
                "positions": 3,
                "deadline": future_deadline,
                "requirements": "Portfolio",
                "is_active": True,
            },
        )
        self.assertRedirects(resp, reverse("company:vacancy_detail", args=[vacancy.pk]))
        vacancy.refresh_from_db()
        self.assertEqual(vacancy.title, "Frontend Intern Updated")

        # Toggle active
        self.client.post(reverse("company:vacancy_toggle", args=[vacancy.pk]))
        vacancy.refresh_from_db()
        self.assertFalse(vacancy.is_active)

        # Other company cannot edit or delete
        self.client.force_login(self.other_user)
        resp = self.client.get(reverse("company:vacancy_edit", args=[vacancy.pk]))
        self.assertEqual(resp.status_code, 404)
        resp = self.client.post(reverse("company:vacancy_delete", args=[vacancy.pk]))
        self.assertEqual(resp.status_code, 404)

        # Owning company can delete
        self.client.force_login(self.company_user)
        resp = self.client.post(reverse("company:vacancy_delete", args=[vacancy.pk]))
        self.assertRedirects(resp, reverse("company:vacancy_list"))
        self.assertFalse(Internship.objects.filter(pk=vacancy.pk).exists())

    def test_candidate_filter_status_update_notification_and_cv_download(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                self.student.cv = SimpleUploadedFile(
                    "sam.pdf", b"%PDF-1.4 content", content_type="application/pdf"
                )
                self.student.save()

                vacancy = Internship.objects.create(
                    company=self.company,
                    title="Data Intern",
                    description="SQL",
                    required_skills="SQL",
                    duration="2 Months",
                    positions=1,
                    deadline=timezone.localdate() + timedelta(days=7),
                    requirements="SQL",
                    is_active=True,
                )
                application = Application.objects.create(
                    student=self.student, internship=vacancy
                )

                self.client.force_login(self.company_user)

                # Candidate filter by vacancy & status
                filter_resp = self.client.get(
                    reverse("company:candidate_list"),
                    {"vacancy": str(vacancy.pk), "status": Application.STATUS_PENDING},
                )
                self.assertEqual(filter_resp.status_code, 200)
                self.assertContains(filter_resp, "Sam Student")

                # Update status -> creates notification
                resp = self.client.post(
                    reverse("company:update_status", args=[application.pk]),
                    {"status": Application.STATUS_SHORTLISTED},
                )
                self.assertRedirects(
                    resp, reverse("company:candidate_detail", args=[application.pk])
                )
                application.refresh_from_db()
                self.assertEqual(application.status, Application.STATUS_SHORTLISTED)
                self.assertEqual(
                    Notification.objects.filter(student=self.student).count(), 1
                )

                # Submitting same status does not create duplicate notification
                self.client.post(
                    reverse("company:update_status", args=[application.pk]),
                    {"status": Application.STATUS_SHORTLISTED},
                )
                self.assertEqual(
                    Notification.objects.filter(student=self.student).count(), 1
                )

                # Owning company can download CV
                resp = self.client.get(
                    reverse("company:download_cv", args=[application.pk])
                )
                self.assertEqual(resp.status_code, 200)
                resp.close()

                # Other company cannot download CV
                self.client.force_login(self.other_user)
                resp = self.client.get(
                    reverse("company:download_cv", args=[application.pk])
                )
                self.assertEqual(resp.status_code, 404)
