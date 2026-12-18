
import numpy as np

from src.detection.peer_detector import trigram_jaccard, trigram_containment
from src.detection.config import (
    STRONG_THRESHOLD,
    CORROBORATED_THRESHOLD,
    TRIGRAM_THRESHOLD,
    VERBATIM_THRESHOLD,
    NEAR_VERBATIM_THRESHOLD
)


def comapare_extrnl_chunks(submission_chunks,submission_embeddings,kb_chunks,kb_embeddings):
    matches = []

    #verify chunk and embedding alignment
    assert len(submission_chunks) == len(submission_embeddings),(
        "Mismtach between submission chunk and embeddings"
    )

    assert len(kb_chunks) == len(kb_embeddings),(
            "Mismtach between kb chunk and embeddings"
        )

    #handle empty KB
    if not kb_chunks:
        print("Warning: No external reference KB chunks available")
        return matches

    for i , submission_chunk in enumerate(submission_chunks):
        best_cosine = -1
        best_index = None

        #find best matching kb chunk
        for j ,kb_chunk in enumerate(kb_chunks):
            cosine = float(
                np.dot(submission_embeddings[i],kb_embeddings[j])
            )

            if cosine > best_cosine:
                best_cosine=cosine
                best_index= j

        if best_index is None:
            continue

        matched_kb_chunk = kb_chunks[best_index]

        #calc trigram similarity for the best match
        trigram_score= trigram_jaccard(
            submission_chunk["scoring_text"], # FIXED: exclude template text
            matched_kb_chunk["text"]
        )

        #calculate containment to handle different chunk lengths
        containment_score = trigram_containment(
            submission_chunk["scoring_text"],
            matched_kb_chunk["text"]
        )

        #apply the 2 tier match rule

        if best_cosine >= STRONG_THRESHOLD: # FIXED: shared threshold
            match_tier= "strong"

        elif best_cosine >= CORROBORATED_THRESHOLD and trigram_score >= TRIGRAM_THRESHOLD: # FIXED
            match_tier= "corroborated"

        else:
            continue

        #classify match type separately from match tier
        if containment_score >= VERBATIM_THRESHOLD:
            match_type = "verbatim"
        elif containment_score >= NEAR_VERBATIM_THRESHOLD:
            match_type = "near_verbatim"
        else:
            match_type = "paraphrase"

        matches.append({
            "source_chunk":submission_chunk,
            "matched_chunk":matched_kb_chunk,
            "cosine_similarity":best_cosine,
            "trigram_jaccard":trigram_score,
            "trigram_containment":containment_score, # FIXED
            "match_tier":match_tier, # FIXED
            "match_type":match_type # FIXED
        })

    return matches #outside the loop


def calc_external_scores(submission_chunks,matches):
    document_scores ={}

    for chunk in submission_chunks:
        doc_id = chunk["metadata"]["doc_id"]

        if doc_id not in document_scores:
            document_scores[doc_id] = {
                "total_chunks":0,
                "matched_chunks":0
            }

        document_scores[doc_id]["total_chunks"] += 1

    #count matched chunks per doc
    matched_doc_chunks= {}

    for match in matches:
        doc_id = match["source_chunk"]["metadata"]["doc_id"]
        chunk_id = match["source_chunk"]["chunk_id"]

        if doc_id not in matched_doc_chunks:
            matched_doc_chunks[doc_id] = set()

        matched_doc_chunks[doc_id].add(chunk_id)

    for doc_id ,chunk_ids in matched_doc_chunks.items():
        document_scores[doc_id]["matched_chunks"] = len(chunk_ids)

    #calc external similarity percentage
    for doc_id,score in document_scores.items():
        total = score["total_chunks"]
        matched = score["matched_chunks"]

        score["external_similarity_percentage"] = (
            matched / total * 100 if total else 0
        )

    return document_scores # FIXED: outside the loop
