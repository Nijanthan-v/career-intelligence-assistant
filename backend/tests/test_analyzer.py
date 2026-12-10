"""Unit tests for deterministic skill normalization and gap breakdown."""

from app.schemas import JobRequirements, ResumeProfile
from app.services.analyzer import compute_skill_gaps, normalize_skill


def test_skill_normalization_aliases() -> None:
    assert normalize_skill("  JS ") == "javascript"
    assert normalize_skill("TS") == "typescript"
    assert normalize_skill("k8s") == "kubernetes"
    assert normalize_skill("Postgres") == "postgresql"
    assert normalize_skill("React.js") == "react"
    assert normalize_skill("Node.js") == "node"
    assert normalize_skill("py") == "python"


def test_deterministic_skill_and_experience_gaps() -> None:
    profile = ResumeProfile(
        candidate_name="Maya Lin",
        headline="Backend Engineer",
        summary="Experienced Python and TypeScript developer.",
        years_of_experience=4.5,
        skills=["py", "FastAPI", "postgres", "React.js", "AWS (ECS, S3)"],
    )
    reqs = JobRequirements(
        title="Platform Engineer",
        company="ExampleCorp",
        summary="Build APIs and cloud infrastructure.",
        min_years_experience=6.0,
        required_skills=["Python", "PostgreSQL", "Kubernetes", "Terraform"],
        preferred_skills=["React", "pgvector or AWS", "Go"],
        responsibilities=["Operate cloud infrastructure"],
    )

    gaps = compute_skill_gaps(profile, reqs)

    assert gaps.matched_required == ["Python", "PostgreSQL"]
    assert gaps.missing_required == ["Kubernetes", "Terraform"]
    assert gaps.matched_preferred == ["React", "pgvector or AWS"]
    assert gaps.missing_preferred == ["Go"]
    assert gaps.experience_gap_years == 1.5

