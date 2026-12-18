def combine_document_scores(
        peer_similarity_percentage,
        external_similarity_percentage,
        ai_generated_probability,
        status,
        warning=None,
        peer_matches=None,
        external_matches=None,
        template_sentences_excluded=0,
        scorable_chunks=None):

    peer_matches = peer_matches or []
    external_matches = external_matches or []

    #ai score stays a plain number to match the report format; the note sits beside it
    scores = {
        "peer_similarity_percentage": peer_similarity_percentage,
        "external_similarity_percentage": external_similarity_percentage,
        "ai_generated_probability": ai_generated_probability,
        "ai_score_note": "raw classifier score, experimental; not used in the risk level"
    }

    #handle documents that could not be scored
    if status == "failed" or scorable_chunks == 0:
        return {
            "total_integrity_risk": "NOT_SCORED",
            "scores": scores,
            "explanations": (
                warning or "Document could not be scored because no usable chunks were produced."
            )
        }

    #apply risk thresholds using peer and external similarity
    peer_score = peer_similarity_percentage or 0
    external_score = external_similarity_percentage or 0

    if peer_score >= 50 or external_score >= 50:
        risk = "HIGH"
    elif peer_score >= 25 or external_score >= 25:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    #build explanations
    explanations = []

    #say why the risk level was chosen
    explanations.append(
        f"Risk is {risk}: peer {peer_score:.2f}%, external {external_score:.2f}% "
        "(HIGH at 50% or more, MEDIUM at 25% or more)."
    )

    if peer_similarity_percentage is not None:
        if peer_matches:
            matched_files = sorted(set(
                match.get("matched_file", "Unknown")
                for match in peer_matches
            ))

            explanations.append(
                f"Peer similarity is {peer_similarity_percentage:.2f}%. "
                f"Matching files: {', '.join(matched_files)}. "
                "Peer similarity is symmetric; direction of copying cannot be determined."
            )
        else:
            explanations.append(
                f"Peer similarity is {peer_similarity_percentage:.2f}%."
            )

    if external_similarity_percentage is not None:
        if external_matches:
            #name the reference files so a reviewer can check them
            reference_files = sorted(set(
                match.get("matched_file", "Unknown")
                for match in external_matches
            ))

            explanations.append(
                f"External similarity is {external_similarity_percentage:.2f}%. "
                f"Matching reference files: {', '.join(reference_files)}."
            )
        else:
            explanations.append(
                f"External similarity is {external_similarity_percentage:.2f}% "
                f"across the reference database."
            )

    if ai_generated_probability is not None:
        explanations.append(
            "AI probability is a raw classifier score and is experimental; "
            "it is not used in the risk level."
        )

    if template_sentences_excluded > 0:
        explanations.append(
            f"{template_sentences_excluded} template sentences excluded."
        )

    if status == "warning" and warning:
        explanations.append(f"Extractor warning: {warning}")

    return {
        "total_integrity_risk": risk,
        "scores": scores,
        #one string, as in the report format
        "explanations": " ".join(explanations)
    }