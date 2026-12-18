
from sentence_transformers import SentenceTransformer


def gen_embeddings(chunks):

    #return early when there are no chunks
    if not chunks:
        return []

    texts = [chunk.get("scoring_text") or chunk["text"] for chunk in chunks]

    model = SentenceTransformer("all-MiniLM-L6-v2")

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    return embeddings
