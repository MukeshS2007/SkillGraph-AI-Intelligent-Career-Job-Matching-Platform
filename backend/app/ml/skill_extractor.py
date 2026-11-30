import os
import re
import sys
from typing import Dict, List, Set, Any, Optional

from app.ml.taxonomy import SKILLS_TAXONOMY

# Try importing spaCy PhraseMatcher on supported Python runtimes (< 3.14);
# gracefully fallback to pure-Python PhraseMatcher if on pre-release Python or if native DLL is blocked
HAS_SPACY = False
if sys.version_info < (3, 14) and os.environ.get("USE_PURE_PYTHON_MATCHER") != "1":
    try:
        import spacy
        from spacy.matcher import PhraseMatcher as SpacyPhraseMatcher
        HAS_SPACY = True
    except (ImportError, Exception):
        HAS_SPACY = False


class PurePythonPhraseMatcher:
    """
    High-performance Trie-based Phrase Matcher with word-boundary awareness.
    Serves as a robust, native-compatible equivalent to spaCy PhraseMatcher
    that is immune to operating system native DLL policy restrictions.
    """
    def __init__(self):
        self.trie: Dict[str, Any] = {}
        # Characters that can be part of tech terms (e.g., C++, C#, .NET, CI/CD, Node.js)
        self.special_terms = {"c++", "c#", ".net", "ci/cd", "node.js", "next.js", "vue.js", "nest.js", "react.js"}

    def _tokenize(self, text: str) -> List[str]:
        # Tokenize while preserving special technical terms with punctuation
        tokens = []
        for word in re.findall(r"[\w\+\#\.\/\-]+", text.lower()):
            if word not in self.special_terms:
                word = word.rstrip(".,;:!?()[]{}'\"")
                word = word.lstrip(",;:!?()[]{}'\"")
            if word:
                tokens.append(word)
        return tokens

    def add(self, match_id: str, phrases: List[str]) -> None:
        for phrase in phrases:
            tokens = self._tokenize(phrase)
            if not tokens:
                continue
            node = self.trie
            for token in tokens:
                if token not in node:
                    node[token] = {}
                node = node[token]
            if "_matches" not in node:
                node["_matches"] = []
            node["_matches"].append(match_id)

    def match(self, text: str) -> List[str]:
        tokens = self._tokenize(text)
        matches: List[str] = []
        n = len(tokens)

        for i in range(n):
            node = self.trie
            j = i
            while j < n and tokens[j] in node:
                node = node[tokens[j]]
                if "_matches" in node:
                    matches.extend(node["_matches"])
                j += 1

        return matches


class TechnicalSkillExtractor:
    def __init__(self):
        self.use_spacy = HAS_SPACY
        self.pattern_map: Dict[str, Dict[str, str]] = {}

        if self.use_spacy:
            self.nlp = spacy.blank("en")
            self.matcher = SpacyPhraseMatcher(self.nlp.vocab, attr="LOWER")
            self._init_spacy_matcher()
        else:
            self.pure_matcher = PurePythonPhraseMatcher()
            self._init_pure_matcher()

    def _init_spacy_matcher(self) -> None:
        pattern_id = 0
        for category, skills in SKILLS_TAXONOMY.items():
            for canonical_name, aliases in skills.items():
                docs = [self.nlp.make_doc(alias) for alias in aliases]
                match_id = f"SKILL_{pattern_id}"
                pattern_id += 1
                self.matcher.add(match_id, docs)
                self.pattern_map[match_id] = {
                    "category": category,
                    "canonical_name": canonical_name,
                }

    def _init_pure_matcher(self) -> None:
        pattern_id = 0
        for category, skills in SKILLS_TAXONOMY.items():
            for canonical_name, aliases in skills.items():
                match_id = f"SKILL_{pattern_id}"
                pattern_id += 1
                self.pure_matcher.add(match_id, aliases)
                self.pattern_map[match_id] = {
                    "category": category,
                    "canonical_name": canonical_name,
                }

    def extract_skills(self, text: str) -> Dict[str, Any]:
        """
        Parses text and extracts technical skills categorized into 6 groups:
        - programming_languages
        - frameworks
        - databases
        - cloud
        - machine_learning
        - tools
        """
        if not text or not text.strip():
            return {
                "categories": {cat: [] for cat in SKILLS_TAXONOMY.keys()},
                "flat_skills": [],
                "total_skills_count": 0,
            }

        categorized: Dict[str, Set[str]] = {cat: set() for cat in SKILLS_TAXONOMY.keys()}
        all_canonical_skills: Set[str] = set()

        if self.use_spacy:
            doc = self.nlp(text)
            matches = self.matcher(doc)
            matched_ids = [self.nlp.vocab.strings[m[0]] for m in matches]
        else:
            matched_ids = self.pure_matcher.match(text)

        for match_id_str in matched_ids:
            info = self.pattern_map.get(match_id_str)
            if not info:
                continue

            category = info["category"]
            canonical_name = info["canonical_name"]

            # Filter out generic word "go" unless capitalized or in Go/Golang programming context
            if canonical_name == "Go":
                # Ensure it's not a generic English verb
                if not re.search(r"\b(Go|Golang|go\s*developer|go\s*programming)\b", text):
                    continue

            categorized[category].add(canonical_name)
            all_canonical_skills.add(canonical_name)

        result_categories: Dict[str, List[str]] = {
            cat: sorted(list(skills)) for cat, skills in categorized.items()
        }
        flat_skills: List[str] = sorted(list(all_canonical_skills))

        return {
            "categories": result_categories,
            "flat_skills": flat_skills,
            "total_skills_count": len(flat_skills),
        }


# Singleton instance
skill_extractor = TechnicalSkillExtractor()
