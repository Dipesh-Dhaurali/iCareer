# iCareer – Student Internship Management System (Project Report)

## 1. About the Project

**iCareer** is a full-stack web application built with **Python** and **Django** that connects university students with companies offering internship opportunities. It replaces manual email applications and scattered spreadsheets with a structured, role-based career management platform where students can build academic profiles, upload validated PDF resumes, apply for active internships, and track application status updates in real time, while companies can publish and manage vacancies, filter applicants, download CVs securely, and update hiring decisions.

---

## 2. What Does This Project Do?

- **Public Portal**: Presents iCareer's overview, features, workflow, partner benefits, live active internship count, partner company count, featured active openings, and contact details.
- **Role-Based Authentication**: Separates **Student**, **Company Administrator**, and **Django Superuser (Admin)** access using email-and-password login (for Students and Companies) and strict route-level guards (`@student_required`, `@company_required`).
- **Internship Discovery & Application**: Allows students to search by keyword/skills, filter by company, view full vacancy and company details, and submit one application per vacancy (enforced by both view checks and a database `UniqueConstraint`).
- **Applicant Screening & Notifications**: Enables companies to manage vacancy lifecycles, filter candidates by vacancy and status, securely view/download student PDF CVs, and update application statuses (`Pending`, `Shortlisted`, `Selected`, `Rejected`), automatically generating in-app notifications for students.
- **Centralized Administration**: Provides Django's built-in Admin Panel (`/admin/`) for superusers to search, filter, and manage all users, profiles, vacancies, applications, and notifications.

---

## 3. Detailed Technology Stack

| Layer | Technology / Tool | Purpose in iCareer |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3.11+ & Django (`6.0.11`) | MVT architecture, URL routing, authentication, CSRF protection, ORM, pagination, and Admin panel |
| **Database** | SQLite (`db.sqlite3`) | Lightweight relational database accessed exclusively through Django ORM |
| **Image Processing** | Pillow (`13.0.0`) | Supports `ImageField` validation and storage for student profile photos and company logos |
| **Frontend Structure** | HTML5 & Django Templates | Reusable layouts (`base.html`, `dashboard_base.html`, `includes/`) and app-specific templates |
| **Styling & UI** | Bootstrap 5.3, Bootstrap Icons & Custom CSS | Responsive grid, dropdowns, modals, collapsible sidebar, and Royal Blue / Purple / Slate SaaS theme (`static/css/style.css`) |
| **Client Interactivity** | Vanilla JavaScript (`static/js/main.js`) | Collapsible sidebar persistence (`localStorage`), confirmation prompts, and client-side PDF checks |
| **Alerts & Charts** | SweetAlert2 & Chart.js | Dynamic Django `messages` popups (`Swal.fire()`), action confirmations, and dashboard doughnut charts |
| **File & Media Storage** | Django Media Files (`media/`) | Organized storage for `student_images/`, `student_cvs/`, and `company_logos/` |

---

## 4. User Roles and Features

### A. Student
Students register and log in via the Student Portal (`/student/register/`, `/student/login/`) using **Email Address and Password**.

**What Students Are Allowed to Do:**
1. **View Student Dashboard (`/student/dashboard/`)**:
   - View **Profile Completion** percentage bar.
   - View application KPIs: Total Applied, Pending, Shortlisted, and Selected.
   - View an interactive **Application Status Breakdown** doughnut chart.
   - View unread notifications and recently posted opportunities.
2. **Manage Profile & PDF CV (`/student/profile/`, `/student/profile/edit/`)**:
   - Update full name, account email, phone, address, university, degree, semester/year, skills, bio, and profile image (JPG/PNG/WEBP, max 3 MB).
   - Upload a **PDF CV** (`media/student_cvs/`) validated on both client and backend (`.pdf` extension, `application/pdf` MIME type, `%PDF` header bytes, max 5 MB).
3. **Browse & Apply for Internships (`/student/internships/`, `/student/internships/<id>/`)**:
   - Search active, non-expired internships by title, required skills, or company name, and filter by company.
   - View complete vacancy and company details.
   - Apply once per vacancy with an optional cover note and SweetAlert2 confirmation.
4. **Track Application History (`/student/applications/`)**:
   - Filter submitted applications by status (`Pending`, `Shortlisted`, `Selected`, `Rejected`) with pagination.
5. **Manage Notifications (`/student/notifications/`)**:
   - View status-change alerts with unread indicators in the topbar and sidebar, and mark individual or all notifications as read.

*Restriction*: Students cannot access `/company/*` routes or `/admin/`.

---

### B. Company Administrator
Companies register and log in via the Company Portal (`/company/register/`, `/company/login/`) using **Email Address and Password**.

