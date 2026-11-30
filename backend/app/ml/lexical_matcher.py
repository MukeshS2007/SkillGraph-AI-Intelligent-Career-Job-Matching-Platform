import math
import re
from collections import Counter
from typing import Dict, List, Set, Tuple, Any

# Standard English stop words
ENGLISH_STOP_WORDS: Set[str] = {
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


class LexicalMatcher:
    """
    High-performance TF-IDF vectorizer and Cosine Similarity engine with n-gram support.
    Computes exact lexical overlap without external multiprocessing locks.
    """
    def __init__(self, ngram_range: Tuple[int, int] = (1, 2), sublinear_tf: bool = True):
        self.ngram_range = ngram_range
        self.sublinear_tf = sublinear_tf

    def _tokenize(self, text: str) -> List[str]:
        # Clean and extract alphanumeric tokens, preserving technical symbols (+, #, ., -)
        raw_tokens = re.findall(r"[a-zA-Z0-9\+\#\.\-]+", text.lower())
        tokens = []
        for t in raw_tokens:
            token = t.strip(".,;:!?()[]{}'\"")
            if token and token not in ENGLISH_STOP_WORDS and len(token) > 1:
                tokens.append(token)
        return tokens

    def _extract_ngrams(self, tokens: List[str]) -> List[str]:
        min_n, max_n = self.ngram_range
        ngrams = []
        n_tokens = len(tokens)

        for n in range(min_n, max_n + 1):
            for i in range(n_tokens - n + 1):
                ngram = " ".join(tokens[i : i + n])
                ngrams.append(ngram)

        return ngrams

    def compute_similarity(self, text_a: str, text_b: str) -> Dict[str, Any]:
        """
        Computes the TF-IDF cosine similarity between two text documents.
        Returns:
            - similarity_score: float in [0.0, 100.0]
            - shared_terms: list of high-weight overlapping keywords
        """
        tokens_a = self._tokenize(text_a)
        tokens_b = self._tokenize(text_b)

        if not tokens_a or not tokens_b:
            return {
                "similarity_score": 0.0,
                "shared_terms": [],
            }

        ngrams_a = self._extract_ngrams(tokens_a)
        ngrams_b = self._extract_ngrams(tokens_b)

        tf_a = Counter(ngrams_a)
        tf_b = Counter(ngrams_b)

        # Build vocabulary across both documents
        vocabulary = set(tf_a.keys()).union(set(tf_b.keys()))

        # Compute document frequencies (corpus N=2)
        # Smooth IDF: ln((1 + N) / (1 + df)) + 1
        n_docs = 2
        idf: Dict[str, float] = {}
        for term in vocabulary:
            df = (1 if term in tf_a else 0) + (1 if term in tf_b else 0)
            idf[term] = math.log((1 + n_docs) / (1 + df)) + 1.0

        # Build TF-IDF vectors
        vec_a: Dict[str, float] = {}
        vec_b: Dict[str, float] = {}

        for term in vocabulary:
            # Term Frequency (Sublinear scaling: 1 + ln(count))
            if term in tf_a:
                count_a = tf_a[term]
                tf_val_a = (1.0 + math.log(count_a)) if self.sublinear_tf else float(count_a)
                vec_a[term] = tf_val_a * idf[term]
            else:
                vec_a[term] = 0.0

            if term in tf_b:
                count_b = tf_b[term]
                tf_val_b = (1.0 + math.log(count_b)) if self.sublinear_tf else float(count_b)
                vec_b[term] = tf_val_b * idf[term]
            else:
                vec_b[term] = 0.0

        # Cosine dot product
        dot_product = sum(vec_a[t] * vec_b[t] for t in vocabulary)
        norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
        norm_b = math.sqrt(sum(v * v for v in vec_b.values()))

        if norm_a == 0.0 or norm_b == 0.0:
            cosine_sim = 0.0
        else:
            cosine_sim = dot_product / (norm_a * norm_b)

        # Clamp between 0.0 and 1.0
        cosine_sim = max(0.0, min(1.0, cosine_sim))
        similarity_score = round(cosine_sim * 100.0, 2)

        # Extract top shared overlapping terms ranked by shared weight
        shared_terms = []
        for term in vocabulary:
            if vec_a[term] > 0.0 and vec_b[term] > 0.0:
                shared_terms.append((term, vec_a[term] * vec_b[term]))

        shared_terms.sort(key=lambda x: x[1], reverse=True)
        top_shared = [term for term, _ in shared_terms[:15]]

        return {
            "similarity_score": similarity_score,
            "shared_terms": top_shared,
        }


lexical_matcher = LexicalMatcher(ngram_range=(1, 2), sublinear_tf=True)
