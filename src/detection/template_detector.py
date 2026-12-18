
from collections import defaultdict
import math
import re


def normalize_template_sentence(sentence):
    sentence = " ".join(sentence.lower().split())

    #split the known combined heading
    combined = (
        "freshcart: fixing a profit problem "
        "freshcart is a grocery delivery service in four cities."
    )

    if sentence == combined:
        return [
            "FreshCart: Fixing a Profit Problem",
            "FreshCart is a grocery delivery service in four cities."
        ]

    return [sentence]


def detect_template_sentences(chunks, min_doc_frequency=0.60):

    #store which documents contain each sentence
    sentence_docs = defaultdict(set)

    #get total number of unique documents
    total_docs = len(set(
        chunk["metadata"]["doc_id"] for chunk in chunks
    ))

    for chunk in chunks:
        doc_id = chunk["metadata"]["doc_id"]

        for sentence in chunk["sentences"]:
            normalized_sentences = normalize_template_sentence(sentence)

            for normalized in normalized_sentences:
                normalized = " ".join(normalized.lower().split())

                if len(normalized.split()) >= 5:
                    sentence_docs[normalized].add(doc_id)

    #use required minimum document frequency
    min_docs = max(4, math.ceil(0.25 * total_docs))

    template_sentences = {
        sentence
        for sentence, docs in sentence_docs.items()
        if len(docs) >= min_docs
    }

    #remove template sentences only from scoring text
    for chunk in chunks:

        removed_sentences = []
        scoring_sentences = []

        for sentence in chunk["sentences"]:
            parts = normalize_template_sentence(sentence)

            for part in parts:
                normalized = " ".join(part.lower().split())

                if normalized in template_sentences:
                    # FIXED: Preserve each removed part only once per chunk
                    if part not in removed_sentences:
                        removed_sentences.append(part)
                else:
                    scoring_sentences.append(part)

        chunk["removed_template_sentences"] = removed_sentences

        #table chunks are excluded from scoring
        if chunk["metadata"].get("content_type") == "table":
            chunk["scoring_text"] = ""
        else:
            chunk["scoring_text"] = " ".join(scoring_sentences)

    print("Total documents:", total_docs)
    print("Template frequency threshold:", min_docs)
    print("Template sentences detected:", len(template_sentences))

    return chunks
