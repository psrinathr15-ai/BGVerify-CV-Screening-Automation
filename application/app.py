from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    send_from_directory,
    session
)

from database import (
    create_table,
    get_connection,
    save_user,
    get_user_by_email,
    save_candidate,
    get_all_candidates,
    get_candidate_by_id,
    save_screening,
    get_all_screenings,
    get_screening_by_id,
    save_employment_verification,
    get_all_employment_verifications,
    update_employment_status,
    save_education_verification,
    get_all_education_verifications,
    update_education_status,
    save_education_document,
    get_education_documents,
    get_education_document_by_id,
    save_identity_verification,
    get_identity_verifications,
    get_all_identity_verifications,
    update_identity_status,
    save_address_verification,
    get_all_address_verifications,
    update_address_status,
    get_dashboard_stats
)

from skill_extractor import extract_skills
from job_matcher import match_skills

from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from pathlib import Path
from datetime import date
import pymupdf
from docx import Document
import re
import uuid
import json
import os


app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "BGVERIFY_SECRET_KEY",
    "development-secret-key-change-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

UPLOAD_FOLDER = Path(__file__).parent / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

EDUCATION_UPLOAD_FOLDER = UPLOAD_FOLDER / "education_documents"
EDUCATION_UPLOAD_FOLDER.mkdir(exist_ok=True)

EDUCATION_DOCUMENT_TYPES = {
    "Degree Certificate",
    "Marksheet",
    "Transcript",
    "Other"
}

IDENTITY_DOCUMENT_TYPES = {
    "Aadhaar Card",
    "PAN Card",
    "Passport",
    "Driving Licence",
    "Voter ID",
    "Other"
}

ADDRESS_TYPES = {
    "Current",
    "Permanent"
}

ALLOWED_EXTENSIONS = {"pdf", "docx"}

DEFAULT_REQUIRED_SKILLS = [
    "Python",
    "Playwright",
    "Pytest",
    "Selenium",
    "SQL",
    "API Testing"
]

VERIFICATION_STATUSES = [
    "Pending",
    "In Progress",
    "Verified",
    "Failed",
    "Requires Review"
]

create_table()


# --------------------------------------------------
# Authentication
# --------------------------------------------------

@app.before_request
def require_login():

    allowed_endpoints = {
        "login",
        "setup_admin",
        "static"
    }

    if request.endpoint in allowed_endpoints:
        return None

    if "user_id" not in session:
        return redirect(url_for("login"))

    return None


