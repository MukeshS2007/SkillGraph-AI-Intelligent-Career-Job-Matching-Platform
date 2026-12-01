import logging
import math
import os
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

# Semantic concept clusters that capture semantic relatedness
# Enables dense embedding projection where related terms cluster together
SEMANTIC_CLUSTERS = [
    # 0: Backend & Distributed Systems
    ["backend", "server", "distributed", "microservices", "api", "rest", "grpc", "architecture", "scalability", "concurrency", "throughput", "latency"],
    # 1: Frontend & UI/UX
    ["frontend", "ui", "ux", "browser", "component", "state", "client", "responsive", "react", "vue", "angular", "dom", "css", "html", "javascript", "typescript"],
    # 2: Cloud, DevOps & Infrastructure
    ["cloud", "infrastructure", "devops", "container", "docker", "kubernetes", "k8s", "orchestration", "deployment", "ci/cd", "pipeline", "aws", "azure", "gcp", "terraform", "ansible"],
    # 3: Databases & Data Engineering
    ["database", "db", "sql", "nosql", "query", "schema", "indexing", "postgresql", "mysql", "mongodb", "redis", "cache", "data", "pipeline", "etl", "warehouse"],
    # 4: Machine Learning & AI
    ["machine learning", "deep learning", "ai", "artificial intelligence", "model", "neural", "training", "inference", "nlp", "computer vision", "llm", "transformers", "pytorch", "tensorflow"],
    # 5: Security & Reliability
    ["security", "authentication", "authorization", "jwt", "oauth", "encryption", "sre", "reliability", "monitoring", "alerting", "metrics", "logging", "audit"],
    # 6: Software Engineering & Agile
    ["git", "github", "testing", "unit test", "integration", "qa", "agile", "scrum", "sprint", "jira", "code review", "refactoring", "clean code"],
    # 7: Mobile & Cross-Platform
    ["mobile", "ios", "android", "swift", "kotlin", "react native", "flutter", "app store"],
]

# Precompile single-pass tokenizer and split single-word vs multi-word/special patterns
_WORD_RE = re.compile(r"\b[a-z0-9_]+\b")
_SINGLE_WORD_CLUSTERS: dict[str, list[int]] = defaultdict(list)
_PHRASE_PATTERNS: list[tuple[int, str, re.Pattern]] = []

for _c_idx, _terms in enumerate(SEMANTIC_CLUSTERS):
    for _term in _terms:
        if re.fullmatch(r"[a-z0-9_]+", _term):
            _SINGLE_WORD_CLUSTERS[_term].append(_c_idx)
        else:
            _words = _WORD_RE.findall(_term)
            _trigger = _words[0] if _words else ""
            _PHRASE_PATTERNS.append((_c_idx, _trigger, re.compile(r"\b" + re.escape(_term) + r"\b")))

_SINGLE_WORD_ITEMS = tuple((k, tuple(v)) for k, v in _SINGLE_WORD_CLUSTERS.items())
_NUM_CLUSTERS = len(SEMANTIC_CLUSTERS)


class DenseSemanticMatcher:
    """
    Computes dense semantic embeddings and cosine similarity.
    Supports Sentence Transformers (`all-MiniLM-L6-v2`) with an optimized,
    single-pass domain latent projection fallback and bounded LRU caching.
    """
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.transformer_model = None
        self._try_load_transformer()
        self._encode_cached = lru_cache(maxsize=256)(self._encode_raw)

    def _try_load_transformer(self) -> None:
        # Avoid hanging on Python 3.14 free-threading or offline sandbox without network
        if sys.version_info < (3, 14) and os.environ.get("USE_PURE_PYTHON_MATCHER") != "1":
            try:
                from sentence_transformers import SentenceTransformer
                self.transformer_model = SentenceTransformer(self.model_name)
            except (ImportError, OSError, RuntimeError, ValueError) as exc:
                logger.warning("SentenceTransformer unavailable, using domain cluster fallback: %s", exc)
                self.transformer_model = None

    def _encode_raw(self, text: str) -> tuple[float, ...]:
        """
        Internal uncached encoder returning an immutable unit-normalized tuple.
        """
        if not text or not text.strip():
            return (0.0,) * (_NUM_CLUSTERS * 4)

        if self.transformer_model is not None:
            try:
                emb = self.transformer_model.encode(text, convert_to_numpy=True)
                norm = np.linalg.norm(emb)
                if norm > 0:
                    emb = emb / norm
                return tuple(emb.tolist())
            except (RuntimeError, ValueError, TypeError, OSError) as exc:
                logger.warning("Transformer encoding failed, falling back to domain cluster projection: %s", exc)

        # Single-pass domain latent projection fallback (32-dimensional embedding)
        clean_text = text.lower()
        word_counts = Counter(_WORD_RE.findall(clean_text))
        cluster_scores = [0.0] * _NUM_CLUSTERS

        for word, c_indices in _SINGLE_WORD_ITEMS:
            cnt = word_counts.get(word, 0)
            if cnt > 0:
                contrib = 1.0 + math.log(cnt)
                for c_idx in c_indices:
                    cluster_scores[c_idx] += contrib

        for c_idx, trigger, pattern in _PHRASE_PATTERNS:
            if trigger and trigger not in word_counts:
                continue
            matches = len(pattern.findall(clean_text))
            if matches > 0:
                cluster_scores[c_idx] += 1.0 + math.log(matches)

        embedding = [0.0] * (_NUM_CLUSTERS * 4)
        for c_idx, c_score in enumerate(cluster_scores):
            if c_score > 0.0:
                base_idx = c_idx * 4
                embedding[base_idx] = c_score
                embedding[base_idx + 1] = c_score * 0.75
                embedding[base_idx + 2] = c_score * 0.50
                embedding[base_idx + 3] = c_score * 0.25

        vec = np.array(embedding, dtype=np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return tuple(vec.tolist())

    def encode(self, text: str) -> list[float]:
        """
        Encodes document text into a unit-normalized dense vector (LRU-cached).
        """
        if not text or not text.strip():
            return [0.0] * (_NUM_CLUSTERS * 4)
        return list(self._encode_cached(text))

    def compute_similarity(
        self,
        text_a: str,
        text_b: str,
        embedding_a: list[float] | None = None,
        embedding_b: list[float] | None = None,
    ) -> dict[str, Any]:
        """
        Computes dense semantic cosine similarity between two texts,
        optionally reusing precomputed unit-normalized embeddings.
        """
        emb_a_tuple = tuple(embedding_a) if embedding_a else self._encode_cached(text_a)
        emb_b_tuple = tuple(embedding_b) if embedding_b else self._encode_cached(text_b)

        # Fallback safeguard if stored embedding dimension differs from active model
        if len(emb_a_tuple) != len(emb_b_tuple):
            emb_a_tuple = self._encode_cached(text_a)
            emb_b_tuple = self._encode_cached(text_b)

        vec_a = np.array(emb_a_tuple, dtype=np.float32)
        vec_b = np.array(emb_b_tuple, dtype=np.float32)

        norm_a = np.linalg.norm(vec_a)
        norm_b = np.linalg.norm(vec_b)

        if norm_a == 0 or norm_b == 0:
            sim = 0.0
        else:
            sim = float(np.dot(vec_a, vec_b) / (norm_a * norm_b))

        sim = max(0.0, min(1.0, sim))
        semantic_score = round(sim * 100.0, 2)

        return {
            "semantic_similarity": semantic_score,
            "embedding_a": vec_a.tolist(),
            "embedding_b": vec_b.tolist(),
        }


semantic_matcher = DenseSemanticMatcher()
