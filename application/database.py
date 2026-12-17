import sqlite3
import json
from pathlib import Path


DATABASE_PATH = Path(__file__).parent / "bgv_database.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_table():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            job_role TEXT NOT NULL,
            experience INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS resume_screenings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            extracted_text TEXT NOT NULL,
            detected_skills TEXT NOT NULL,
            required_skills TEXT NOT NULL,
            matched_skills TEXT NOT NULL,
            missing_skills TEXT NOT NULL,
            match_percentage REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id)
                REFERENCES candidates(id)
                ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS employment_verifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            company_name TEXT NOT NULL,
            job_title TEXT NOT NULL,
            employment_start_date TEXT NOT NULL,
            employment_end_date TEXT,
            verification_status TEXT NOT NULL DEFAULT 'Pending',
            reviewer_comments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id)
                REFERENCES candidates(id)
                ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS education_verifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            institution_name TEXT NOT NULL,
            qualification TEXT NOT NULL,
            field_of_study TEXT NOT NULL,
            education_start_date TEXT NOT NULL,
            education_end_date TEXT NOT NULL,
            verification_status TEXT NOT NULL DEFAULT 'Pending',
            reviewer_comments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id)
                REFERENCES candidates(id)
                ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS education_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            education_verification_id INTEGER NOT NULL,
            document_type TEXT NOT NULL,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (education_verification_id)
                REFERENCES education_verifications(id)
                ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS identity_verifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            document_type TEXT NOT NULL,
            document_last_four TEXT NOT NULL,
            name_on_document TEXT NOT NULL,
            verification_status TEXT NOT NULL DEFAULT 'Pending',
            reviewer_comments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id)
                REFERENCES candidates(id)
                ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS address_verifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            address_line1 TEXT NOT NULL,
            address_line2 TEXT,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            postal_code TEXT NOT NULL,
            country TEXT NOT NULL,
            address_type TEXT NOT NULL,
            verification_status TEXT NOT NULL DEFAULT 'Pending',
            reviewer_comments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id)
                REFERENCES candidates(id)
                ON DELETE CASCADE
        )
    """)

    # User authentication table

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'HR',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


# --------------------------------------------------
# Candidate functions
# --------------------------------------------------

def save_candidate(full_name, email, phone, job_role, experience):
    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO candidates
            (full_name, email, phone, job_role, experience)
            VALUES (?, ?, ?, ?, ?)
        """, (full_name, email, phone, job_role, experience))

        connection.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()


def get_all_candidates():
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM candidates
            ORDER BY id DESC
        """).fetchall()

    finally:
        connection.close()


def get_candidate_by_id(candidate_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM candidates
            WHERE id = ?
        """, (candidate_id,)).fetchone()

    finally:
        connection.close()


# --------------------------------------------------
# Resume screening functions
# --------------------------------------------------