@app.route("/setup-admin", methods=["GET", "POST"])
def setup_admin():

    connection = get_connection()

    try:
        user_count = connection.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]
    finally:
        connection.close()

    if user_count > 0:
        return redirect(url_for("login"))

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not full_name or not email:
            return render_template(
                "setup_admin.html",
                error="Enter your name and email."
            )

        if not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ):
            return render_template(
                "setup_admin.html",
                error="Enter a valid email address."
            )

        if len(password) < 8:
            return render_template(
                "setup_admin.html",
                error="Password must contain at least 8 characters."
            )

        if password != confirm_password:
            return render_template(
                "setup_admin.html",
                error="Passwords do not match."
            )

        password_hash = generate_password_hash(password)

        user_id = save_user(
            full_name,
            email,
            password_hash,
            "Admin"
        )

        if user_id is None:
            return render_template(
                "setup_admin.html",
                error="Unable to create admin account."
            )

        return redirect(url_for("login", registered="1"))

    return render_template("setup_admin.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("home"))

    error = None

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        user = get_user_by_email(email)

        if user and check_password_hash(
            user["password_hash"],
            password
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["user_role"] = user["role"]

            return redirect(url_for("home"))

        error = "Invalid email address or password."

    return render_template(
        "login.html",
        error=error
    )


@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# --------------------------------------------------
# Admin User Management
# --------------------------------------------------

@app.route("/manage-users", methods=["GET", "POST"])
def manage_users():

    if session.get("user_role") != "Admin":
        return "Access denied. Admin privileges required.", 403

    error = None
    success = None

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        role = request.form.get(
            "role", ""
        ).strip()

        if not full_name or len(full_name) > 100:
            error = "Enter a valid full name."

        elif not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ):
            error = "Enter a valid email address."

        elif len(password) < 8:
            error = "Password must contain at least 8 characters."

        elif role not in {"Admin", "HR", "Verifier"}:
            error = "Select a valid role."

        else:
            connection = get_connection()

            try:
                existing_user = connection.execute(
                    "SELECT id FROM users WHERE email = ?",
                    (email,)
                ).fetchone()

                if existing_user:
                    error = "This email address is already registered."

                else:
                    password_hash = generate_password_hash(password)

                    connection.execute(
                        """
                        INSERT INTO users
                        (full_name, email, password_hash, role)
                        VALUES (?, ?, ?, ?)
                        """,
                        (full_name, email, password_hash, role)
                    )

                    connection.commit()
                    success = "User account created successfully."

            except Exception:
                connection.rollback()
                app.logger.exception("User creation failed")
                error = "Unable to create user account."

            finally:
                connection.close()

    connection = get_connection()

    try:
        users = connection.execute(
            """
            SELECT id, full_name, email, role
            FROM users
            ORDER BY id DESC
            """
        ).fetchall()
    finally:
        connection.close()

    return render_template(
        "manage_users.html",
        users=users,
        error=error,
        success=success
    )


# --------------------------------------------------
# Helper Functions
# --------------------------------------------------

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def extract_pdf_text(file_path):

    text = ""

    with pymupdf.open(file_path) as pdf:
        for page in pdf:
            text += page.get_text()

    return text


def extract_docx_text(file_path):

    document = Document(file_path)

    text = []

    for paragraph in document.paragraphs:
        text.append(paragraph.text)

    return "\n".join(text)


def valid_text(value, minimum_length, maximum_length):

    if not value:
        return False

    if len(value) < minimum_length or len(value) > maximum_length:
        return False

    if not any(char.isalpha() for char in value):
        return False

    if not all(
        char.isalnum() or char in " &.,'-()/"
        for char in value
    ):
        return False

    return True


# --------------------------------------------------
# Dashboard
# --------------------------------------------------

@app.route("/")
def home():

    candidates = get_all_candidates()
    stats = get_dashboard_stats()

    return render_template(
        "index.html",
        candidates=candidates,
        stats=stats
    )


# --------------------------------------------------
# Candidate Registration
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register_candidate():

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        phone = request.form.get(
            "phone", ""
        ).strip()

        job_role = request.form.get(
            "job_role", ""
        ).strip()

        experience = request.form.get(
            "experience", ""
        ).strip()

        if not full_name or len(full_name) > 100:
            return render_template(
                "register_candidate.html",
                error="Enter a valid name."
            )

        if not all(
            char.isalpha() or char in " '-"
            for char in full_name
        ):
            return render_template(
                "register_candidate.html",
                error="Name can contain only letters, spaces, hyphens and apostrophes."
            )

        if not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ):
            return render_template(
                "register_candidate.html",
                error="Enter a valid email address."
            )

        if not re.fullmatch(
            r"[0-9+() -]{7,20}",
            phone
        ):
            return render_template(
                "register_candidate.html",
                error="Enter a valid phone number."
            )

        if not 7 <= sum(
            char.isdigit() for char in phone
        ) <= 15:
            return render_template(
                "register_candidate.html",
                error="Phone number must contain 7 to 15 digits."
            )

        if not job_role or len(job_role) > 100:
            return render_template(
                "register_candidate.html",
                error="Enter a valid job role."
            )

        try:
            experience = int(experience)

            if not 0 <= experience <= 50:
                raise ValueError

        except ValueError:
            return render_template(
                "register_candidate.html",
                error="Experience must be between 0 and 50 years."
            )

        success = save_candidate(
            full_name,
            email,
            phone,
            job_role,
            experience
        )

        if not success:
            return render_template(
                "register_candidate.html",
                error="This email address is already registered."
            )

        return redirect(url_for("home"))

    return render_template("register_candidate.html")


# --------------------------------------------------
# Candidate Details
# --------------------------------------------------

