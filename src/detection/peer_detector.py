
import numpy as np 

def get_trigram(text):
    #converts passage to group of 3 conecutive words
    words = text.lower().split()

    trigrams= {
        tuple(words[i:i+3])
        for i in range(len(words) - 2)

    }

    return trigrams

def trigram_jaccard(text1,text2):
    trigrams1=get_trigram(text1)
    trigrams2=get_trigram(text2)

    if not trigrams1 or not trigrams2:
        return 0.0

    intersection= trigrams1.intersection(trigrams2)
    union = trigrams1.union(trigrams2)

    return len(intersection) / len(union)


#measure how much of the smaller passage is contained in the larger passage
def trigram_containment(text1, text2):
    trigrams1 = get_trigram(text1)
    trigrams2 = get_trigram(text2)

    if not trigrams1 or not trigrams2:
        return 0.0

    intersection = trigrams1.intersection(trigrams2)
    smaller_count = min(len(trigrams1), len(trigrams2))

    return len(intersection) / smaller_count


def cosine_similarity(embedding1,embedding2):
    return float(np.dot(embedding1,embedding2)) #since we normalized our embeddings earlier both vector magnitudes equal 1


def compare_chunks(chunks, embeddings, threshold=0.80):
    matches = []

    for i, chunk1 in enumerate(chunks):

        # FIXED: Skip chunks with fewer than 10 words
        if len(chunk1["scoring_text"].split()) < 10:
            continue

        for j in range(i + 1, len(chunks)):
            chunk2 = chunks[j]

            # Skip chunks from the same document
            if chunk1["metadata"]["doc_id"] == chunk2["metadata"]["doc_id"]:
                continue

            #skip short chunks
            if len(chunk2["scoring_text"].split()) < 10:
                continue

            cosine_score = cosine_similarity(
                embeddings[i],
                embeddings[j]
            )

            if cosine_score >= 0.70:
                trigram_score = trigram_jaccard(
                    chunk1["scoring_text"],
                    chunk2["scoring_text"]
                )

                trigram_containment_score = trigram_containment(
                    chunk1["scoring_text"],
                    chunk2["scoring_text"]
                )

                if cosine_score >= threshold or trigram_score >= 0.10:

                    #use containment to identify copied passages inside longer chunks
                    if trigram_containment_score >= 0.80:
                        match_type = "verbatim"
                    elif trigram_containment_score >= 0.40:
                        match_type = "near_verbatim"
                    else:
                        match_type = "paraphrase"

                    matches.append({
                        "source_chunk": chunk1,
                        "matched_chunk": chunk2,
                        "cosine_similarity": cosine_score,
                        "trigram_jaccard": trigram_score,
                        "trigram_containment": trigram_containment_score,
                        "match_type": match_type,
                        "match_tier": "strong" if cosine_score >= threshold else "corroborated"
                    })
    return matches


def calc_peer_scores(chunks, matches):
    document_scores = {}

    #group eligible chunks by document
    for chunk in chunks:
            #group eligible chunks by document

        if len(chunk["scoring_text"].split()) < 10:
            continue

        doc_id = chunk["metadata"]["doc_id"]

        if doc_id not in document_scores:
            document_scores[doc_id] = {
                "total_chunks": 0,
                "matched_chunks": set()
            }

        document_scores[doc_id]["total_chunks"] += 1

    #track chunks having at least one peer match
    pair_scores = {}

    for match in matches:
        source_chunk = match["source_chunk"]
        matched_chunk = match["matched_chunk"]

        source_doc = source_chunk["metadata"]["doc_id"]
        matched_doc = matched_chunk["metadata"]["doc_id"]

        document_scores[source_doc]["matched_chunks"].add(
            source_chunk["chunk_id"]
        )
        document_scores[matched_doc]["matched_chunks"].add(
            matched_chunk["chunk_id"]
        )

        #group matches by document pair
        pair = tuple(sorted([source_doc, matched_doc]))

        if pair not in pair_scores:
            pair_scores[pair] = {
                "match_count": 0,
                "match_types": [],
                "cosine_scores": [],
                "trigram_scores": [],
                "containment_scores": []
            }

        pair_scores[pair]["match_count"] += 1
        pair_scores[pair]["match_types"].append(match["match_type"])
        pair_scores[pair]["cosine_scores"].append(match["cosine_similarity"])
        pair_scores[pair]["trigram_scores"].append(match["trigram_jaccard"])
        pair_scores[pair]["containment_scores"].append(match["trigram_containment"])

    results = {}

    for doc_id, data in document_scores.items():
        total = data["total_chunks"]
        matched = len(data["matched_chunks"])

        percentage = (matched / total) * 100 if total else 0

        results[doc_id] = {
            "peer_similarity_percentage": round(percentage, 2),
            "total_chunks": total,
            "matched_chunks": matched
        }

    #return pair-level summaries alongside document scores
    pair_results = {}

    for pair, data in pair_scores.items():
        pair_results[f"{pair[0]} <-> {pair[1]}"] = {
            "match_count": data["match_count"],
            "match_types": data["match_types"],
            "average_cosine": round(
                sum(data["cosine_scores"]) / len(data["cosine_scores"]), 4
            ),
            "average_trigram": round(
                sum(data["trigram_scores"]) / len(data["trigram_scores"]), 4
            ),
            "average_containment": round(
                sum(data["containment_scores"]) / len(data["containment_scores"]), 4
            )
        }

    return results, pair_results
