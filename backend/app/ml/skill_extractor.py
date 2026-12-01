import os
import re
import sys
from typing import Any

from app.ml.taxonomy import SKILLS_TAXONOMY

# Try importing spaCy PhraseMatcher on supported Python runtimes (< 3.14);
# gracefully fallback to pure-Python PhraseMatcher if on pre-release Python or if native DLL is blocked
HAS_SPACY = False
if sys.version_info < (3, 14) and os.environ.get("USE_PURE_PYTHON_MATCHER") != "1":
    try:
        import spacy
        from spacy.matcher import PhraseMatcher as SpacyPhraseMatcher
        HAS_SPACY = True
    except (ImportError, OSError, RuntimeError):
        HAS_SPACY = False


_PURE_TOKEN_RE = re.compile(r"[\w\+\#\.\/\-]+")
_STRIP_PUNCT_CHARS = ".,;:!?()[]{}'\""
_GO_CONTEXT_RE = re.compile(r"\b(Go|Golang|go\s*developer|go\s*programming)\b")


class PurePythonPhraseMatcher:
    """
    High-performance Trie-based Phrase Matcher with word-boundary awareness.
    Serves as a robust, native-compatible equivalent to spaCy PhraseMatcher
    that is immune to operating system native DLL policy restrictions.
    """
    def __init__(self):
        self.trie: dict[str, Any] = {}
        # Characters that can be part of tech terms (e.g., C++, C#, .NET, CI/CD, Node.js)
        self.special_terms = {"c++", "c#", ".net", "ci/cd", "node.js", "next.js", "vue.js", "nest.js", "react.js"}

    def _tokenize(self, text: str) -> list[str]:
        # Tokenize while preserving special technical terms with punctuation
        tokens = []
        special = self.special_terms
        for word in _PURE_TOKEN_RE.findall(text.lower()):
            if word not in special:
                word = word.strip(_STRIP_PUNCT_CHARS)
            if word:
                tokens.append(word)
        return tokens

    def add(self, match_id: str, phrases: list[str]) -> None:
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

    def match(self, text: str) -> list[str]:
        tokens = self._tokenize(text)
        matches: list[str] = []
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
        self.pattern_map: dict[str, dict[str, str]] = {}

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

    def extract_skills(self, text: str) -> dict[str, Any]:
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
                "categories": {cat: [] for cat in SKILLS_TAXONOMY},
                "flat_skills": [],
                "total_skills_count": 0,
            }

        categorized: dict[str, set[str]] = {cat: set() for cat in SKILLS_TAXONOMY}
        all_canonical_skills: set[str] = set()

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
            if canonical_name == "Go" and not _GO_CONTEXT_RE.search(text):
                continue

            categorized[category].add(canonical_name)
            all_canonical_skills.add(canonical_name)

        result_categories: dict[str, list[str]] = {
            cat: sorted(skills) for cat, skills in categorized.items()
        }
        flat_skills: list[str] = sorted(all_canonical_skills)

        return {
            "categories": result_categories,
            "flat_skills": flat_skills,
            "total_skills_count": len(flat_skills),
        }


# Singleton instance
skill_extractor = TechnicalSkillExtractor()
