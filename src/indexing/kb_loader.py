from pathlib import Path
from src.preprocessor.chunker import chunk_txt
from src.indexing.embedder import gen_embeddings

def load_kb(kb_folder="reference_kb"):
    kb_chunks = []

    #load all txt files 
    for filepath in Path(kb_folder).glob("*.txt"):
        with open(filepath,"r",encoding="utf-8") as file:
            text = file.read()

        #create records in the  existing chunker format 
        records = [{
            "text":text,
            "metadata":{
                "doc_id":filepath.stem,
                "source_file":filepath.name,
                "file_type":"txt"

            }
        }]

        #chunk kb article using 150 words 
        chunks = chunk_txt(
            records,
            target_words=150,
            overlap=1
        )

        kb_chunks.extend(chunks)

    return kb_chunks

def embed_kb(kb_chunks):

    kb_embeddings= gen_embeddings(kb_chunks)

    return kb_embeddings

