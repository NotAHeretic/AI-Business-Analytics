
from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2",
    device="cpu"
)

embedding = model.encode("Business analytics and decision support")

print("Embedding shape:", embedding.shape)
print("Embedding dimensions:", len(embedding))
print("Model loaded successfully.")
