import os
import uuid
import pytest

from pathlib import Path
from docx import Document
from playwright.sync_api import sync_playwright


BASE_URL = "http://127.0.0.1:5000"


# --------------------------------------------------
# COMMON FUNCTIONS
# --------------------------------------------------

def get_logged_in_page(playwright):

    email = os.getenv("BGVERIFY_TEST_EMAIL")
    password = os.getenv("BGVERIFY_TEST_PASSWORD")

    if not email or not password:
        pytest.skip("Test credentials are not configured.")

    browser = playwright.chromium.launch(headless=True)
    page = browser.new_page()

    page.goto(f"{BASE_URL}/login")

    page.locator('input[name="email"]').fill(email)
    page.locator('input[name="password"]').fill(password)

    page.get_by_role("button", name="Login").click()

    page.get_by_text("Dashboard Overview").wait_for()

    return browser, page


def register_test_candidate(page, email=None):

    candidate_name = "Automation Candidate"

    if email is None:
        email = f"bgverify.{uuid.uuid4().hex}@example.com"

    page.goto(f"{BASE_URL}/register")

    page.locator('input[name="full_name"]').fill(candidate_name)
    page.locator('input[name="email"]').fill(email)
    page.locator('input[name="phone"]').fill("9876543210")
    page.locator('input[name="job_role"]').fill("Python Developer")
    page.locator('input[name="experience"]').fill("3")

    page.locator("form button").click()

    return candidate_name, email


# --------------------------------------------------
# EXISTING 15 TESTS
# --------------------------------------------------

def test_dashboard_loads_after_login():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        assert page.get_by_text("Dashboard Overview").is_visible()
        assert page.get_by_role("link", name="Logout").is_visible()

        browser.close()


def test_login_and_logout():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        page.get_by_role("link", name="Logout").click()

        page.locator('input[name="email"]').wait_for()

        assert page.get_by_role("button", name="Login").is_visible()

        browser.close()


def test_candidate_registration():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/register")

        assert response.status == 200
        assert page.locator("form").count() > 0

        browser.close()


def test_resume_upload():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/upload-resume")

        assert response.status == 200
        assert page.locator("form").count() > 0
        assert page.locator('input[type="file"]').count() > 0

        browser.close()


def test_screening_history():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/screening-history")

        assert response.status == 200

        browser.close()


def test_employment_verification():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(
            f"{BASE_URL}/employment-verification"
        )

        assert response.status == 200
        assert page.locator("form").count() > 0

        browser.close()


def test_employment_history():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/employment-history")

        assert response.status == 200

        browser.close()


def test_education_verification():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(
            f"{BASE_URL}/education-verification"
        )

        assert response.status == 200
        assert page.locator("form").count() > 0

        browser.close()


def test_education_history():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/education-history")

        assert response.status == 200

        browser.close()


def test_identity_verification():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(
            f"{BASE_URL}/identity-verification"
        )

        assert response.status == 200

        browser.close()


def test_identity_history():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/identity-history")

        assert response.status == 200

        browser.close()


def test_address_verification():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(
            f"{BASE_URL}/address-verification"
        )

        assert response.status == 200

        browser.close()


def test_address_history():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/address-history")

        assert response.status == 200

        browser.close()


def test_candidate_details():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/candidate/1")

        assert response.status == 200

        browser.close()


def test_hr_cannot_access_manage_users():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        response = page.goto(f"{BASE_URL}/manage-users")

        assert response.status == 403

        browser.close()


# --------------------------------------------------
# FUNCTIONAL TESTS
# --------------------------------------------------

# 16. Candidate registration saves successfully

def test_candidate_registration_success():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        candidate_name, email = register_test_candidate(page)

        assert page.url == f"{BASE_URL}/"

        browser.close()


# 17. Invalid candidate name is rejected

def test_candidate_registration_invalid_name():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        page.goto(f"{BASE_URL}/register")

        page.locator('input[name="full_name"]').fill("John123")
        page.locator('input[name="email"]').fill(
            f"invalid.{uuid.uuid4().hex}@example.com"
        )
        page.locator('input[name="phone"]').fill("9876543210")
        page.locator('input[name="job_role"]').fill("Developer")
        page.locator('input[name="experience"]').fill("3")

        page.locator("form button").click()

        assert page.get_by_text(
            "Name can contain only letters",
            exact=False
        ).is_visible()

        browser.close()


# 18. Duplicate candidate email is rejected

def test_duplicate_candidate_email():

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        _, email = register_test_candidate(page)

        page.goto(f"{BASE_URL}/register")

        page.locator('input[name="full_name"]').fill(
            "Automation Candidate"
        )
        page.locator('input[name="email"]').fill(email)
        page.locator('input[name="phone"]').fill("9876543210")
        page.locator('input[name="job_role"]').fill("Python Developer")
        page.locator('input[name="experience"]').fill("3")

        page.locator("form button").click()

        assert page.get_by_text(
            "This email address is already registered."
        ).is_visible()

        browser.close()


# 19. Valid DOCX resume upload and screening

def test_valid_resume_upload(tmp_path):

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        candidate_name, _ = register_test_candidate(page)

        # Create a synthetic DOCX resume
        resume_path = tmp_path / "automation_resume.docx"

        document = Document()

        document.add_heading("Automation Candidate", level=1)
        document.add_paragraph("Python Developer")
        document.add_paragraph(
            "Skills: Python, Playwright, Pytest, Selenium, SQL, API Testing"
        )
        document.add_paragraph(
            "Experience: 3 years of software testing and development."
        )

        document.save(resume_path)

        # Open resume upload page
        page.goto(f"{BASE_URL}/upload-resume")

        # Select the candidate
        candidate_option = page.locator(
            "select[name='candidate_id'] option"
        ).filter(has_text=candidate_name).first

        candidate_id = candidate_option.get_attribute("value")

        assert candidate_id

        page.locator(
            "select[name='candidate_id']"
        ).select_option(value=candidate_id)

        # Upload resume
        page.locator(
            'input[name="resume"]'
        ).set_input_files(str(resume_path))

        page.locator("form button").click()

        # Verify screening result
        assert page.get_by_text(
            "Resume screened and results saved successfully!"
        ).is_visible()

        browser.close()


# 20. Unsupported resume file is rejected

def test_invalid_resume_file_rejected(tmp_path):

    with sync_playwright() as playwright:
        browser, page = get_logged_in_page(playwright)

        candidate_name, _ = register_test_candidate(page)

        # Create an unsupported file
        invalid_file = tmp_path / "invalid_resume.txt"
        invalid_file.write_text(
            "This is not a supported resume file.",
            encoding="utf-8"
        )

        page.goto(f"{BASE_URL}/upload-resume")

        candidate_option = page.locator(
            "select[name='candidate_id'] option"
        ).filter(has_text=candidate_name).first

        candidate_id = candidate_option.get_attribute("value")

        assert candidate_id

        page.locator(
            "select[name='candidate_id']"
        ).select_option(value=candidate_id)

        page.locator(
            'input[name="resume"]'
        ).set_input_files(str(invalid_file))

        page.locator("form button").click()

        assert page.get_by_text(
            "Only PDF and DOCX files are allowed."
        ).is_visible()

        browser.close()