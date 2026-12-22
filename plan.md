# iCareer – Student Internship Management System (Development Plan)

## 1. Overall Project Architecture

**iCareer** uses a clean, beginner-friendly Django **MVT (Model–View–Template)** architecture with strictly **two domain apps** (`student` and `company`), the main project package (`iCareer`), and Django’s built-in admin panel.

- **Main project (`iCareer`)**: Project settings, root URL routing, media/static configuration, and lightweight public views (landing page, public internship detail, and shared logout).
- **`student` app**: Student authentication, profile & PDF CV management, browsing/searching/filtering internships, applying with duplicate prevention, application history, and status notifications.
- **`company` app**: Company authentication, profile & logo management, vacancy CRUD + activate/deactivate, candidate viewing/filtering, secure CV download, and application status updates.
- **Django Admin**: Built-in superuser management for all models.
- **Database & Media**: SQLite via Django ORM; centralized `media/` directory for uploads.
- **UI & Feedback**: Bootstrap 5 + custom Blue/Purple/White CSS + Vanilla JS + SweetAlert2 (`Swal.fire()`) wired to Django `messages`.

---

## 2. Recommended Folder and File Structure

```text
iCarrier/
├── manage.py
├── requirements.txt
├── db.sqlite3
├── plan.md
├── credential.txt
│
├── iCareer/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── views.py
│   ├── wsgi.py
│   └── asgi.py
│
├── student/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   └── templates/
│       └── student/
│           ├── login.html
│           ├── register.html
│           ├── dashboard.html
│           ├── profile.html
│           ├── profile_edit.html
│           ├── internship_list.html
│           ├── internship_detail.html
│           ├── applications.html
│           └── notifications.html
│
├── company/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   └── templates/
│       └── company/
│           ├── login.html
│           ├── register.html
│           ├── dashboard.html
│           ├── profile.html
│           ├── profile_edit.html
│           ├── vacancy_list.html
│           ├── vacancy_form.html
│           ├── vacancy_detail.html
│           ├── candidate_list.html
│           └── candidate_detail.html
│
├── templates/
│   ├── base.html
│   ├── landing.html
│   ├── public_internship_detail.html
│   └── includes/
│       ├── navbar.html
│       ├── footer.html
│       └── alerts.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
│
└── media/
    ├── student_images/
    ├── student_cvs/
    └── company_logos/
```

---

## 3. Django Application Responsibilities

| Component | Responsibilities |
| :--- | :--- |
| **`iCareer`** | Settings, SQLite & media config, root URLs, landing page with live stats & active opportunities, public vacancy detail, shared POST logout. |
| **`student`** | Student registration/login, profile & CV upload/validation, internship search/filter/apply, application history, and notifications. |
| **`company`** | Company registration/login, profile & logo upload, vacancy CRUD + activate/deactivate, candidate filtering, secure CV download, status updates + notifications. |
| **Django Admin** | Superuser management for all users, profiles, vacancies, applications, and notifications. |

---

## 4. Database Model Design and Relationships

All user accounts use Django's built-in `User` model linked via `OneToOneField`:
- `hasattr(user, 'student_profile')` -> Student
- `hasattr(user, 'company_profile')` -> Company Administrator
- `user.is_superuser` -> Admin

### Models
1. **`CompanyProfile` (`company/models.py`)**: `user` (OneToOneField to `User`), `company_name`, `logo` (`company_logos/`), `email`, `phone`, `address`, `description`, `created_at`, `updated_at`.
2. **`Internship` (`company/models.py`)**: `company` (ForeignKey to `CompanyProfile`), `title`, `description`, `required_skills`, `duration`, `positions`, `deadline`, `requirements`, `is_active`, `created_at`, `updated_at`.
3. **`StudentProfile` (`student/models.py`)**: `user` (OneToOneField to `User`), `full_name`, `phone`, `profile_image` (`student_images/`), `address`, `university`, `degree`, `semester_or_year`, `skills`, `bio`, `cv` (`student_cvs/`), `created_at`, `updated_at`.
4. **`Application` (`student/models.py`)**: `student` (ForeignKey to `StudentProfile`), `internship` (ForeignKey to `Internship`), `cover_note`, `status` (`Pending`, `Shortlisted`, `Selected`, `Rejected`), `applied_at`, `updated_at`, with `UniqueConstraint(fields=['student', 'internship'], name='unique_student_application')`.
5. **`Notification` (`student/models.py`)**: `student` (ForeignKey to `StudentProfile`), `application` (ForeignKey to `Application`), `message`, `is_read`, `created_at`.

---

## 5. Authentication and Role-Management Workflow

- **Separate Registration & Login**: Dedicated `/student/register/`, `/student/login/`, `/company/register/`, and `/company/login/` pages. Login verifies both credentials and profile type so students cannot log in via Company Login and vice versa.
- **Role Guards**: `@student_required` and `@company_required` decorators restrict access to each role's routes.
- **Logout**: Shared CSRF-protected POST `/logout/` view redirecting to the landing page.

---

## 6. Student Module Implementation Plan

