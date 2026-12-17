from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2") 

def gen_embeddings(chunks):

    texts = [chunk["text"] for chunk in chunks]
    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    return embeddings