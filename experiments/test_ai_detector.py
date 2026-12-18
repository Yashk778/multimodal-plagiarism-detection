
import json
from collections import defaultdict

from src.detection.ai_detector import (
    prepare_document_text,
    detect_ai_content
)

from src.detection.template_detector import detect_template_sentences

with open("outputs/chunks.json", "r", encoding="utf-8") as file:
    chunks = json.load(file)

chunks = detect_template_sentences(chunks)

documents = defaultdict(list)

for chunk in chunks:
    doc_id = chunk["metadata"]["doc_id"]
    documents[doc_id].append(chunk)

print("Document | Average AI % | Highest window AI % | Windows")

for doc_id, doc_chunks in documents.items():

    document_text = prepare_document_text(doc_chunks)
    result = detect_ai_content(document_text)

    print(
        f"{doc_id} | "
        f"{result['ai_generated_probability']:.2f}% | "
        f"{result['highest_window_probability']:.2f}% | "
        f"{len(result['window_details'])}"
)
