import re


# Technical skills database
SKILLS_DATABASE = [
    "Python",
    "Java",
    "JavaScript",
    "C",
    "C++",
    "C#",
    "SQL",
    "HTML",
    "CSS",
    "Flask",
    "Django",
    "React",
    "Angular",
    "Node.js",
    "Selenium",
    "Playwright",
    "Pytest",
    "Postman",
    "API Testing",
    "Manual Testing",
    "Automation Testing",
    "Git",
    "GitHub",
    "Jenkins",
    "Docker",
    "AWS",
    "Azure",
    "Linux",
    "Machine Learning",
    "Data Analysis"
]


def extract_skills(resume_text):

    found_skills = []

    resume_text = resume_text.lower()

    for skill in SKILLS_DATABASE:

        pattern = r"(?<!\w)" + re.escape(skill.lower()) + r"(?!\w)"

        if re.search(pattern, resume_text):

            found_skills.append(skill)

    return found_skills