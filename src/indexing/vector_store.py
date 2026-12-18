
import chromadb

#persistent Chroma client
client = chromadb.PersistentClient(path="outputs/chroma_db")


def store_embeddings(chunks, embeddings):

    #delete the previous collection to prevent stale records
    try:
        client.delete_collection(name="peer_submissions")
    except Exception:
        pass

    #create a fresh collection for this run
    collection = client.create_collection(
        name="peer_submissions",
        metadata={"hnsw:space": "cosine"}
    )

    if len(chunks) == 0:
        print("No chunks to index.")
        return

    metadatas = [
        {
            key: value
            for key, value in chunk["metadata"].items()
            if value is not None
        }
        for chunk in chunks
    ]

    collection.add(
        ids=[chunk["chunk_id"] for chunk in chunks],
        embeddings=embeddings.tolist(),
        documents=[chunk["text"] for chunk in chunks],
        metadatas=metadatas
    )

    print("Total indexed chunks:", collection.count())
