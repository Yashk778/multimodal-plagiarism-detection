import chromadb

#persistent chroma client
client=chromadb.PersistentClient(path="outputs/chroma_db")

collection = client.get_or_create_collection(
    ame="peer_submissions",
    metadata={"hnsw:space": "cosine"} #if rqrd to compare 2 vectors use cosine similarity
)

def store_embeddings(chunks,embeddings):
    collection.add(
        ids = [chunk["chunk_id"] for chunk in chunks],
        embeddings= embeddings.tolist(),
        documents=[chunk["text"] for chunk in chunks],
        metadata=[chunk["metadata"] for chunk in chunks]
    )

    print("Total indexed chunks:", collection.count())