@app.route("/candidate/<int:candidate_id>")
def candidate_details(candidate_id):

    candidate = get_candidate_by_id(candidate_id)

    if candidate is None:
        return "Candidate not found", 404

    return render_template(
        "candidate_details.html",
        candidate=candidate
    )


# --------------------------------------------------
# Resume Upload and Screening
# --------------------------------------------------

@app.route("/upload-resume", methods=["GET", "POST"])
def upload_resume():

    candidates = get_all_candidates()

    if request.method == "POST":

        candidate_id = request.form.get(
            "candidate_id", ""
        )

        if not candidate_id.isdigit():
            return render_template(
                "upload_resume.html",
                error="Please select a candidate.",
                candidates=candidates
            )

        candidate = get_candidate_by_id(
            int(candidate_id)
        )

        if candidate is None:
            return render_template(
                "upload_resume.html",
                error="Selected candidate does not exist.",
                candidates=candidates
            )

        if "resume" not in request.files:
            return render_template(
                "upload_resume.html",
                error="Please select a resume.",
                candidates=candidates
            )

        file = request.files["resume"]

        if file.filename == "":
            return render_template(
                "upload_resume.html",
                error="No file selected.",
                candidates=candidates
            )

        if not allowed_file(file.filename):
            return render_template(
                "upload_resume.html",
                error="Only PDF and DOCX files are allowed.",
                candidates=candidates
            )

        original_filename = secure_filename(
            file.filename
        )

        extension = original_filename.rsplit(
            ".", 1
        )[1].lower()

        unique_filename = (
            f"{uuid.uuid4().hex}.{extension}"
        )

        file_path = UPLOAD_FOLDER / unique_filename

        try:

            file.save(file_path)

            if extension == "pdf":
                extracted_text = extract_pdf_text(file_path)
            else:
                extracted_text = extract_docx_text(file_path)

            if not extracted_text.strip():

                file_path.unlink(missing_ok=True)

                return render_template(
                    "upload_resume.html",
                    error="No readable text found in the resume.",
                    candidates=candidates
                )

            detected_skills = extract_skills(
                extracted_text
            )

            required_skills_input = request.form.get(
                "required_skills", ""
            ).strip()

            if required_skills_input:

                required_skills = [
                    skill.strip()
                    for skill in required_skills_input.split(",")
                    if skill.strip()
                ]

            else:
                required_skills = DEFAULT_REQUIRED_SKILLS

            match_results = match_skills(
                detected_skills,
                required_skills
            )

            screening_id = save_screening(
                candidate_id=int(candidate_id),
                original_filename=original_filename,
                stored_filename=unique_filename,
                extracted_text=extracted_text,
                detected_skills=detected_skills,
                required_skills=required_skills,
                matched_skills=match_results["matched_skills"],
                missing_skills=match_results["missing_skills"],
                match_percentage=match_results["match_percentage"]
            )

            return render_template(
                "upload_resume.html",
                success="Resume screened and results saved successfully!",
                candidates=candidates,
                selected_candidate_id=int(candidate_id),
                detected_skills=detected_skills,
                match_results=match_results,
                required_skills=required_skills,
                extracted_text=extracted_text,
                screening_id=screening_id
            )

        except Exception:

            file_path.unlink(missing_ok=True)

            app.logger.exception(
                "Resume processing failed"
            )

            return render_template(
                "upload_resume.html",
                error="Unable to process or save this resume.",
                candidates=candidates
            )

    return render_template(
        "upload_resume.html",
        candidates=candidates
    )


# --------------------------------------------------
# Screening History
# --------------------------------------------------

@app.route("/screening-history")
def screening_history():

    screenings = get_all_screenings()

    return render_template(
        "screening_history.html",
        screenings=screenings
    )


# --------------------------------------------------
# Screening Report
# --------------------------------------------------

@app.route("/screening-report/<int:screening_id>")
def screening_report(screening_id):

    screening = get_screening_by_id(screening_id)

    if screening is None:
        return "Screening report not found", 404

    report = dict(screening)

    report["detected_skills"] = json.loads(
        report["detected_skills"]
    )

    report["required_skills"] = json.loads(
        report["required_skills"]
    )

    report["matched_skills"] = json.loads(
        report["matched_skills"]
    )

    report["missing_skills"] = json.loads(
        report["missing_skills"]
    )

    return render_template(
        "screening_report.html",
        report=report
    )


