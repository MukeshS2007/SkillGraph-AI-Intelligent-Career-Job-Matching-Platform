from typing import Dict, List, Set, Any, Tuple
from app.ml.skill_extractor import skill_extractor
from app.ml.taxonomy import SKILLS_TAXONOMY

# Category Importance Weights
DEFAULT_CATEGORY_WEIGHTS: Dict[str, float] = {
    "programming_languages": 1.5,
    "frameworks": 1.3,
    "databases": 1.2,
    "cloud": 1.2,
    "machine_learning": 1.2,
    "tools": 1.0,
}

# Skill category lookup
SKILL_TO_CATEGORY: Dict[str, str] = {}
for cat, skills in SKILLS_TAXONOMY.items():
    for skill_name in skills.keys():
        SKILL_TO_CATEGORY[skill_name] = cat


class SkillMatcher:
    def __init__(self, category_weights: Dict[str, float] = None):
        self.category_weights = category_weights or DEFAULT_CATEGORY_WEIGHTS

    def extract_job_skills(self, job_text: str) -> Dict[str, Any]:
        """
        Extracts required technical skills from job description text.
        """
        return skill_extractor.extract_skills(job_text)

    def compare_skills(
        self,
        candidate_skills: Dict[str, List[str]],
        job_skills: Dict[str, List[str]],
    ) -> Dict[str, Any]:
        """
        Compares candidate extracted skills with required job skills.
        Identifies:
        - matched_skills: Skills possessed by candidate that match job requirements
        - missing_skills: Required job skills missing from candidate resume
        - bonus_skills: Candidate skills outside the job scope
        - category_breakdown: Coverage percentage per category
        - weighted_coverage_score: Float in [0.0, 100.0]
        """
        # Flatten skills
        cand_flat: Set[str] = set()
        for skills in candidate_skills.values():
            cand_flat.update(skills)

        job_flat: Set[str] = set()
        for skills in job_skills.values():
            job_flat.update(skills)

        if not job_flat:
            # If job specifies no explicit skills, default to neutral coverage
            return {
                "matched_skills": [],
                "missing_skills": [],
                "bonus_skills": sorted(list(cand_flat)),
                "weighted_coverage_score": 100.0 if cand_flat else 0.0,
                "category_breakdown": {
                    cat: {
                        "coverage_pct": 100.0 if any(SKILL_TO_CATEGORY.get(s) == cat for s in cand_flat) else 0.0,
                        "matched_skills": [],
                        "missing_skills": [],
                        "required_count": 0,
                    }
                    for cat in SKILLS_TAXONOMY.keys()
                },
                "matched_count": 0,
                "missing_count": 0,
                "total_required_count": 0,
            }

        matched_set = cand_flat.intersection(job_flat)
        missing_set = job_flat.difference(cand_flat)
        bonus_set = cand_flat.difference(job_flat)

        # Calculate weighted skill coverage score
        total_possible_weight = 0.0
        earned_weight = 0.0

        for skill in job_flat:
            cat = SKILL_TO_CATEGORY.get(skill, "tools")
            weight = self.category_weights.get(cat, 1.0)
            total_possible_weight += weight
            if skill in matched_set:
                earned_weight += weight

        if total_possible_weight > 0:
            coverage_score = (earned_weight / total_possible_weight) * 100.0
        else:
            coverage_score = 0.0

        coverage_score = round(max(0.0, min(100.0, coverage_score)), 2)

        # Category-by-category breakdown
        category_breakdown: Dict[str, Dict[str, Any]] = {}
        for cat in SKILLS_TAXONOMY.keys():
            req_in_cat = [s for s in job_flat if SKILL_TO_CATEGORY.get(s) == cat]
            matched_in_cat = [s for s in matched_set if SKILL_TO_CATEGORY.get(s) == cat]

            if req_in_cat:
                cat_pct = round((len(matched_in_cat) / len(req_in_cat)) * 100.0, 1)
            else:
                cat_pct = 100.0 if any(SKILL_TO_CATEGORY.get(s) == cat for s in cand_flat) else 0.0

            category_breakdown[cat] = {
                "coverage_pct": cat_pct,
                "matched_skills": sorted(matched_in_cat),
                "missing_skills": sorted([s for s in missing_set if SKILL_TO_CATEGORY.get(s) == cat]),
                "required_count": len(req_in_cat),
            }

        # Build detailed matched skills objects with explanations
        detailed_matches = []
        for s in sorted(list(matched_set)):
            cat = SKILL_TO_CATEGORY.get(s, "tools")
            detailed_matches.append({
                "skill": s,
                "category": cat,
                "weight": self.category_weights.get(cat, 1.0),
                "reason": f"Explicit match for required {cat.replace('_', ' ')} competency.",
            })

        # Build detailed missing skills objects with priority and reasoning
        detailed_gaps = []
        for s in sorted(list(missing_set)):
            cat = SKILL_TO_CATEGORY.get(s, "tools")
            weight = self.category_weights.get(cat, 1.0)
            if weight >= 1.3:
                priority = "HIGH"
                impact = "Core architectural / language competency required for the primary stack."
            elif weight >= 1.2:
                priority = "MEDIUM"
                impact = "Important infrastructure, data, or specialized domain requirement."
            else:
                priority = "LOW"
                impact = "Tooling or workflow requirement that can typically be learned on the job."

            detailed_gaps.append({
                "skill": s,
                "category": cat,
                "priority": priority,
                "weight": weight,
                "reason": impact,
            })

        return {
            "matched_skills": detailed_matches,
            "missing_skills": detailed_gaps,
            "bonus_skills": sorted(list(bonus_set)),
            "weighted_coverage_score": coverage_score,
            "category_breakdown": category_breakdown,
            "matched_count": len(matched_set),
            "missing_count": len(missing_set),
            "total_required_count": len(job_flat),
        }


skill_matcher = SkillMatcher()
