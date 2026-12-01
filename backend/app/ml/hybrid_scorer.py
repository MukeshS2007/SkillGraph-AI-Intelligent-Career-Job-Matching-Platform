from dataclasses import dataclass
from typing import Any

from app.ml.lexical_matcher import lexical_matcher
from app.ml.semantic_matcher import semantic_matcher
from app.ml.skill_matcher import skill_matcher

DISCLAIMER_TEXT = (
    "Disclaimer: The SkillGraph compatibility score measures technical qualification overlap, "
    "domain alignment, and skill coverage between the candidate profile and job requirements. "
    "It is an objective competency assessment and is not a prediction of hiring decisions, "
    "interview performance, or job offer probability."
)


@dataclass
class MatchingConfig:
    """
    Configurable weights for the multi-tier hybrid scoring algorithm.
    Weights are automatically normalized to sum to 1.0.
    """
    weight_skill_coverage: float = 0.50
    weight_semantic: float = 0.35
    weight_tfidf: float = 0.15

    def __post_init__(self):
        if self.weight_skill_coverage < 0 or self.weight_semantic < 0 or self.weight_tfidf < 0:
            raise ValueError("Matching weights cannot be negative.")
        total = self.weight_skill_coverage + self.weight_semantic + self.weight_tfidf
        if total <= 0:
            raise ValueError("Matching weights sum must be strictly positive.")
        if abs(total - 1.0) > 1e-4:
            self.weight_skill_coverage = self.weight_skill_coverage / total
            self.weight_semantic = self.weight_semantic / total
            self.weight_tfidf = self.weight_tfidf / total


class HybridScorer:
    def __init__(self, config: MatchingConfig | None = None):
        self.config = config or MatchingConfig()

    def evaluate_compatibility(
        self,
        resume_text: str,
        job_text: str,
        resume_skills: dict[str, list[str]],
        job_skills: dict[str, list[str]],
        job_title: str = "Target Position",
        company_name: str = "",
        config_override: MatchingConfig | None = None,
        job_embedding: list[float] | None = None,
    ) -> dict[str, Any]:
        """
        Executes the full hybrid matching pipeline:
        1. Compares skills & identifies gaps with category weighting
        2. Computes TF-IDF lexical cosine similarity
        3. Computes dense semantic embedding similarity (reusing stored job_embedding when supplied)
        4. Calculates weighted composite score
        5. Generates explainable compatibility report with non-hiring disclaimer
        """
        cfg = config_override or self.config

        # 1. Skill Gap & Weighted Coverage
        skill_analysis = skill_matcher.compare_skills(
            candidate_skills=resume_skills,
            job_skills=job_skills,
        )
        score_coverage = skill_analysis["weighted_coverage_score"]

        # 2. Lexical TF-IDF Cosine Similarity
        lexical_analysis = lexical_matcher.compute_similarity(resume_text, job_text)
        score_tfidf = lexical_analysis["similarity_score"]

        # 3. Dense Semantic Similarity
        semantic_analysis = semantic_matcher.compute_similarity(
            resume_text,
            job_text,
            embedding_b=job_embedding,
        )
        score_semantic = semantic_analysis["semantic_similarity"]

        # 4. Composite Formula
        overall_score = (
            (cfg.weight_skill_coverage * score_coverage)
            + (cfg.weight_semantic * score_semantic)
            + (cfg.weight_tfidf * score_tfidf)
        )
        overall_score = round(max(0.0, min(100.0, overall_score)), 2)

        # 5. Fit Tier & Executive Summary
        if overall_score >= 80.0:
            fit_tier = "Strong Alignment"
            summary_statement = (
                f"Candidate exhibits strong technical competency for {job_title}, "
                f"covering {skill_analysis['matched_count']} out of {skill_analysis['total_required_count']} required skills "
                f"with high semantic and lexical alignment."
            )
        elif overall_score >= 60.0:
            fit_tier = "Moderate Alignment"
            summary_statement = (
                f"Candidate possesses foundational skills for {job_title} with solid conceptual overlap, "
                f"but has {skill_analysis['missing_count']} identifiable skill gap(s) to address."
            )
        elif overall_score >= 40.0:
            fit_tier = "Developing Alignment"
            summary_statement = (
                f"Partial alignment detected. Candidate has transferrable skills but is missing several "
                f"core technical requirements specified by {company_name or 'the employer'}."
            )
        else:
            fit_tier = "Low Alignment"
            summary_statement = (
                f"Limited direct overlap with {job_title}. Significant skill bridging required across "
                f"primary languages, frameworks, or domain tools."
            )

        # 6. Actionable Recommendations
        high_priority_gaps = [g["skill"] for g in skill_analysis["missing_skills"] if g["priority"] == "HIGH"]
        action_recommendations = []
        if high_priority_gaps:
            action_recommendations.append(
                f"Prioritize acquiring core competencies: {', '.join(high_priority_gaps[:3])}."
            )
        if skill_analysis["missing_count"] > len(high_priority_gaps):
            other_gaps = [g["skill"] for g in skill_analysis["missing_skills"] if g["priority"] != "HIGH"]
            action_recommendations.append(
                f"Familiarize with complementary tools and infrastructure: {', '.join(other_gaps[:3])}."
            )
        if not skill_analysis["missing_skills"]:
            action_recommendations.append("All primary technical requirements are met. Focus on architecture showcase and project portfolio.")

        return {
            "overall_score": overall_score,
            "fit_tier": fit_tier,
            "score_breakdown": {
                "skill_coverage_score": score_coverage,
                "semantic_similarity_score": score_semantic,
                "tfidf_similarity_score": score_tfidf,
                "weights": {
                    "skill_coverage": cfg.weight_skill_coverage,
                    "semantic_similarity": cfg.weight_semantic,
                    "tfidf_similarity": cfg.weight_tfidf,
                },
            },
            "matched_skills": skill_analysis["matched_skills"],
            "missing_skills": skill_analysis["missing_skills"],
            "bonus_skills": skill_analysis["bonus_skills"],
            "category_breakdown": skill_analysis["category_breakdown"],
            "shared_keywords": lexical_analysis["shared_terms"][:10],
            "executive_summary": summary_statement,
            "action_recommendations": action_recommendations,
            "disclaimer": DISCLAIMER_TEXT,
        }


hybrid_scorer = HybridScorer()
