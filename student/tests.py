import tempfile
from datetime import timedelta
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from company.models import CompanyProfile, Internship
from .models import Application, Notification, StudentProfile


class StudentFlowTests(TestCase):
    def setUp(self):
        self.company_user = User.objects.create_user(
            username="acme", email="hr@acme.com", password="StrongPassword123!"
        )
        self.company = CompanyProfile.objects.create(
            user=self.company_user,
            company_name="Acme Corp",
            email="hr@acme.com",
            phone="1234567890",
        )
        self.internship = Internship.objects.create(
            company=self.company,
            title="Backend Intern",
            description="Work on Django APIs.",
            required_skills="Python, Django",
            duration="3 Months",
            positions=2,
            deadline=timezone.localdate() + timedelta(days=14),
            requirements="Basic Python",
            is_active=True,
        )

    def test_landing_and_public_internship_detail(self):
        response = self.client.get(reverse("landing"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Backend Intern")

        detail_resp = self.client.get(
            reverse("public_internship_detail", args=[self.internship.pk])
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "Acme Corp")

    def test_student_register_login_role_guard_and_apply_flow(self):
        # Register student
        resp = self.client.post(
            reverse("student:register"),
            {
                "username": "alice",
                "full_name": "Alice Smith",
                "email": "alice@example.com",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
        )
        self.assertRedirects(resp, reverse("student:dashboard"))
        student = StudentProfile.objects.get(user__username="alice")

        # Student cannot access company dashboard
        resp = self.client.get(reverse("company:dashboard"))
        self.assertRedirects(resp, reverse("student:dashboard"))

        # Logout via POST and test student login + cross-role login rejection
        resp = self.client.post(reverse("logout"))
        self.assertRedirects(resp, reverse("landing"))

        resp = self.client.post(
            reverse("company:login"),
            {"email": "alice@example.com", "password": "StrongPassword123!"},
        )
        self.assertEqual(resp.status_code, 200)  # stays on company login with error

        resp = self.client.post(
            reverse("student:login"),
            {"email": "alice@example.com", "password": "StrongPassword123!"},
        )
        self.assertRedirects(resp, reverse("student:dashboard"))

        # Search and company filter
        search_resp = self.client.get(
            reverse("student:internship_list"),
            {"q": "Django", "company": str(self.company.pk)},
        )
        self.assertEqual(search_resp.status_code, 200)
        self.assertContains(search_resp, "Backend Intern")

        # Apply for internship
        resp = self.client.post(
            reverse("student:apply", args=[self.internship.pk]),
            {"cover_note": "Excited to join!"},
        )
        self.assertRedirects(resp, reverse("student:applications"))
        self.assertEqual(Application.objects.filter(student=student).count(), 1)

        # Duplicate application prevented
        self.client.post(
            reverse("student:apply", args=[self.internship.pk]),
            {"cover_note": "Second try"},
        )
        self.assertEqual(Application.objects.filter(student=student).count(), 1)

        # Even if company deactivates vacancy, student can still view applied detail
        self.internship.is_active = False
        self.internship.save()
        detail_resp = self.client.get(
            reverse("student:internship_detail", args=[self.internship.pk])
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "Excited to join!")

    def test_cv_upload_validation_and_email_update(self):
        user = User.objects.create_user(
            username="bob", email="bob@old.com", password="StrongPassword123!"
        )
        StudentProfile.objects.create(user=user, full_name="Bob Lee")
        self.client.force_login(user)

        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                # Reject non-PDF
                bad_file = SimpleUploadedFile(
                    "resume.txt", b"hello", content_type="text/plain"
                )
                resp = self.client.post(
                    reverse("student:profile_edit"),
                    {"full_name": "Bob Lee", "email": "bob@new.com", "cv": bad_file},
                )
                self.assertEqual(resp.status_code, 200)
                self.assertFalse(StudentProfile.objects.get(user=user).cv)

                # Reject fake PDF (wrong magic bytes)
                fake_pdf = SimpleUploadedFile(
                    "fake.pdf", b"NOTAPDF", content_type="application/pdf"
                )
                resp = self.client.post(
                    reverse("student:profile_edit"),
                    {"full_name": "Bob Lee", "email": "bob@new.com", "cv": fake_pdf},
                )
                self.assertEqual(resp.status_code, 200)
                self.assertFalse(StudentProfile.objects.get(user=user).cv)

                # Reject oversized PDF (> 5 MB)
                big_pdf = SimpleUploadedFile(
                    "big.pdf",
                    b"%PDF-" + b"0" * (5 * 1024 * 1024 + 10),
                    content_type="application/pdf",
                )
                resp = self.client.post(
                    reverse("student:profile_edit"),
                    {"full_name": "Bob Lee", "email": "bob@new.com", "cv": big_pdf},
                )
                self.assertEqual(resp.status_code, 200)
                self.assertFalse(StudentProfile.objects.get(user=user).cv)

                # Accept valid PDF and persist email change
                good_pdf = SimpleUploadedFile(
                    "cv.pdf", b"%PDF-1.4 valid", content_type="application/pdf"
                )
                resp = self.client.post(
                    reverse("student:profile_edit"),
                    {"full_name": "Bob Lee", "email": "bob@new.com", "cv": good_pdf},
                )
                self.assertRedirects(resp, reverse("student:profile"))
                user.refresh_from_db()
                self.assertEqual(user.email, "bob@new.com")
                self.assertTrue(StudentProfile.objects.get(user=user).cv)

    def test_notifications_mark_read(self):
        user = User.objects.create_user(username="nina", password="StrongPassword123!")
        student = StudentProfile.objects.create(user=user, full_name="Nina Ray")
        app = Application.objects.create(student=student, internship=self.internship)
        n1 = Notification.objects.create(
            student=student, application=app, message="Shortlisted"
        )
        n2 = Notification.objects.create(
            student=student, application=app, message="Selected"
        )
        self.client.force_login(user)

        self.assertEqual(student.unread_notifications_count, 2)
        self.client.post(reverse("student:mark_notification_read", args=[n1.pk]))
        self.assertEqual(student.unread_notifications_count, 1)

        self.client.post(reverse("student:mark_all_read"))
        self.assertEqual(student.unread_notifications_count, 0)
        n2.refresh_from_db()
        self.assertTrue(n2.is_read)
