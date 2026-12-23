from abc import ABC, abstractmethod
import hashlib
import logging
import math
import re
from typing import Dict, List, Optional

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# Domain semantic clusters so lightweight embeddings capture technology relationships
# even when Hugging Face sentence-transformers isn't downloaded locally.
SEMANTIC_SYNONYMS: Dict[str, List[str]] = {
    "python": ["py", "python3", "cpython", "scripting", "backend", "data"],
    "javascript": ["js", "ecmascript", "es6", "frontend", "web"],
    "typescript": ["ts", "typed javascript", "javascript", "frontend", "web"],
    "react": ["reactjs", "react.js", "jsx", "frontend", "spa", "hooks"],
    "fastapi": ["fast api", "python web", "rest api", "asgi", "pydantic"],
    "django": ["django rest framework", "drf", "python web", "backend"],
    "spring boot": ["spring", "java web", "jvm", "backend", "microservices"],
    "java": ["jdk", "jvm", "oop", "enterprise", "backend"],
    "sql": ["structured query language", "relational database", "queries", "joins"],
    "postgresql": ["postgres", "psql", "pgvector", "rdbms", "sql", "database"],
    "mongodb": ["mongo", "nosql", "document database"],
    "docker": ["containers", "containerization", "dockerfile", "devops"],
    "kubernetes": ["k8s", "container orchestration", "helm", "devops", "cloud"],
    "aws": ["amazon web services", "ec2", "s3", "lambda", "cloud"],
    "git": ["github", "gitlab", "version control", "source control"],
    "rest apis": ["restful", "api design", "http", "json", "openapi", "swagger"],
    "machine learning": ["ml", "scikit-learn", "supervised learning", "modeling"],
    "deep learning": ["neural networks", "pytorch", "tensorflow", "cnn", "transformers"],
    "llm engineering": ["llms", "rag", "langchain", "prompt engineering", "generative ai", "ollama"],
    "cybersecurity": ["infosec", "owasp", "network security", "vulnerability", "siem"],
    "ci/cd": ["github actions", "jenkins", "pipelines", "automation", "devops"],
    "linux": ["bash", "shell scripting", "unix", "ubuntu", "cli"],
    "html & css": ["html5", "css3", "tailwind", "flexbox", "responsive design"],
    "data structures & algorithms": ["dsa", "algorithms", "leetcode", "complexity"],
    "pandas & numpy": ["pandas", "numpy", "dataframes", "data wrangling", "python"],
    "data visualization": ["matplotlib", "seaborn", "plotly", "tableau", "power bi", "recharts"],
    "statistics & probability": ["stats", "hypothesis testing", "bayesian", "regression"],
    "authentication & security": ["jwt", "oauth2", "rbac", "bcrypt", "owasp"],
    "testing & qa": ["pytest", "unit testing", "integration testing", "tdd"],
}


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


class BaseEmbeddingProvider(ABC):
    """Abstract embedding interface for semantic skill matching & pgvector storage."""

    provider_name: str = "base"
    dim: int = 384

    @abstractmethod
    def embed(self, text: str) -> List[float]:
        """Generate normalized embedding vector for a single string."""

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed(t) for t in texts]

    def similarity(self, text_a: str, text_b: str) -> float:
        return cosine_similarity(self.embed(text_a), self.embed(text_b))


class SentenceTransformerProvider(BaseEmbeddingProvider):
    """Hugging Face Sentence Transformers embedding provider (e.g., all-MiniLM-L6-v2)."""

    provider_name: str = "sentence_transformers"

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name, local_files_only=True)
        self.dim = self.model.get_sentence_embedding_dimension() or 384

    def embed(self, text: str) -> List[float]:
        vec = self.model.encode(text, normalize_embeddings=True)
        return [float(x) for x in vec.tolist()]

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        vecs = self.model.encode(texts, normalize_embeddings=True)
        return [[float(x) for x in v] for v in vecs.tolist()]


class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    """Embedding provider backed by local Ollama embedding endpoint."""

    provider_name: str = "ollama_embeddings"

    def __init__(self, base_url: str, model: str = "nomic-embed-text") -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.dim = 384

    def embed(self, text: str) -> List[float]:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.model, "prompt": text},
            )
            resp.raise_for_status()
            vec = resp.json().get("embedding", [])
            return _resize_and_normalize(vec, self.dim)


class LightweightSemanticProvider(BaseEmbeddingProvider):
    """
    Fast, zero-dependency 384-dim semantic embedding using token + char n-gram hashing
    augmented with domain technology ontology expansion.
    """

    provider_name: str = "lightweight_semantic"
    dim: int = 384

    def embed(self, text: str) -> List[float]:
        normalized = _normalize_text(text)
        tokens = normalized.split()
        expanded_tokens: List[str] = list(tokens)

        # Expand known synonyms/clusters
        for canonical, related in SEMANTIC_SYNONYMS.items():
            if canonical in normalized or any(r in normalized for r in related):
                expanded_tokens.append(canonical)
                expanded_tokens.extend(related[:4])

        vec = [0.0] * self.dim
        # Word unigrams & bigrams
        for tok in expanded_tokens:
            _add_feature(vec, f"w:{tok}", 2.0)
        for i in range(len(tokens) - 1):
            _add_feature(vec, f"bg:{tokens[i]}_{tokens[i+1]}", 1.8)

        # Character 3-grams for fuzzy spelling/alias similarity (e.g. Postgres vs PostgreSQL)
        compact = normalized.replace(" ", "")
        for i in range(max(0, len(compact) - 2)):
            _add_feature(vec, f"c3:{compact[i:i+3]}", 0.7)

        return _normalize_vec(vec)


def _normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9+#./&\s-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def _add_feature(vec: List[float], feature: str, weight: float) -> None:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    idx = int.from_bytes(digest[:4], "little") % len(vec)
    sign = 1.0 if (digest[4] & 1) == 0 else -1.0
    vec[idx] += sign * weight


def _normalize_vec(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return vec
    return [v / norm for v in vec]


def _resize_and_normalize(vec: List[float], dim: int) -> List[float]:
    if not vec:
        return [0.0] * dim
    if len(vec) >= dim:
        return _normalize_vec([float(x) for x in vec[:dim]])
    padded = [float(x) for x in vec] + [0.0] * (dim - len(vec))
    return _normalize_vec(padded)


_cached_embedding_provider: Optional[BaseEmbeddingProvider] = None


def get_embedding_provider() -> BaseEmbeddingProvider:
    """Return configured embedding provider with automatic lightweight semantic fallback."""
    global _cached_embedding_provider
    if _cached_embedding_provider is not None:
        return _cached_embedding_provider

    settings = get_settings()
    mode = settings.EMBEDDING_PROVIDER.lower()
    if mode in ("sentence_transformers", "auto"):
        try:
            _cached_embedding_provider = SentenceTransformerProvider(settings.EMBEDDING_MODEL)
            return _cached_embedding_provider
        except Exception:
            if mode == "sentence_transformers":
                logger.warning("SentenceTransformer unavailable; falling back to lightweight semantic.")

    _cached_embedding_provider = LightweightSemanticProvider()
    return _cached_embedding_provider