- **Dashboard**: Summary counts (Total Applied, Pending, Shortlisted, Selected), unread notifications preview, and recently posted active internships.
- **Profile**: View & edit personal/academic info, email, skills, bio, profile image, and PDF CV.
- **Opportunities**: Search by keyword (`title`, `required_skills`, `company_name`), filter by company, view full vacancy & company details, and apply once per vacancy.
- **Application History**: View company name, position, cover note preview, applied date, status badge, and vacancy detail link.
- **Notifications**: View status update notifications, unread badge in navbar, and mark one/all as read.

---

## 7. Company Module Implementation Plan

- **Dashboard**: Summary counts (Total Vacancies, Active Vacancies, Total Applicants, Shortlisted/Selected), recent vacancies with applicant counts, and recent applications.
- **Profile**: View & edit company details and upload company logo.
- **Vacancy CRUD**: Create, list, view detail, edit, toggle active/inactive, and delete vacancies (enforcing ownership).
- **Candidate Management**: List applicants with `?vacancy=` and `?status=` filters, view candidate profile & cover note, securely view/download PDF CV, and update status (creating a `Notification` for the student on status change).

---

## 8. Django Admin Configuration Plan

Register `CompanyProfile`, `Internship`, `StudentProfile`, `Application`, and `Notification` in `admin.py` with practical `list_display`, `search_fields`, and `list_filter` options.

---

## 9. Media and CV Upload Configuration

- `MEDIA_URL = '/media/'`, `MEDIA_ROOT = BASE_DIR / 'media'`
- Upload folders: `media/student_images/`, `media/student_cvs/`, `media/company_logos/`
- **Backend CV validation**: `.pdf` extension, `application/pdf` content type, `%PDF` magic-byte header check, and max 5 MB file size.
- **Image validation**: JPG, PNG, or WEBP up to 3 MB.

---

## 10. SweetAlert2 Implementation Strategy

- **Dynamic Django Messages**: `templates/includes/alerts.html` renders all Django `messages` via `Swal.fire()`.
- **Confirmations & Client Checks**: `static/js/main.js` intercepts forms with `data-confirm` (apply, delete, toggle, status update) and checks PDF CV type/size on selection using `Swal.fire()`.

---

## 11. Frontend Page and Dashboard Structure

- **Theme**: Blue (`#2563eb`), Purple (`#7c3aed`), and White (`#ffffff`) palette in `static/css/style.css`.
- **Responsive Layouts**: Shared `base.html`, role-aware `navbar.html`, `footer.html`, public `landing.html`, and separate Student and Company dashboards.

---

## 12. URL Routing Plan

- **Root (`iCareer/urls.py`)**: `/`, `/internships/<id>/`, `/logout/`, `/student/`, `/company/`, `/admin/`
- **Student (`student/urls.py`)**: `register/`, `login/`, `dashboard/`, `profile/`, `profile/edit/`, `internships/`, `internships/<id>/`, `internships/<id>/apply/`, `applications/`, `notifications/`, `notifications/<id>/read/`, `notifications/read-all/`
- **Company (`company/urls.py`)**: `register/`, `login/`, `dashboard/`, `profile/`, `profile/edit/`, `vacancies/`, `vacancies/create/`, `vacancies/<id>/`, `vacancies/<id>/edit/`, `vacancies/<id>/toggle/`, `vacancies/<id>/delete/`, `candidates/`, `candidates/<id>/`, `candidates/<id>/status/`, `candidates/<id>/cv/`

---

## 13. Security and Validation Considerations

- CSRF tokens on all POST forms; `@require_POST` on all state-changing actions.
- Ownership checks (`get_object_or_404(..., company=request.user.company_profile)`) on all company edits, deletes, toggles, candidate reviews, and CV downloads.
- Backend validation authoritative on all forms and file uploads.
- Duplicate applications prevented in both view logic and database `UniqueConstraint`.

---

## 14. Step-by-Step Development Phases

1. **Phase 1 – Project Setup**: Virtual environment, Django + Pillow, `iCareer` project, `student` & `company` apps, `settings.py` configuration.
2. **Phase 2 – Models & Admin**: Create models, run migrations, register in Django Admin.
3. **Phase 3 – Shared UI & SweetAlert2**: Base templates, Blue/Purple/White CSS, `alerts.html`, `main.js`, landing page.
4. **Phase 4 – Authentication & Role Guards**: Separate Student/Company login & registration, `@student_required` & `@company_required`, shared logout.
5. **Phase 5 – Company Module**: Dashboard, profile/logo edit, vacancy CRUD + toggle/delete.
6. **Phase 6 – Student Module**: Dashboard, profile/CV edit with strict PDF validation, search/filter, apply flow, application history.
7. **Phase 7 – Candidates, Status & Notifications**: Candidate filtering, secure CV download, status updates generating notifications, mark-read actions.
8. **Phase 8 – Polish & Testing**: Automated `TestCase` suite (`student/tests.py`, `company/tests.py`) and end-to-end verification.

---

## 15. Final Testing Checklist

- [x] Separate Student and Company registration/login + cross-role isolation
- [x] Student profile & PDF CV upload (`.pdf`, `<= 5 MB`) validation
- [x] Internship search, company filter, and duplicate application prevention
- [x] Company profile, logo, and full vacancy CRUD + activate/deactivate
- [x] Candidate filtering, secure CV download, and status updates with student notifications
- [x] SweetAlert2 alerts & confirmations + responsive Blue/Purple/White UI
- [x] Django Admin registration for all 5 models
