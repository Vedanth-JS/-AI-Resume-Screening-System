"""
Fast CI Unit Tests (2 unit tests) for Jenkins Pipeline Stage Verification.
"""
from app.core.ats_scoring_engine import ATSScoringEngine
from app.core.role_inferrer import PREDEFINED_ROLES


def test_ci_unit_ats_scoring_strong_candidate():
    """Unit Test 1: Verify deterministic 8-criteria ATS scoring for a qualified resume."""
    resume_text = """
    Priya Nair
    priya.nair@example.com | +1-555-0199 | linkedin.com/in/priyanair
    SUMMARY
    Python Backend Engineer with 5 years of experience in FastAPI, PostgreSQL, Docker, and AWS.
    EXPERIENCE
    Backend Engineer | CloudTech (2021 - Present)
    - Built FastAPI microservices handling 10,000 req/s with 99.9% uptime.
    - Optimized PostgreSQL queries reducing p99 latency by 40%.
    SKILLS
    Python, FastAPI, Django, PostgreSQL, SQL, Docker, Git, AWS, REST
    PROJECTS
    - Distributed Task Queue: Designed async Python worker service with Redis and PostgreSQL.
    EDUCATION
    Bachelor of Science in Computer Science (2016 - 2020)
    """
    result = ATSScoringEngine.score(resume_text=resume_text, job_role="Python Developer")
    assert 60 <= result.overall_ats_score <= 100
    assert result.breakdown.technical_skills_score > 0
    assert result.recommendation is not None


def test_ci_unit_predefined_roles_and_empty_guardrail():
    """Unit Test 2: Verify 16 predefined roles exist and empty resumes score 0."""
    assert len(PREDEFINED_ROLES) == 16
    assert "Software Engineer" in PREDEFINED_ROLES
    empty_res = ATSScoringEngine.score(resume_text="", job_role="Software Engineer")
    assert empty_res.overall_ats_score == 0
    assert empty_res.recommendation.verdict == "Not Recommended"