**What Companies Are Allowed to Do:**
1. **View Recruiter Dashboard (`/company/dashboard/`)**:
   - View KPIs: Total Vacancies (Active vs. Closed), Total Applicants, Pending Review, and Shortlisted/Selected count.
   - View an interactive **Application Pipeline** doughnut chart, recent applicants, and recent vacancies with applicant counts.
2. **Manage Company Profile (`/company/profile/`, `/company/profile/edit/`)**:
   - Update company name, contact email, phone, address, description, and upload company logo (JPG/PNG/WEBP, max 3 MB).
3. **Full Internship Vacancy CRUD (`/company/vacancies/*`)**:
   - **Create** new vacancies (active vacancies cannot have a past deadline).
   - **View** all posted vacancies with pagination and applicant counts.
   - **Edit** existing vacancy details.
   - **Activate / Deactivate** vacancies (`POST` toggle with SweetAlert2 confirmation).
   - **Delete** vacancies (`POST` delete with SweetAlert2 confirmation).
4. **Candidate Management & Status Updates (`/company/candidates/*`)**:
   - Filter candidates by vacancy and application status.
   - Review candidate profile, academic background, skills, bio, and cover note.
   - Securely view/download candidate PDF CVs (ownership-verified via `internship__company`).
   - Update application status (`Pending`, `Shortlisted`, `Selected`, `Rejected`), automatically creating a `Notification` for the student whenever the status changes.

*Restriction*: Companies cannot access `/student/*` routes, and each company can only edit, delete, or view candidates/CVs for its own vacancies.

---

### C. Django Superuser (Admin Panel)
Superusers log in at `/admin/` using Django's built-in admin authentication.

**What Admins Are Allowed to Do:**
- Manage all `User` accounts and permissions.
- Inspect, search, filter, create, edit, or delete all 5 domain models:
  - `CompanyProfile` (search by company name, username, email; filter by `created_at`)
  - `Internship` (search by title, company, skills; filter by `is_active`, `deadline`, `company`)
  - `StudentProfile` (search by full name, username, email, university, skills; filter by `degree`, `created_at`)
  - `Application` (search by student, internship, company; filter by `status`, `applied_at`)
  - `Notification` (search by student, message; filter by `is_read`, `created_at`)

---

## 5. Detailed Database Design

All authentication accounts use Django's built-in `auth_user` (`User`) model, linked via `OneToOneField` to either `StudentProfile` or `CompanyProfile`.

### 1. `CompanyProfile` (`company_companyprofile`)
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `user` | `OneToOneField(User)` | `on_delete=CASCADE`, `related_name="company_profile"` |
| `company_name` | `CharField(150)` | Required |
| `logo` | `ImageField` | `upload_to="company_logos/"`, optional |
| `email` | `EmailField` | Company contact email |
| `phone` | `CharField(20)` | Required |
| `address` | `TextField` | Optional |
| `description` | `TextField` | Optional |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

### 2. `Internship` (`company_internship`)
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `company` | `ForeignKey(CompanyProfile)` | `on_delete=CASCADE`, `related_name="internships"` |
| `title` | `CharField(200)` | Required |
| `description` | `TextField` | Required |
| `required_skills` | `CharField(300)` | Required |
| `duration` | `CharField(100)` | Required |
| `positions` | `PositiveIntegerField` | Default `1`, validated `>= 1` |
| `deadline` | `DateField` | Required (`>= today` when `is_active=True`) |
| `requirements` | `TextField` | Required |
| `is_active` | `BooleanField` | Default `True` |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

### 3. `StudentProfile` (`student_studentprofile`)
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `user` | `OneToOneField(User)` | `on_delete=CASCADE`, `related_name="student_profile"` |
| `full_name` | `CharField(150)` | Required |
| `phone` | `CharField(20)` | Optional |
| `profile_image` | `ImageField` | `upload_to="student_images/"`, optional |
| `address` | `CharField(255)` | Optional |
| `university` | `CharField(200)` | Optional |
| `degree` | `CharField(150)` | Optional |
| `semester_or_year` | `CharField(50)` | Optional |
| `skills` | `CharField(300)` | Optional |
| `bio` | `TextField` | Optional |
| `cv` | `FileField` | `upload_to="student_cvs/"`, PDF only, max 5 MB |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

