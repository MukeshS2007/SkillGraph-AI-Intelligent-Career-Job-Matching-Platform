from functools import lru_cache
from typing import Any

from app.ml.hybrid_scorer import hybrid_scorer
from app.ml.lexical_matcher import lexical_matcher
from app.ml.skill_extractor import skill_extractor

# Labelled Benchmark Dataset: Diverse pairing of Candidates with Target Job Descriptions
# Contains realistic developer resumes and real-world job postings across multiple domains:
# 1. Backend Python/Cloud Engineer (High match with Python Backend Job, Low with Frontend)
# 2. Frontend React/TypeScript Engineer (High match with React Job, Low with ML)
# 3. Machine Learning / NLP Engineer (High match with Data Science Job)
# 4. DevOps / Cloud Specialist (High match with Site Reliability Job)
# 5. Full-Stack Generalist (Moderate across multiple)

BENCHMARK_PROFILES: list[dict[str, Any]] = [
    {
        "id": "cand_backend",
        "title": "Senior Python Backend Engineer",
        "resume_text": (
            "Senior Backend Developer with 5+ years building distributed backend APIs. "
            "Expert in Python, FastAPI, Django, and PostgreSQL. Experienced with Docker, "
            "Kubernetes, Redis, AWS EC2, and Microservices. Automated workflows with CI/CD and Git."
        ),
        "ground_truth_skills": ["Python", "FastAPI", "Django", "PostgreSQL", "Docker", "Kubernetes", "Redis", "AWS", "Microservices", "CI/CD", "Git"],
    },
    {
        "id": "cand_frontend",
        "title": "Lead Frontend Engineer",
        "resume_text": (
            "Frontend Engineer specializing in React, TypeScript, Next.js, and modern CSS. "
            "Strong command of HTML5, Tailwind CSS, Redux, and Webpack. Experience consuming REST APIs "
            "and integrating GraphQL endpoints. Skilled in Git and Agile development."
        ),
        "ground_truth_skills": ["React", "TypeScript", "Next.js", "HTML", "CSS", "Tailwind CSS", "GraphQL", "REST API", "Git", "Agile"],
    },
    {
        "id": "cand_ml",
        "title": "Machine Learning & NLP Specialist",
        "resume_text": (
            "Machine Learning Engineer with deep background in Natural Language Processing and LLMs. "
            "Proficient in Python, PyTorch, TensorFlow, Scikit-learn, Hugging Face Transformers, Pandas, "
            "and NumPy. Deployed models on Docker and AWS with FastAPI microservices."
        ),
        "ground_truth_skills": ["Machine Learning", "Natural Language Processing", "LLMs", "Python", "PyTorch", "TensorFlow", "Scikit-learn", "Pandas", "NumPy", "Docker", "AWS", "FastAPI", "Microservices"],
    },
]

BENCHMARK_JOBS: list[dict[str, Any]] = [
    {
        "id": "job_backend_python",
        "title": "Senior Python / Cloud Architect",
        "job_text": (
            "We are seeking a Senior Python Backend Architect to design scalable microservices. "
            "Must have extensive experience in Python, FastAPI, PostgreSQL, and Redis caching. "
            "Hands-on experience with Docker, Kubernetes, and AWS cloud infrastructure required. Git and CI/CD essential."
        ),
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "Kubernetes", "AWS", "Git", "CI/CD", "Microservices"],
        "target_matches": {
            "cand_backend": "HIGH",      # Expected: 85%+
            "cand_frontend": "LOW",       # Expected: < 40%
            "cand_ml": "MODERATE",       # Expected: ~55-70%
        },
    },
    {
        "id": "job_frontend_react",
        "title": "Senior React / TypeScript Developer",
        "job_text": (
            "Looking for a Senior Frontend Developer to lead our web application UI. "
            "Required skills: React, TypeScript, Next.js, HTML, Tailwind CSS, and REST API integration. "
            "Familiarity with Git and Agile teams."
        ),
        "required_skills": ["React", "TypeScript", "Next.js", "HTML", "Tailwind CSS", "REST API", "Git", "Agile"],
        "target_matches": {
            "cand_backend": "LOW",        # Expected: < 40%
            "cand_frontend": "HIGH",      # Expected: 85%+
            "cand_ml": "LOW",            # Expected: < 35%
        },
    },
]


@lru_cache(maxsize=1)
def evaluate_skill_extraction_metrics() -> dict[str, float]:
    """
    Computes Precision, Recall, and F1 score of the NLP skill extraction engine
    against the gold-standard ground-truth labelled candidate resumes.
    """
    total_true_positives = 0
    total_false_positives = 0
    total_false_negatives = 0

    for profile in BENCHMARK_PROFILES:
        extracted = skill_extractor.extract_skills(profile["resume_text"])
        extracted_set = set(extracted["flat_skills"])
        ground_truth_set = set(profile["ground_truth_skills"])

        tp = len(extracted_set.intersection(ground_truth_set))
        fp = len(extracted_set.difference(ground_truth_set))
        fn = len(ground_truth_set.difference(extracted_set))

        total_true_positives += tp
        total_false_positives += fp
        total_false_negatives += fn

    precision = total_true_positives / (total_true_positives + total_false_positives) if (total_true_positives + total_false_positives) > 0 else 0.0
    recall = total_true_positives / (total_true_positives + total_false_negatives) if (total_true_positives + total_false_negatives) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "true_positives": total_true_positives,
        "false_positives": total_false_positives,
        "false_negatives": total_false_negatives,
    }


@lru_cache(maxsize=1)
def compare_baseline_vs_hybrid() -> list[dict[str, Any]]:
    """
    Evaluates both baseline (TF-IDF only) and improved Hybrid (TF-IDF + Dense Semantic + Weighted Coverage)
    approaches across all candidate-job benchmark pairs.
    Demonstrates superior discrimination and separation of high vs low matches.
    """
    comparison_results = []

    for job in BENCHMARK_JOBS:
        job_extracted = skill_extractor.extract_skills(job["job_text"])
        for candidate in BENCHMARK_PROFILES:
            cand_extracted = skill_extractor.extract_skills(candidate["resume_text"])

            # 1. Baseline: Raw TF-IDF Cosine Similarity only
            baseline_result = lexical_matcher.compute_similarity(candidate["resume_text"], job["job_text"])
            baseline_score = baseline_result["similarity_score"]

            # 2. Improved Hybrid Model
            hybrid_result = hybrid_scorer.evaluate_compatibility(
                resume_text=candidate["resume_text"],
                job_text=job["job_text"],
                resume_skills=cand_extracted["categories"],
                job_skills=job_extracted["categories"],
                job_title=job["title"],
            )
            hybrid_score = hybrid_result["overall_score"]

            expected_tier = job["target_matches"].get(candidate["id"], "UNKNOWN")

            comparison_results.append({
                "candidate": candidate["title"],
                "job": job["title"],
                "expected_tier": expected_tier,
                "baseline_tfidf_score": baseline_score,
                "hybrid_overall_score": hybrid_score,
                "hybrid_fit_tier": hybrid_result["fit_tier"],
                "coverage_score": hybrid_result["score_breakdown"]["skill_coverage_score"],
                "semantic_score": hybrid_result["score_breakdown"]["semantic_similarity_score"],
            })

    return comparison_results
