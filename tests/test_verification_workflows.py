import sys
import uuid
from pathlib import Path

import pytest

APPLICATION_DIR = Path(__file__).resolve().parents[1] / "application"
sys.path.insert(0, str(APPLICATION_DIR))

import database
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as test_client:
        with test_client.session_transaction() as session:
            session["user_id"] = 2
            session["user_name"] = "Test HR"
            session["user_role"] = "HR"

        yield test_client


@pytest.fixture
def candidate_id():
    candidates = database.get_all_candidates()

    assert candidates, "No candidates found. Register a candidate first."

    return candidates[0]["id"]


def unique_value(prefix):
    suffix = uuid.uuid4().hex[:10].upper()

    letters = "".join(
        chr(65 + int(char, 16))
        for char in suffix
    )

    return f"{prefix} Test {letters}"


# ============================================================
# EMPLOYMENT VERIFICATION
# ============================================================

def test_employment_record_saved(client, candidate_id):
    company = unique_value("TestCompany")

    response = client.post(
        "/employment-verification",
        data={
            "candidate_id": str(candidate_id),
            "company_name": company,
            "job_title": "Software Engineer",
            "employment_start_date": "2020-01-01",
            "employment_end_date": "2022-12-31"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Employment details saved successfully!" in response.data

    records = database.get_all_employment_verifications()

    assert any(
        item["company_name"] == company
        for item in records
    )


def test_employment_history_loads(client):
    response = client.get("/employment-history")

    assert response.status_code == 200


def test_employment_invalid_candidate_rejected(client):
    response = client.post(
        "/employment-verification",
        data={
            "candidate_id": "999999",
            "company_name": unique_value("TestCompany"),
            "job_title": "Software Engineer",
            "employment_start_date": "2020-01-01",
            "employment_end_date": "2022-12-31"
        }
    )

    assert response.status_code == 200
    assert b"candidate does not exist" in response.data.lower()


def test_employment_invalid_date_order_rejected(client, candidate_id):
    response = client.post(
        "/employment-verification",
        data={
            "candidate_id": str(candidate_id),
            "company_name": unique_value("TestCompany"),
            "job_title": "Software Engineer",
            "employment_start_date": "2022-01-01",
            "employment_end_date": "2020-01-01"
        }
    )

    assert response.status_code == 200
    assert b"date" in response.data.lower()


def test_employment_status_update(client, candidate_id):
    company = unique_value("StatusCompany")

    client.post(
        "/employment-verification",
        data={
            "candidate_id": str(candidate_id),
            "company_name": company,
            "job_title": "Developer",
            "employment_start_date": "2020-01-01",
            "employment_end_date": "2022-01-01"
        }
    )

    records = database.get_all_employment_verifications()

    record = next(
        item for item in records
        if item["company_name"] == company
    )

    response = client.post(
        f"/update-employment-status/{record['id']}",
        data={
            "verification_status": "Requires Review",
            "reviewer_comments": "Test status update"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    updated_records = database.get_all_employment_verifications()

    updated_record = next(
        item for item in updated_records
        if item["id"] == record["id"]
    )

    assert updated_record["verification_status"] == "Requires Review"


# ============================================================
# EDUCATION VERIFICATION
# ============================================================

def test_education_record_saved(client, candidate_id):
    institution = unique_value("TestUniversity")

    response = client.post(
        "/education-verification",
        data={
            "candidate_id": str(candidate_id),
            "institution_name": institution,
            "qualification": "Bachelor Degree",
            "field_of_study": "Computer Science",
            "education_start_date": "2018-01-01",
            "education_end_date": "2021-01-01"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Education details saved successfully!" in response.data

    records = database.get_all_education_verifications()

    assert any(
        item["institution_name"] == institution
        for item in records
    )


def test_education_history_loads(client):
    response = client.get("/education-history")

    assert response.status_code == 200


def test_education_invalid_candidate_rejected(client):
    response = client.post(
        "/education-verification",
        data={
            "candidate_id": "999999",
            "institution_name": unique_value("TestUniversity"),
            "qualification": "Bachelor Degree",
            "field_of_study": "Computer Science",
            "education_start_date": "2018-01-01",
            "education_end_date": "2021-01-01"
        }
    )

    assert response.status_code == 200
    assert b"candidate does not exist" in response.data.lower()


def test_education_invalid_date_order_rejected(client, candidate_id):
    response = client.post(
        "/education-verification",
        data={
            "candidate_id": str(candidate_id),
            "institution_name": unique_value("TestUniversity"),
            "qualification": "Bachelor Degree",
            "field_of_study": "Computer Science",
            "education_start_date": "2022-01-01",
            "education_end_date": "2020-01-01"
        }
    )

    assert response.status_code == 200
    assert b"date" in response.data.lower()


def test_education_status_update(client, candidate_id):
    institution = unique_value("StatusUniversity")

    client.post(
        "/education-verification",
        data={
            "candidate_id": str(candidate_id),
            "institution_name": institution,
            "qualification": "Bachelor Degree",
            "field_of_study": "Computer Science",
            "education_start_date": "2018-01-01",
            "education_end_date": "2021-01-01"
        }
    )

    records = database.get_all_education_verifications()

    record = next(
        item for item in records
        if item["institution_name"] == institution
    )

    response = client.post(
        f"/update-education-status/{record['id']}",
        data={
            "verification_status": "Verified",
            "reviewer_comments": "Test education status update"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    updated_records = database.get_all_education_verifications()

    updated_record = next(
        item for item in updated_records
        if item["id"] == record["id"]
    )

    assert updated_record["verification_status"] == "Verified"


# ============================================================
# IDENTITY VERIFICATION
# ============================================================

def test_identity_record_saved(client, candidate_id):
    document_number = uuid.uuid4().hex[:4].upper()

    response = client.post(
        "/identity-verification",
        data={
            "candidate_id": str(candidate_id),
            "document_type": "PAN Card",
            "document_last_four": document_number,
            "name_on_document": "Automation Candidate"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Identity details saved successfully!" in response.data

    records = database.get_all_identity_verifications()

    assert any(
        item["document_last_four"] == document_number
        for item in records
    )


def test_identity_history_loads(client):
    response = client.get("/identity-history")

    assert response.status_code == 200


def test_identity_invalid_document_number_rejected(client, candidate_id):
    response = client.post(
        "/identity-verification",
        data={
            "candidate_id": str(candidate_id),
            "document_type": "PAN Card",
            "document_last_four": "12",
            "name_on_document": "Automation Candidate"
        }
    )

    assert response.status_code == 200
    assert b"four" in response.data.lower()


def test_identity_invalid_document_type_rejected(client, candidate_id):
    response = client.post(
        "/identity-verification",
        data={
            "candidate_id": str(candidate_id),
            "document_type": "Invalid Document",
            "document_last_four": "AB12",
            "name_on_document": "Automation Candidate"
        }
    )

    assert response.status_code == 200
    assert b"document" in response.data.lower()


def test_identity_status_update(client, candidate_id):
    document_number = uuid.uuid4().hex[:4].upper()

    client.post(
        "/identity-verification",
        data={
            "candidate_id": str(candidate_id),
            "document_type": "PAN Card",
            "document_last_four": document_number,
            "name_on_document": "Automation Candidate"
        }
    )

    records = database.get_all_identity_verifications()

    record = next(
        item for item in records
        if item["document_last_four"] == document_number
    )

    response = client.post(
        f"/update-identity-status/{record['id']}",
        data={
            "verification_status": "Requires Review",
            "reviewer_comments": "Test identity status update"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    updated_records = database.get_all_identity_verifications()

    updated_record = next(
        item for item in updated_records
        if item["id"] == record["id"]
    )

    assert updated_record["verification_status"] == "Requires Review"


# ============================================================
# ADDRESS VERIFICATION
# ============================================================

def test_address_record_saved(client, candidate_id):
    address_line = unique_value("TestStreet")

    response = client.post(
        "/address-verification",
        data={
            "candidate_id": str(candidate_id),
            "address_type": "Current",
            "address_line1": address_line,
            "address_line2": "Test Area",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500001",
            "country": "India"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Address details saved successfully!" in response.data

    records = database.get_all_address_verifications()

    assert any(
        item["address_line1"] == address_line
        for item in records
    )


def test_address_history_loads(client):
    response = client.get("/address-history")

    assert response.status_code == 200


def test_address_invalid_candidate_rejected(client):
    response = client.post(
        "/address-verification",
        data={
            "candidate_id": "999999",
            "address_type": "Current",
            "address_line1": "Test Street",
            "address_line2": "Test Area",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500001",
            "country": "India"
        }
    )

    assert response.status_code == 200
    assert b"candidate does not exist" in response.data.lower()


def test_address_invalid_type_rejected(client, candidate_id):
    response = client.post(
        "/address-verification",
        data={
            "candidate_id": str(candidate_id),
            "address_type": "Invalid Type",
            "address_line1": "Test Street",
            "address_line2": "Test Area",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500001",
            "country": "India"
        }
    )

    assert response.status_code == 200
    assert b"address" in response.data.lower()


def test_address_status_update(client, candidate_id):
    address_line = unique_value("StatusStreet")

    client.post(
        "/address-verification",
        data={
            "candidate_id": str(candidate_id),
            "address_type": "Current",
            "address_line1": address_line,
            "address_line2": "Test Area",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500001",
            "country": "India"
        }
    )

    records = database.get_all_address_verifications()

    record = next(
        item for item in records
        if item["address_line1"] == address_line
    )

    response = client.post(
        f"/update-address-status/{record['id']}",
        data={
            "verification_status": "Requires Review",
            "reviewer_comments": "Test address status update"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    updated_records = database.get_all_address_verifications()

    updated_record = next(
        item for item in updated_records
        if item["id"] == record["id"]
    )

    assert updated_record["verification_status"] == "Requires Review"


# ============================================================
# INVALID VERIFICATION STATUS
# ============================================================

@pytest.mark.parametrize(
    "url",
    [
        "/update-employment-status/1",
        "/update-education-status/1",
        "/update-identity-status/1",
        "/update-address-status/1"
    ]
)
def test_invalid_verification_status_rejected(client, url):
    response = client.post(
        url,
        data={
            "verification_status": "Invalid Status",
            "reviewer_comments": "Testing invalid status"
        }
    )

    assert response.status_code == 400