### 4. `Application` (`student_application`)
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `student` | `ForeignKey(StudentProfile)` | `on_delete=CASCADE`, `related_name="applications"` |
| `internship` | `ForeignKey(Internship)` | `on_delete=CASCADE`, `related_name="applications"` |
| `cover_note` | `TextField` | Optional |
| `status` | `CharField(20)` | Choices: `Pending`, `Shortlisted`, `Selected`, `Rejected` (default `Pending`) |
| `applied_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |
| **Constraint** | `UniqueConstraint` | `fields=["student", "internship"]`, `name="unique_student_application"` |

### 5. `Notification` (`student_notification`)
| Field | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `student` | `ForeignKey(StudentProfile)` | `on_delete=CASCADE`, `related_name="notifications"` |
| `application` | `ForeignKey(Application)` | `on_delete=CASCADE`, `related_name="notifications"` |
| `message` | `CharField(255)` | Status update message |
| `is_read` | `BooleanField` | Default `False` |
| `created_at` | `DateTimeField` | `auto_now_add=True` |

---

## 6. Entire Project Workflow

1. **Onboarding & Authentication**:
   - Visitors land on `/` where live active internships and partner company counts are loaded from SQLite.
   - Students register at `/student/register/` (creating `User` + `StudentProfile`) and log in at `/student/login/` using email and password.
   - Companies register at `/company/register/` (creating `User` + `CompanyProfile`) and log in at `/company/login/` using email and password.
2. **Vacancy Publishing (Company)**:
   - A company completes its profile/logo and posts an internship vacancy (`is_active=True`, future deadline).
   - The vacancy immediately becomes visible on the public landing page and in the Student Internships list.
3. **Profile Setup & Application (Student)**:
   - A student completes their academic/skills profile and uploads a validated PDF CV (`<= 5 MB`).
   - The student searches/filters vacancies, views details, and submits an application (`status = Pending`). Duplicate applications for the same vacancy are blocked.
4. **Candidate Review & Decision (Company)**:
   - The company filters applicants by vacancy or status, opens the candidate review page, downloads/views the student's PDF CV, and updates the status to `Shortlisted`, `Selected`, or `Rejected`.
5. **Notification & Tracking (Student)**:
   - Changing an application status automatically creates a `Notification` linked to the student and application.
   - The student sees the unread badge in the navbar/sidebar, reads the notification, marks it as read, and sees the updated status in Application History.

```mermaid
flowchart LR
    A["Public Landing Page"] --> B["Company Register / Login"]
    A --> C["Student Register / Login"]
    B --> D["Post Active Vacancy"]
    C --> E["Complete Profile & Upload PDF CV"]
    D --> F["Student Searches & Applies (Pending)"]
    E --> F
    F --> G["Company Reviews Candidate & CV"]
    G --> H["Company Updates Status"]
    H --> I["Auto-Create Notification for Student"]
    I --> J["Student Views Updated Status & Marks Read"]
```

---

## 7. Use Case Diagram

```mermaid
flowchart LR
    Visitor(["Visitor"])
    Student(["Student"])
    Company(["Company Admin"])
    Admin(["Django Superuser"])

    subgraph iCareer System
        UC1["Browse Landing & Public Vacancies"]
        UC2["Register / Login with Email"]
        UC3["Manage Student Profile & PDF CV"]
        UC4["Search, Filter & Apply for Internships"]
        UC5["View Application History & Notifications"]
        UC6["Manage Company Profile & Logo"]
        UC7["Create / Edit / Toggle / Delete Vacancies"]
        UC8["Filter Candidates & Download CV"]
        UC9["Update Application Status"]
        UC10["Manage All Records in Django Admin"]
    end

    Visitor --> UC1
    Visitor --> UC2

    Student --> UC2
    Student --> UC3
    Student --> UC4
    Student --> UC5

    Company --> UC2
    Company --> UC6
    Company --> UC7
    Company --> UC8
    Company --> UC9

    Admin --> UC10
```

---

## 8. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USER ||--o| STUDENT_PROFILE : "1:1 has"
    USER ||--o| COMPANY_PROFILE : "1:1 has"
    COMPANY_PROFILE ||--o{ INTERNSHIP : "1:N posts"
    STUDENT_PROFILE ||--o{ APPLICATION : "1:N submits"
    INTERNSHIP ||--o{ APPLICATION : "1:N receives"
    STUDENT_PROFILE ||--o{ NOTIFICATION : "1:N receives"
    APPLICATION ||--o{ NOTIFICATION : "1:N triggers"

    USER {
        int id PK
        string username UK
        string email
        string password
        bool is_superuser
    }

    COMPANY_PROFILE {
        int id PK
        int user_id FK
        string company_name
        string logo
        string email
        string phone
        text address
        text description
    }

    INTERNSHIP {
        int id PK
        int company_id FK
        string title
        text description
        string required_skills
        string duration
        int positions
        date deadline
        text requirements
        bool is_active
    }

    STUDENT_PROFILE {
        int id PK
        int user_id FK
        string full_name
        string phone
        string profile_image
        string university
        string degree
        string semester_or_year
        string skills
        string cv
    }

    APPLICATION {
        int id PK
        int student_id FK
        int internship_id FK
        text cover_note
        string status
        datetime applied_at
    }

    NOTIFICATION {
        int id PK
        int student_id FK
        int application_id FK
        string message
        bool is_read
        datetime created_at
    }
```
