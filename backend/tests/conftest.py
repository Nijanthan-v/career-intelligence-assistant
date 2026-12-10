"""Shared offline test doubles for LLM and embedding calls."""

import math
import re
from typing import TypeVar

from pydantic import BaseModel

from app.schemas import (
    ChatLLMOutput,
    ExperienceEntry,
    JobAnalysisLLMOutput,
    JobRequirements,
    ResumeProfile,
)
from app.services.llm_client import EmbeddingBatchResult, StructuredLLMResult

T = TypeVar("T", bound=BaseModel)

_VOCAB = [
    "python",
    "fastapi",
    "pydantic",
    "rag",
    "openai",
    "chromadb",
    "pgvector",
    "postgresql",
    "redis",
    "docker",
    "pytest",
    "typescript",
    "react",
    "aws",
    "kubernetes",
    "terraform",
    "go",
    "kafka",
    "spark",
    "prometheus",
    "grafana",
    "triton",
    "vllm",
    "experience",
    "skills",
    "requirements",
    "preferred",
    "responsibilities",
    "projects",
    "education",
    "summary",
    "missing",
]


def deterministic_embedding(text: str) -> list[float]:
    """Generate a deterministic unit-norm keyword vector for offline tests."""
    lowered = text.lower()
    vec = [0.05] * len(_VOCAB)
    for idx, token in enumerate(_VOCAB):
        if re.search(rf"\b{re.escape(token)}\b", lowered):
            vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