def save_screening(
    candidate_id,
    original_filename,
    stored_filename,
    extracted_text,
    detected_skills,
    required_skills,
    matched_skills,
    missing_skills,
    match_percentage
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO resume_screenings (
                candidate_id,
                original_filename,
                stored_filename,
                extracted_text,
                detected_skills,
                required_skills,
                matched_skills,
                missing_skills,
                match_percentage
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            candidate_id,
            original_filename,
            stored_filename,
            extracted_text,
            json.dumps(detected_skills),
            json.dumps(required_skills),
            json.dumps(matched_skills),
            json.dumps(missing_skills),
            match_percentage
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_all_screenings():
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT
                resume_screenings.*,
                candidates.full_name,
                candidates.email,
                candidates.job_role
            FROM resume_screenings
            JOIN candidates
            ON resume_screenings.candidate_id = candidates.id
            ORDER BY resume_screenings.id DESC
        """).fetchall()

    finally:
        connection.close()


def get_screening_by_id(screening_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT
                resume_screenings.*,
                candidates.full_name,
                candidates.email,
                candidates.job_role
            FROM resume_screenings
            JOIN candidates
            ON resume_screenings.candidate_id = candidates.id
            WHERE resume_screenings.id = ?
        """, (screening_id,)).fetchone()

    finally:
        connection.close()


# --------------------------------------------------
# Employment verification functions
# --------------------------------------------------

def save_employment_verification(
    candidate_id,
    company_name,
    job_title,
    employment_start_date,
    employment_end_date
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO employment_verifications (
                candidate_id,
                company_name,
                job_title,
                employment_start_date,
                employment_end_date
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            candidate_id,
            company_name,
            job_title,
            employment_start_date,
            employment_end_date
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_employment_verifications(candidate_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM employment_verifications
            WHERE candidate_id = ?
            ORDER BY id DESC
        """, (candidate_id,)).fetchall()

    finally:
        connection.close()


def update_employment_status(
    verification_id,
    verification_status,
    reviewer_comments
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE employment_verifications
            SET
                verification_status = ?,
                reviewer_comments = ?
            WHERE id = ?
        """, (
            verification_status,
            reviewer_comments,
            verification_id
        ))

        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()


def get_all_employment_verifications():
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT
                employment_verifications.*,
                candidates.full_name,
                candidates.email
            FROM employment_verifications
            JOIN candidates
            ON employment_verifications.candidate_id = candidates.id
            ORDER BY employment_verifications.id DESC
        """).fetchall()

    finally:
        connection.close()


# --------------------------------------------------
# Education verification functions
# --------------------------------------------------

def save_education_verification(
    candidate_id,
    institution_name,
    qualification,
    field_of_study,
    education_start_date,
    education_end_date
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO education_verifications (
                candidate_id,
                institution_name,
                qualification,
                field_of_study,
                education_start_date,
                education_end_date
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            candidate_id,
            institution_name,
            qualification,
            field_of_study,
            education_start_date,
            education_end_date
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_education_verifications(candidate_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM education_verifications
            WHERE candidate_id = ?
            ORDER BY id DESC
        """, (candidate_id,)).fetchall()

    finally:
        connection.close()


def get_all_education_verifications():
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT
                education_verifications.*,
                candidates.full_name,
                candidates.email
            FROM education_verifications
            JOIN candidates
            ON education_verifications.candidate_id = candidates.id
            ORDER BY education_verifications.id DESC
        """).fetchall()

    finally:
        connection.close()


def update_education_status(
    verification_id,
    verification_status,
    reviewer_comments
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE education_verifications
            SET
                verification_status = ?,
                reviewer_comments = ?
            WHERE id = ?
        """, (
            verification_status,
            reviewer_comments,
            verification_id
        ))

        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()


# --------------------------------------------------
# Education document functions
# --------------------------------------------------

def save_education_document(
    education_verification_id,
    document_type,
    original_filename,
    stored_filename
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO education_documents (
                education_verification_id,
                document_type,
                original_filename,
                stored_filename
            )
            VALUES (?, ?, ?, ?)
        """, (
            education_verification_id,
            document_type,
            original_filename,
            stored_filename
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_education_documents(education_verification_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM education_documents
            WHERE education_verification_id = ?
            ORDER BY id DESC
        """, (education_verification_id,)).fetchall()

    finally:
        connection.close()


def get_education_document_by_id(document_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM education_documents
            WHERE id = ?
        """, (document_id,)).fetchone()

    finally:
        connection.close()


# --------------------------------------------------
# Identity verification functions
# --------------------------------------------------

def save_identity_verification(
    candidate_id,
    document_type,
    document_last_four,
    name_on_document
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO identity_verifications (
                candidate_id,
                document_type,
                document_last_four,
                name_on_document
            )
            VALUES (?, ?, ?, ?)
        """, (
            candidate_id,
            document_type,
            document_last_four,
            name_on_document
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_identity_verifications(candidate_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM identity_verifications
            WHERE candidate_id = ?
            ORDER BY id DESC
        """, (candidate_id,)).fetchall()

    finally:
        connection.close()


def get_all_identity_verifications():
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT
                identity_verifications.*,
                candidates.full_name,
                candidates.email
            FROM identity_verifications
            JOIN candidates
            ON identity_verifications.candidate_id = candidates.id
            ORDER BY identity_verifications.id DESC
        """).fetchall()

    finally:
        connection.close()


def update_identity_status(
    verification_id,
    verification_status,
    reviewer_comments
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE identity_verifications
            SET
                verification_status = ?,
                reviewer_comments = ?
            WHERE id = ?
        """, (
            verification_status,
            reviewer_comments,
            verification_id
        ))

        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()


# --------------------------------------------------
# Address verification functions
# --------------------------------------------------

def save_address_verification(
    candidate_id,
    address_line1,
    address_line2,
    city,
    state,
    postal_code,
    country,
    address_type
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO address_verifications (
                candidate_id,
                address_line1,
                address_line2,
                city,
                state,
                postal_code,
                country,
                address_type
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            candidate_id,
            address_line1,
            address_line2,
            city,
            state,
            postal_code,
            country,
            address_type
        ))

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_address_verifications(candidate_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM address_verifications
            WHERE candidate_id = ?
            ORDER BY id DESC
        """, (candidate_id,)).fetchall()

    finally:
        connection.close()


def get_all_address_verifications():
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT
                address_verifications.*,
                candidates.full_name,
                candidates.email
            FROM address_verifications
            JOIN candidates
            ON address_verifications.candidate_id = candidates.id
            ORDER BY address_verifications.id DESC
        """).fetchall()

    finally:
        connection.close()


def update_address_status(
    verification_id,
    verification_status,
    reviewer_comments
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE address_verifications
            SET
                verification_status = ?,
                reviewer_comments = ?
            WHERE id = ?
        """, (
            verification_status,
            reviewer_comments,
            verification_id
        ))

        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()


# --------------------------------------------------
# Dashboard statistics
# --------------------------------------------------

def get_dashboard_stats():
    connection = get_connection()

    try:
        total_candidates = connection.execute("""
            SELECT COUNT(*) FROM candidates
        """).fetchone()[0]

        total_screenings = connection.execute("""
            SELECT COUNT(*) FROM resume_screenings
        """).fetchone()[0]

        verification_tables = [
            "employment_verifications",
            "education_verifications",
            "identity_verifications",
            "address_verifications"
        ]

        pending_verifications = 0
        completed_verifications = 0
        failed_verifications = 0
        total_verifications = 0

        for table in verification_tables:
            counts = connection.execute(f"""
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE
                        WHEN verification_status = 'Pending'
                        THEN 1 ELSE 0
                    END) AS pending,
                    SUM(CASE
                        WHEN verification_status = 'Verified'
                        THEN 1 ELSE 0
                    END) AS completed,
                    SUM(CASE
                        WHEN verification_status = 'Failed'
                        THEN 1 ELSE 0
                    END) AS failed
                FROM {table}
            """).fetchone()

            total_verifications += counts["total"]
            pending_verifications += counts["pending"] or 0
            completed_verifications += counts["completed"] or 0
            failed_verifications += counts["failed"] or 0

        return {
            "total_candidates": total_candidates,
            "total_screenings": total_screenings,
            "total_verifications": total_verifications,
            "pending_verifications": pending_verifications,
            "completed_verifications": completed_verifications,
            "failed_verifications": failed_verifications
        }

    finally:
        connection.close()


# --------------------------------------------------
# User authentication functions
# --------------------------------------------------

def save_user(full_name, email, password_hash, role="HR"):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                role
            )
            VALUES (?, ?, ?, ?)
        """, (
            full_name,
            email,
            password_hash,
            role
        ))

        connection.commit()
        return cursor.lastrowid

    except sqlite3.IntegrityError:
        return None

    finally:
        connection.close()


def get_user_by_email(email):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM users
            WHERE email = ?
        """, (email,)).fetchone()

    finally:
        connection.close()


def get_user_by_id(user_id):
    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

    finally:
        connection.close()