# --------------------------------------------------
# Employment Verification Form
# --------------------------------------------------

@app.route("/employment-verification", methods=["GET", "POST"])
def employment_verification():

    candidates = get_all_candidates()

    if request.method == "POST":

        candidate_id = request.form.get(
            "candidate_id", ""
        ).strip()

        company_name = request.form.get(
            "company_name", ""
        ).strip()

        job_title = request.form.get(
            "job_title", ""
        ).strip()

        start_date = request.form.get(
            "employment_start_date", ""
        ).strip()

        end_date = request.form.get(
            "employment_end_date", ""
        ).strip()

        if not candidate_id.isdigit():
            return render_template(
                "employment_verification.html",
                candidates=candidates,
                error="Please select a valid candidate."
            )

        candidate = get_candidate_by_id(
            int(candidate_id)
        )

        if candidate is None:
            return render_template(
                "employment_verification.html",
                candidates=candidates,
                error="Selected candidate does not exist."
            )

        if not valid_text(company_name, 2, 150):
            return render_template(
                "employment_verification.html",
                candidates=candidates,
                error="Enter a valid company name."
            )

        if not valid_text(job_title, 2, 100):
            return render_template(
                "employment_verification.html",
                candidates=candidates,
                error="Enter a valid job title."
            )

        try:

            start = date.fromisoformat(start_date)

            if end_date:
                end = date.fromisoformat(end_date)

                if end < start:
                    raise ValueError

            if start > date.today():
                raise ValueError

        except ValueError:
            return render_template(
                "employment_verification.html",
                candidates=candidates,
                error="Enter valid employment dates."
            )

        save_employment_verification(
            candidate_id=int(candidate_id),
            company_name=company_name,
            job_title=job_title,
            employment_start_date=start_date,
            employment_end_date=end_date if end_date else None
        )

        return redirect(
            url_for("employment_verification", saved="1")
        )

    success = None

    if request.args.get("saved") == "1":
        success = "Employment details saved successfully!"

    return render_template(
        "employment_verification.html",
        candidates=candidates,
        success=success
    )


# --------------------------------------------------
# Employment Verification History
# --------------------------------------------------

@app.route("/employment-history")
def employment_history():

    records = get_all_employment_verifications()

    return render_template(
        "employment_history.html",
        records=records
    )


# --------------------------------------------------
# Update Employment Verification Status
# --------------------------------------------------

@app.route(
    "/update-employment-status/<int:verification_id>",
    methods=["POST"]
)
def update_employment_verification_status(verification_id):

    verification_status = request.form.get(
        "verification_status", ""
    ).strip()

    reviewer_comments = request.form.get(
        "reviewer_comments", ""
    ).strip()

    if verification_status not in VERIFICATION_STATUSES:
        return "Invalid verification status", 400

    if len(reviewer_comments) > 1000:
        return "Reviewer comments cannot exceed 1000 characters", 400

    updated = update_employment_status(
        verification_id,
        verification_status,
        reviewer_comments
    )

    if not updated:
        return "Employment verification record not found", 404

    return redirect(url_for("employment_history"))


# --------------------------------------------------
# Education Verification Form
# --------------------------------------------------

