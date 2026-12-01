"""Meaning-based (dense) search: sections are split into overlapping chunks, each chunk is embedded,
and a section scores as its best chunk (max-passage). Needs `uv sync --group search`.

The embedding model (about 70 MB) downloads once into the cache directory; chunk embeddings are
cached there too, keyed by model and chunk text, so later runs start in a second.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from .corpus import Section

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
# BGE's recommended instruction for short queries against passages.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
CHUNK_WORDS = 200  # well under the model's 512-token limit
CHUNK_OVERLAP = 50
# The exact model our results were produced with: Qdrant/bge-small-en-v1.5-onnx-Q at this revision,
# with these file hashes. fastembed loads the snapshot that refs/main points to and would take a new
# upstream revision silently, so we check the revision and every file, and refuse anything else.
MODEL_REPO_DIR = "models--Qdrant--bge-small-en-v1.5-onnx-Q"
MODEL_REVISION = "aa8f8b060edb00e03bfdd08813a2949946c8ba55"
MODEL_FILES_SHA256 = {
    "config.json": "13582bcf2effc85b7bf3d3f5532e686bc1c9ce86bb009d10f0ec33cbe92299dd",
    "model_optimized.onnx": "51f1bd0addd6e859e42c2c8021a5e5461385bb676a649f4b269aa445449f2431",
    "special_tokens_map.json": "5d5b662e421ea9fac075174bb0688ee0d9431699900b90662acd44b2a350503a",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    "tokenizer_config.json": "0b29c7bfc889e53b36d9dd3e686dd4300f6525110eaa98c76a5dafceb2029f53",
}


def check_pinned_model(models_dir: Path) -> str:
    """Check that the loaded snapshot (refs/main) is the pinned revision with the pinned files.

    Returns the revision; raises RuntimeError with a fix-it hint otherwise.
    """
    repo = models_dir / MODEL_REPO_DIR
    ref = repo / "refs" / "main"
    revision = ref.read_text().strip() if ref.exists() else "missing"
    problems = [] if revision == MODEL_REVISION else [f"refs/main is {revision}, expected {MODEL_REVISION}"]
    for name, expected in MODEL_FILES_SHA256.items():
        path = repo / "snapshots" / revision / name
        if not path.exists():
            problems.append(f"{name} missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            problems.append(f"{name} has a different sha256")
    if problems:
        raise RuntimeError(
            "Embedding model is not the pinned version (" + "; ".join(problems) + f"). Delete {models_dir} "
            "to download it again, or update MODEL_REVISION and MODEL_FILES_SHA256 on purpose and re-run "
            "the evaluation.")
    return revision


def cache_dir() -> Path:
    return Path(os.getenv("SEARCH_CACHE_DIR") or Path.cwd() / ".cache" / "search")


def chunk_section(section: Section, words: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Overlapping word windows, each prefixed with the heading so it keeps its topic."""
    if overlap >= words:
        raise ValueError("overlap must be smaller than the chunk size")
    tokens = section.text.split()
    head = f"{section.heading}\n" if section.heading else ""
    if not tokens:
        return [head.strip() or section.section_id]
    step = words - overlap
    starts = range(0, max(len(tokens) - overlap, 1), step)
    return [head + " ".join(tokens[i:i + words]) for i in starts]


class SemanticIndex:
    def __init__(self, sections: list[Section], model: str = DEFAULT_MODEL):
        import numpy as np
        from fastembed import TextEmbedding

        self._np = np
        self.model_name = model
        self.chunks: list[str] = []
        self.owner: list[int] = []  # chunk -> section index
        for i, section in enumerate(sections):
            for chunk in chunk_section(section):
                self.chunks.append(chunk)
                self.owner.append(i)
        self.owner_array = np.asarray(self.owner)
        self.n_sections = len(sections)
        cache = cache_dir()
        self.model = TextEmbedding(model_name=model, cache_dir=str(cache / "models"))
        self.model_revision = check_pinned_model(cache / "models") if model == DEFAULT_MODEL else ""
        self.vectors = self._load_or_embed(cache)

    def _load_or_embed(self, cache: Path):
        np = self._np
        # The key includes the model revision, so a different model never reuses old section vectors
        # (the files of that revision are checked by check_pinned_model).
        key = hashlib.sha256("\x00".join([self.model_name, self.model_revision, *self.chunks]).encode()).hexdigest()[:16]
        path = cache / f"{self.model_name.replace('/', '__')}-{key}.npy"
        if path.exists():
            return np.load(path)
        vectors = self._normalize(np.asarray(list(self.model.embed(self.chunks, batch_size=32)), dtype=np.float32))
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, vectors)
        return vectors

    def _normalize(self, m):
        return m / self._np.maximum(self._np.linalg.norm(m, axis=1, keepdims=True), 1e-12)

    def scores(self, question: str) -> list[float]:
        """Cosine similarity of each section's best chunk to the question."""
        np = self._np
        q = self._normalize(np.asarray(list(self.model.embed([QUERY_PREFIX + question])), dtype=np.float32))[0]
        chunk_scores = self.vectors @ q
        best = np.full(self.n_sections, -1.0, dtype=np.float32)
        np.maximum.at(best, self.owner_array, chunk_scores)
        return best.tolist()