class FakeLLMClient:
    """Offline deterministic LLMClient double recording prompts for assertion."""

    def __init__(self) -> None:
        self.recorded_prompts: list[tuple[str, str, str]] = []
        self.next_chat_output: ChatLLMOutput | None = None

    def embed_texts(self, texts: list[str]) -> EmbeddingBatchResult:
        embeddings = [deterministic_embedding(text) for text in texts]
        tokens = sum(max(1, len(t.split())) for t in texts)
        return EmbeddingBatchResult(
            embeddings=embeddings,
            total_tokens=tokens,
            estimated_cost_usd=round((tokens / 1_000_000) * 0.02, 6),
        )

    def parse_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
    ) -> StructuredLLMResult:
        self.recorded_prompts.append((response_model.__name__, system_prompt, user_prompt))

        if response_model is ResumeProfile:
            parsed: BaseModel = self._build_resume_profile(user_prompt)
        elif response_model is JobRequirements:
            parsed = self._build_job_requirements(user_prompt)
        elif response_model is JobAnalysisLLMOutput:
            parsed = self._build_job_analysis(user_prompt)
        elif response_model is ChatLLMOutput:
            parsed = self.next_chat_output or self._build_chat_output(user_prompt)
        else:
            raise ValueError(f"Unsupported response_model in FakeLLMClient: {response_model}")

        return StructuredLLMResult(
            parsed=parsed,
            prompt_tokens=180,
            completion_tokens=95,
            estimated_cost_usd=0.000084,
        )

    def _build_resume_profile(self, prompt: str) -> ResumeProfile:
        lowered = prompt.lower()
        skills = [
            name
            for name in (
                "Python",
                "TypeScript",
                "SQL",
                "FastAPI",
                "Pydantic",
                "React",
                "Node.js",
                "OpenAI API",
                "RAG",
                "ChromaDB",
                "pgvector",
                "PostgreSQL",
                "SQLite",
                "Redis",
                "Docker",
                "AWS",
                "Pytest",
                "GitHub Actions",
            )
            if name.lower() in lowered
        ]
        if not skills:
            skills = ["Python", "FastAPI", "SQL"]
        return ResumeProfile(
            candidate_name="Maya Lin" if "maya" in lowered else "Alex Candidate",
            headline="Senior Backend & AI Engineer",
            summary="Backend and AI engineer building RAG pipelines and FastAPI services.",
            years_of_experience=5.0,
            skills=skills,
            experience=[
                ExperienceEntry(
                    role="Senior Software Engineer",
                    company="PulseAI Labs",
                    duration="2023 - Present",
                    highlights=["Built RAG document intelligence platform in Python and FastAPI."],
                )
            ],
            education=["B.S. Computer Science"],
            projects=["DocTrace — RAG Evaluation Toolkit"],
        )

    def _build_job_requirements(self, prompt: str) -> JobRequirements:
        lowered = prompt.lower()
        if "kubernetes" in lowered or "hypergrid" in lowered or "terraform" in lowered:
            return JobRequirements(
                title="Staff ML Platform & Infrastructure Engineer",
                company="HyperGrid Compute",
                summary="Operate multi-cluster GPU inference and streaming telemetry.",
                min_years_experience=6.0,
                required_skills=[
                    "Kubernetes",
                    "Go",
                    "Python",
                    "Terraform",
                    "Apache Kafka",
                    "Prometheus",
                    "Grafana",
                ],
                preferred_skills=["vLLM", "Triton Inference Server", "Apache Spark", "Docker", "AWS"],
                responsibilities=[
                    "Architect multi-region Kubernetes clusters for GPU serving",
                    "Build control-plane services in Go and Terraform",
                ],
            )
        return JobRequirements(
            title="Senior GenAI Backend Engineer",
            company="NovaScale AI",
            summary="Build reliable LLM workflows, RAG systems, and FastAPI services.",
            min_years_experience=4.0,
            required_skills=["Python", "FastAPI", "Pydantic", "RAG", "PostgreSQL", "Redis", "Docker", "Pytest"],
            preferred_skills=["pgvector or ChromaDB", "TypeScript", "React", "AWS", "GitHub Actions"],
            responsibilities=[
                "Design and scale FastAPI microservices and LLM orchestration pipelines",
                "Implement hybrid retrieval combining SQL filtering and vector search",
            ],
        )

    def _build_job_analysis(self, prompt: str) -> JobAnalysisLLMOutput:
        is_ml_platform = "kubernetes" in prompt.lower() or "hypergrid" in prompt.lower()
        if is_ml_platform:
            return JobAnalysisLLMOutput(
                fit_score=44,
                score_rationale="Strong Python and Docker foundation, but missing core infrastructure requirements like Kubernetes, Go, Terraform, and Kafka.",
                experience_alignment="Candidate has 5.0 years vs. 6.0 years requested, with application-layer AI experience rather than GPU cluster operations.",
                strengths=[
                    "Production Python and containerized service experience",
                    "Hands-on AWS and LLM serving familiarity",
                ],
                gaps=[
                    "Missing Kubernetes, Helm, and Terraform IaC experience",
                    "No listed production Go, Apache Kafka, Prometheus, or Grafana experience",
                ],
                interview_prep_questions=[
                    "How would you design multi-tenant GPU autoscaling on Kubernetes?",
                    "Compare Go and Python for low-latency control-plane services.",
                    "How do you handle backpressure and partitioning in Apache Kafka?",
                    "How would you instrument vLLM throughput metrics in Prometheus and Grafana?",
                    "Describe your Terraform state isolation strategy across environments.",
                ],
            )
        return JobAnalysisLLMOutput(
            fit_score=92,
            score_rationale="Direct alignment across required Python, FastAPI, Pydantic, RAG, PostgreSQL, Redis, Docker, and Pytest skills.",
            experience_alignment="Candidate meets and exceeds the 4-year minimum with 5 years of production GenAI backend work.",
            strengths=[
                "Production FastAPI + Pydantic v2 structured extraction experience",
                "Proven hybrid RAG retrieval with pgvector and ChromaDB",
                "Strong Redis caching and Pytest CI/CD background",
            ],
            gaps=["Opportunity to highlight deeper multi-region AWS ECS scaling metrics."],
            interview_prep_questions=[
                "How did you evaluate top-5 recall improvements in your hybrid RAG pipeline?",
                "How do you enforce strict Pydantic v2 validation on untrusted LLM outputs?",
                "Walk through your Redis semantic caching invalidation strategy.",
                "How do you defend RAG prompts against indirect prompt injection?",
                "How would you test retrieval regressions in Pytest CI?",
            ],
        )

    def _build_chat_output(self, prompt: str) -> ChatLLMOutput:
        user_q = prompt.split("USER QUESTION:")[-1].strip().lower()
        if any(term in user_q for term in ("salary", "relocation", "visa", "notice period")):
            return ChatLLMOutput(
                answer=(
                    "The uploaded resume and job descriptions do not contain information about "
                    "salary expectations, relocation reimbursement, visa sponsorship, or notice period."
                ),
                insufficient_context=True,
                missing_information="Compensation, relocation, visa, and notice period details are absent.",
            )
        if "job #2" in user_q or "missing" in user_q:
            return ChatLLMOutput(
                answer=(
                    "For **Job #2**, the candidate is missing required skills including Kubernetes, Go, "
                    "Terraform, Apache Kafka, Prometheus, and Grafana [Job #2: Requirements]. "
                    "The candidate matches Python and Docker/AWS experience [Resume: Skills]."
                ),
                insufficient_context=False,
            )
        return ChatLLMOutput(
            answer=(
                "The candidate is a strong match for **Job #1** due to production experience with "
                "Python, FastAPI, Pydantic, and hybrid RAG pipelines [Resume: Experience] "
                "[Job #1: Requirements]."
            ),
            insufficient_context=False,
        )