@app.route("/education-verification", methods=["GET", "POST"])
def education_verification():

    candidates = get_all_candidates()

    if request.method == "POST":

        candidate_id = request.form.get(
            "candidate_id", ""
        ).strip()

        institution_name = request.form.get(
            "institution_name", ""
        ).strip()

        qualification = request.form.get(
            "qualification", ""
        ).strip()

        field_of_study = request.form.get(
            "field_of_study", ""
        ).strip()

        start_date = request.form.get(
            "education_start_date", ""
        ).strip()

        end_date = request.form.get(
            "education_end_date", ""
        ).strip()

        if not candidate_id.isdigit():
            return render_template(
                "education_verification.html",
                candidates=candidates,
                error="Please select a valid candidate."
            )

        candidate = get_candidate_by_id(int(candidate_id))

        if candidate is None:
            return render_template(
                "education_verification.html",
                candidates=candidates,
                error="Selected candidate does not exist."
            )

        if not valid_text(institution_name, 2, 200):
            return render_template(
                "education_verification.html",
                candidates=candidates,
                error="Enter a valid institution name."
            )

        if not valid_text(qualification, 2, 100):
            return render_template(
                "education_verification.html",
                candidates=candidates,
                error="Enter a valid qualification."
            )

        if not valid_text(field_of_study, 2, 100):
            return render_template(
                "education_verification.html",
                candidates=candidates,
                error="Enter a valid field of study."
            )

        try:

            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)

            if start > date.today():
                raise ValueError

            if end > date.today():
                raise ValueError

            if end < start:
                raise ValueError

        except ValueError:
            return render_template(
                "education_verification.html",
                candidates=candidates,
                error="Enter valid education dates. The end date cannot be before the start date or in the future."
            )

        save_education_verification(
            candidate_id=int(candidate_id),
            institution_name=institution_name,
            qualification=qualification,
            field_of_study=field_of_study,
            education_start_date=start_date,
            education_end_date=end_date
        )

        return redirect(
            url_for("education_verification", saved="1")
        )

    success = None

    if request.args.get("saved") == "1":
        success = "Education details saved successfully!"

    return render_template(
        "education_verification.html",
        candidates=candidates,
        success=success
    )


# --------------------------------------------------
# Education Verification History
# --------------------------------------------------

@app.route("/education-history")
def education_history():

    records = get_all_education_verifications()

    return render_template(
        "education_history.html",
        records=records
    )


# --------------------------------------------------
# Individual Education Verification Review
# --------------------------------------------------

@app.route("/education-review/<int:verification_id>")
def education_review(verification_id):

    records = get_all_education_verifications()

    record = next(
        (
            item for item in records
            if item["id"] == verification_id
        ),
        None
    )

    if record is None:
        return "Education verification record not found", 404

    documents = get_education_documents(verification_id)

    upload_success = request.args.get("uploaded") == "1"
    upload_count = request.args.get("count", "0")

    return render_template(
        "education_review.html",
        record=record,
        documents=documents,
        document_types=sorted(EDUCATION_DOCUMENT_TYPES),
        verification_statuses=VERIFICATION_STATUSES,
        upload_success=upload_success,
        upload_count=upload_count
    )


# --------------------------------------------------
# Upload Multiple Education Documents
# --------------------------------------------------

@app.route(
    "/upload-education-documents/<int:verification_id>",
    methods=["POST"]
)
def upload_education_documents(verification_id):

    records = get_all_education_verifications()

    record = next(
        (
            item for item in records
            if item["id"] == verification_id
        ),
        None
    )

    if record is None:
        return "Education verification record not found", 404

    document_type = request.form.get(
        "document_type", ""
    ).strip()

    if document_type not in EDUCATION_DOCUMENT_TYPES:
        return "Select a valid document type", 400

    uploaded_files = request.files.getlist("documents")

    if not uploaded_files or all(
        file.filename == "" for file in uploaded_files
    ):
        return "Select at least one document to upload", 400

    files_to_save = []

    for file in uploaded_files:

        if not file or file.filename == "":
            continue

        original_filename = secure_filename(file.filename)

        if not original_filename or "." not in original_filename:
            return "A selected file has an invalid filename", 400

        extension = original_filename.rsplit(".", 1)[1].lower()

        if extension not in ALLOWED_EXTENSIONS:
            return "Only PDF and DOCX documents are allowed", 400

        stored_filename = f"{uuid.uuid4().hex}.{extension}"

        files_to_save.append(
            (file, original_filename, stored_filename)
        )

    saved_paths = []

    try:

        for file, original_filename, stored_filename in files_to_save:

            file_path = EDUCATION_UPLOAD_FOLDER / stored_filename

            file.save(file_path)
            saved_paths.append(file_path)

            save_education_document(
                education_verification_id=verification_id,
                document_type=document_type,
                original_filename=original_filename,
                stored_filename=stored_filename
            )

    except Exception:

        for saved_path in saved_paths:
            saved_path.unlink(missing_ok=True)

        app.logger.exception("Education document upload failed")

        return "Unable to save the education documents", 500

    return redirect(
        url_for(
            "education_review",
            verification_id=verification_id,
            uploaded="1",
            count=len(files_to_save)
        )
    )


