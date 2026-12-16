
import json
from pathlib import Path
from sentence_transformers import SentenceTransformer

INPUT_PATH = Path("data/processed/apple_2023_chunks.json")
OUTPUT_PATH = Path("data/processed/apple_2023_embeddings.json")

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def generate_embeddings():
    chunks = json.loads(INPUT_PATH.read_text(encoding="utf-8"))

    model = SentenceTransformer(MODEL_NAME, device="cpu")

    texts = [chunk["content"] for chunk in chunks]

    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True
    )

    results = []

    for chunk, embedding in zip(chunks, embeddings):
        results.append({
            "page_number": chunk["page_number"],
            "chunk_index": chunk["chunk_index"],
            "content": chunk["content"],
            "embedding": embedding.tolist()
        })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(results, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"Chunks processed: {len(results)}")
    print(f"Embedding dimensions: {len(embeddings[0])}")
    print(f"Embeddings saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    generate_embeddings()
