from qdrant_client import QdrantClient
import os
import logging
import glob

logger = logging.getLogger(__name__)

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)

def retrieve_knowledge(query, collection="benchmark_knowledge", top_k=3, benchmark_id=None):
    try:
        # Vectorize query (simple embedding; use a model like sentence-transformers in production)
        query_vector = [0.1] * 384  # Placeholder; replace with actual embedding
        results = client.query_points(collection_name=collection, query=query_vector, limit=top_k)
        return [hit.payload for hit in results.points]
    except Exception as e:
        logger.warning(f"Qdrant connection failed: {e}. Falling back to docs knowledge.")
        return load_docs_knowledge(benchmark_id)

def load_docs_knowledge(benchmark_id=None):
    knowledge = []

    if not benchmark_id:
        logger.warning("No benchmark_id provided for docs fallback. Returning empty knowledge.")
        return knowledge

    base_dir = os.path.join("benchmarks", "config", "knowledge_docs")
    if not os.path.exists(base_dir):
        logger.warning(f"Knowledge docs directory not found: {base_dir}")
        return knowledge

    # Supported conventions:
    # 1) File-based: benchmarks/config/knowledge_docs/<benchmark_id>.md|adoc|txt
    # 2) Folder-based: benchmarks/config/knowledge_docs/<benchmark_id>/*
    matched_files = []

    for ext in ["md", "adoc", "txt"]:
        direct_file = os.path.join(base_dir, f"{benchmark_id}.{ext}")
        if os.path.exists(direct_file):
            matched_files.append(direct_file)

    benchmark_dir = os.path.join(base_dir, benchmark_id)
    if os.path.isdir(benchmark_dir):
        for ext in ["md", "adoc", "txt"]:
            matched_files.extend(sorted(glob.glob(os.path.join(benchmark_dir, f"*.{ext}"))))

    # De-duplicate while preserving order
    deduped_files = list(dict.fromkeys(matched_files))

    if not deduped_files:
        logger.warning(f"No benchmark-specific knowledge docs found for '{benchmark_id}' in {base_dir}")
        return knowledge

    logger.info(f"Loading {len(deduped_files)} benchmark knowledge doc(s) for '{benchmark_id}'")

    for doc_file in deduped_files:
        try:
            with open(doc_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()

            if not content:
                continue

            snippet = content[:3000]
            if len(content) > 3000:
                snippet += "\n..."

            # Keep output as list[str] for compatibility with prompt/email rendering
            knowledge.append(
                f"Source: {os.path.basename(doc_file)}\n"
                f"Benchmark: {benchmark_id}\n"
                f"Evidence Notes:\n{snippet}"
            )
        except Exception as e:
            logger.warning(f"Failed to load {doc_file}: {e}")

    return knowledge