# --------------------------------------------------
# View Uploaded Education Document
# --------------------------------------------------

@app.route("/education-document/<int:document_id>")
def view_education_document(document_id):

    document = get_education_document_by_id(document_id)

    if document is None:
        return "Education document not found", 404

    return send_from_directory(
        EDUCATION_UPLOAD_FOLDER,
        document["stored_filename"],
        as_attachment=False,
        download_name=document["original_filename"]
    )


# --------------------------------------------------
# Update Education Verification Status
# --------------------------------------------------

@app.route(
    "/update-education-status/<int:verification_id>",
    methods=["POST"]
)
def update_education_verification_status(verification_id):

    verification_status = request.form.get(
        "verification_status", ""
    ).strip()

    reviewer_comments = request.form.get(
        "reviewer_comments", ""
    ).strip()

    if verification_status not in VERIFICATION_STATUSES:
        return "Invalid verification status", 400

    if len(reviewer_comments) > 1000:
        return "Reviewer comments cannot exceed 1000 characters", 400

    updated = update_education_status(
        verification_id,
        verification_status,
        reviewer_comments
    )

    if not updated:
        return "Education verification record not found", 404

    return redirect(
        url_for(
            "education_review",
            verification_id=verification_id
        )
    )


# --------------------------------------------------
# Identity Verification Form
# --------------------------------------------------

@app.route("/identity-verification", methods=["GET", "POST"])
def identity_verification():

    candidates = get_all_candidates()

    if request.method == "POST":

        candidate_id = request.form.get(
            "candidate_id", ""
        ).strip()

        document_type = request.form.get(
            "document_type", ""
        ).strip()

        document_last_four = request.form.get(
            "document_last_four", ""
        ).strip()

        name_on_document = request.form.get(
            "name_on_document", ""
        ).strip()

        if not candidate_id.isdigit():
            return render_template(
                "identity_verification.html",
                candidates=candidates,
                error="Please select a valid candidate."
            )

        candidate = get_candidate_by_id(int(candidate_id))

        if candidate is None:
            return render_template(
                "identity_verification.html",
                candidates=candidates,
                error="Selected candidate does not exist."
            )

        if document_type not in IDENTITY_DOCUMENT_TYPES:
            return render_template(
                "identity_verification.html",
                candidates=candidates,
                error="Select a valid identity document type."
            )

        if not re.fullmatch(r"[A-Za-z0-9]{4}", document_last_four):
            return render_template(
                "identity_verification.html",
                candidates=candidates,
                error="Enter exactly four letters or numbers for the document number."
            )

        if not valid_text(name_on_document, 2, 100):
            return render_template(
                "identity_verification.html",
                candidates=candidates,
                error="Enter a valid name as printed on the document."
            )

        save_identity_verification(
            candidate_id=int(candidate_id),
            document_type=document_type,
            document_last_four=document_last_four,
            name_on_document=name_on_document
        )

        return redirect(
            url_for("identity_verification", saved="1")
        )

    success = None

    if request.args.get("saved") == "1":
        success = "Identity details saved successfully!"

    return render_template(
        "identity_verification.html",
        candidates=candidates,
        success=success
    )


# --------------------------------------------------
# Identity Verification History
# --------------------------------------------------

@app.route("/identity-history")
def identity_history():

    records = get_all_identity_verifications()

    return render_template(
        "identity_history.html",
        records=records
    )


# --------------------------------------------------
# Update Identity Verification Status
# --------------------------------------------------

