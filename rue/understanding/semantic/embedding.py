from sentence_transformers import SentenceTransformer
from rue.understanding.store.config import settings

# Load model lazily
_model = None

def get_embedding_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
    return _model

def generate_embedding(text: str) -> list[float]:
    """Generates an embedding for the given text."""
    model = get_embedding_model()
    # SentenceTransformer returns numpy arrays, convert to float list for pgvector
    return model.encode(text).tolist()

def generate_embeddings_batch(texts: list[str]) -> list[list[float]]:
    """Generates embeddings for a batch of texts."""
    model = get_embedding_model()
    embeddings = model.encode(texts)
    return embeddings.tolist()
