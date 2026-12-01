import itertools
import math
import re
from collections import Counter
from collections.abc import Mapping
from functools import lru_cache
from types import MappingProxyType
from typing import Any

# Standard English stop words
ENGLISH_STOP_WORDS: set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both",
    "but", "by", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does", "doesn't",
    "doing", "don't", "down", "during", "each", "few", "for", "from", "further", "had", "hadn't",
    "has", "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here",
    "here's", "hers", "herself", "him", "himself", "his", "how", "how's", "i", "i'd", "i'll",
    "i'm", "i've", "if", "in", "into", "is", "isn't", "it", "it's", "its", "itself", "let's",
    "me", "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off", "on", "once",
    "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same",
    "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so", "some", "such",
    "than", "that", "that's", "the", "their", "theirs", "them", "themselves", "then", "there",
    "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this", "those",
    "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "we'd",
    "we'll", "we're", "we've", "were", "weren't", "what", "what's", "when", "when's", "where",
    "where's", "which", "while", "who", "who's", "whom", "why", "why's", "with", "won't", "would",
    "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your", "yours", "yourself",
    "yourselves", "will", "shall", "may", "might", "must", "can",
}

_LEXICAL_TOKEN_RE = re.compile(r"[a-zA-Z0-9\+\#\.\-]+")
_STRIP_CHARS = ".,;:!?()[]{}'\""
# For N=2 corpus: shared terms (df=2) have idf = ln(3/3)+1 = 1.0; unique terms (df=1) have ln(3/2)+1
_IDF_UNIQUE = math.log(1.5) + 1.0


class LexicalMatcher:
    """
    High-performance TF-IDF vectorizer and Cosine Similarity engine with n-gram support.
    Computes exact lexical overlap without allocating dense union dictionaries and caches
    token-frequency extraction for repeated resume-to-job matching.
    """
    def __init__(self, ngram_range: tuple[int, int] = (1, 2), sublinear_tf: bool = True):
        self.ngram_range = ngram_range
        self.sublinear_tf = sublinear_tf
        self._get_tf_map = lru_cache(maxsize=256)(self._compute_tf_map)

    def _tokenize(self, text: str) -> list[str]:
        stop_words = ENGLISH_STOP_WORDS
        tokens = []
        for raw in _LEXICAL_TOKEN_RE.findall(text.lower()):
            token = raw.strip(_STRIP_CHARS)
            if len(token) > 1 and token not in stop_words:
                tokens.append(token)
        return tokens

    def _extract_ngrams(self, tokens: list[str]) -> list[str]:
        min_n, max_n = self.ngram_range
        if min_n == 1 and max_n == 2:
            if len(tokens) < 2:
                return list(tokens)
            ngrams = list(tokens)
            ngrams.extend(f"{a} {b}" for a, b in itertools.pairwise(tokens))
            return ngrams

        ngrams = []
        n_tokens = len(tokens)
        for n in range(min_n, max_n + 1):
            for i in range(n_tokens - n + 1):
                ngrams.append(" ".join(tokens[i : i + n]))
        return ngrams

    def _compute_tf_map(self, text: str) -> Mapping[str, float]:
        if not text:
            return MappingProxyType({})
        tokens = self._tokenize(text)
        if not tokens:
            return MappingProxyType({})
        counts = Counter(self._extract_ngrams(tokens))
        if self.sublinear_tf:
            weights = {term: 1.0 + math.log(cnt) for term, cnt in counts.items()}
        else:
            weights = {term: float(cnt) for term, cnt in counts.items()}
        return MappingProxyType(weights)

    def compute_similarity(self, text_a: str, text_b: str) -> dict[str, Any]:
        """
        Computes the TF-IDF cosine similarity between two text documents.
        Uses exact N=2 analytical IDF weights over shared vs unique terms.
        """
        tf_a = self._get_tf_map(text_a)
        tf_b = self._get_tf_map(text_b)

        if not tf_a or not tf_b:
            return {
                "similarity_score": 0.0,
                "shared_terms": [],
            }

        shared_keys = tf_a.keys() & tf_b.keys()

        norm_a_sq = 0.0
        for term, tf_val in tf_a.items():
            w = tf_val if term in shared_keys else (tf_val * _IDF_UNIQUE)
            norm_a_sq += w * w

        norm_b_sq = 0.0
        for term, tf_val in tf_b.items():
            w = tf_val if term in shared_keys else (tf_val * _IDF_UNIQUE)
            norm_b_sq += w * w

        if norm_a_sq == 0.0 or norm_b_sq == 0.0:
            return {
                "similarity_score": 0.0,
                "shared_terms": [],
            }

        dot_product = 0.0
        shared_terms: list[tuple[str, float]] = []
        for term in shared_keys:
            prod = tf_a[term] * tf_b[term]
            dot_product += prod
            shared_terms.append((term, prod))

        cosine_sim = dot_product / (math.sqrt(norm_a_sq) * math.sqrt(norm_b_sq))
        cosine_sim = max(0.0, min(1.0, cosine_sim))
        similarity_score = round(cosine_sim * 100.0, 2)

        shared_terms.sort(key=lambda x: x[1], reverse=True)
        top_shared = [term for term, _ in shared_terms[:15]]

        return {
            "similarity_score": similarity_score,
            "shared_terms": top_shared,
        }


lexical_matcher = LexicalMatcher(ngram_range=(1, 2), sublinear_tf=True)