@app.route(
    "/update-identity-status/<int:verification_id>",
    methods=["POST"]
)
def update_identity_verification_status(verification_id):

    verification_status = request.form.get(
        "verification_status", ""
    ).strip()

    reviewer_comments = request.form.get(
        "reviewer_comments", ""
    ).strip()

    if verification_status not in VERIFICATION_STATUSES:
        return "Invalid verification status", 400

    if len(reviewer_comments) > 1000:
        return "Reviewer comments cannot exceed 1000 characters", 400

    updated = update_identity_status(
        verification_id,
        verification_status,
        reviewer_comments
    )

    if not updated:
        return "Identity verification record not found", 404

    return redirect(url_for("identity_history"))


# --------------------------------------------------
# Address Verification Form
# --------------------------------------------------

@app.route("/address-verification", methods=["GET", "POST"])
def address_verification():

    candidates = get_all_candidates()

    if request.method == "POST":

        candidate_id = request.form.get(
            "candidate_id", ""
        ).strip()

        address_type = request.form.get(
            "address_type", ""
        ).strip()

        address_line1 = request.form.get(
            "address_line1", ""
        ).strip()

        address_line2 = request.form.get(
            "address_line2", ""
        ).strip()

        city = request.form.get(
            "city", ""
        ).strip()

        state = request.form.get(
            "state", ""
        ).strip()

        postal_code = request.form.get(
            "postal_code", ""
        ).strip()

        country = request.form.get(
            "country", ""
        ).strip()

        if not candidate_id.isdigit():
            return render_template(
                "address_verification.html",
                candidates=candidates,
                error="Please select a valid candidate."
            )

        candidate = get_candidate_by_id(int(candidate_id))

        if candidate is None:
            return render_template(
                "address_verification.html",
                candidates=candidates,
                error="Selected candidate does not exist."
            )

        if address_type not in ADDRESS_TYPES:
            return render_template(
                "address_verification.html",
                candidates=candidates,
                error="Select a valid address type."
            )

        required_fields = [
            address_line1,
            city,
            state,
            postal_code,
            country
        ]

        if any(not value for value in required_fields):
            return render_template(
                "address_verification.html",
                candidates=candidates,
                error="Please complete all required address fields."
            )

        if (
            len(address_line1) > 200
            or len(address_line2) > 200
            or len(city) > 100
            or len(state) > 100
            or len(postal_code) > 20
            or len(country) > 100
        ):
            return render_template(
                "address_verification.html",
                candidates=candidates,
                error="One or more address fields are too long."
            )

        save_address_verification(
            candidate_id=int(candidate_id),
            address_type=address_type,
            address_line1=address_line1,
            address_line2=address_line2,
            city=city,
            state=state,
            postal_code=postal_code,
            country=country
        )

        return redirect(
            url_for("address_verification", saved="1")
        )

    success = None

    if request.args.get("saved") == "1":
        success = "Address details saved successfully!"

    return render_template(
        "address_verification.html",
        candidates=candidates,
        success=success
    )


# --------------------------------------------------
# Address Verification History
# --------------------------------------------------

@app.route("/address-history")
def address_history():

    records = get_all_address_verifications()

    return render_template(
        "address_history.html",
        records=records
    )


# --------------------------------------------------
# Update Address Verification Status
# --------------------------------------------------

@app.route(
    "/update-address-status/<int:verification_id>",
    methods=["POST"]
)
def update_address_verification_status(verification_id):

    verification_status = request.form.get(
        "verification_status", ""
    ).strip()

    reviewer_comments = request.form.get(
        "reviewer_comments", ""
    ).strip()

    if verification_status not in VERIFICATION_STATUSES:
        return "Invalid verification status", 400

    if len(reviewer_comments) > 1000:
        return "Reviewer comments cannot exceed 1000 characters", 400

    updated = update_address_status(
        verification_id,
        verification_status,
        reviewer_comments
    )

    if not updated:
        return "Address verification record not found", 404

    return redirect(url_for("address_history"))


# --------------------------------------------------
# Request Size Error Handler
# --------------------------------------------------

@app.errorhandler(413)
def request_entity_too_large(error):

    return (
        "Upload too large. The maximum request size is 5 MB.",
        413
    )


# --------------------------------------------------
# Run Application
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)