import json
from pathlib import Path
from difflib import SequenceMatcher


def get_chunk_text(chunk):
    #using same text used for similarity scoring
    return chunk.get("scoring_text", chunk.get("text", ""))


def format_timestamp(seconds):
    if seconds is None:
        return None

    seconds = int(float(seconds))
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining_seconds = seconds % 60

    return f"{hours:02d}:{minutes:02d}:{remaining_seconds:02d}"


def get_chunk_location(chunk):
    metadata = chunk.get("metadata", {})
    file_type = metadata.get("file_type")

    if file_type == "pdf":
        return {
            "page_number": metadata.get("page_number")
        }
    elif file_type == "docx":
        start = metadata.get("item_index_start")
        end = metadata.get("item_index_end")

        if start is None and end is None:
            return {}

        if start == end or end is None:
            return {
                "paragraphs": f"paragraph {start}"
            }

        return {
            "paragraphs": f"paragraphs {start} to {end}"
        }
    elif file_type == "mp4":
        start = format_timestamp(metadata.get("start_time"))
        end = format_timestamp(metadata.get("end_time"))

        if start and end:
            return {
                "timestamp": f"{start} - {end}"
            }

        return {}

    return {}


def create_match_evidence(query_chunk, source_chunk, match, match_category):
    query_metadata = query_chunk.get("metadata", {})
    source_metadata = source_chunk.get("metadata", {})

    query_type = query_metadata.get("file_type")
    source_type = source_metadata.get("file_type")

    is_multimodal = (
        (query_type == "mp4" and source_type in ["pdf", "docx"])
        or
        (source_type == "mp4" and query_type in ["pdf", "docx"])
    )

    query_location = get_chunk_location(query_chunk)
    source_location = get_chunk_location(source_chunk)

    location = {}

    if query_type == "pdf":
        location["query_page"] = query_location.get("page_number")
    elif query_type == "docx":
        location["query_paragraphs"] = query_location.get("paragraphs")
    elif query_type == "mp4":
        location["query_timestamp"] = query_location.get("timestamp")

    if source_type == "pdf":
        location["matched_page"] = source_location.get("page_number")
    elif source_type == "docx":
        location["matched_paragraphs"] = source_location.get("paragraphs")
    elif source_type == "mp4":
        location["matched_timestamp"] = source_location.get("timestamp")

    return {
        "query_chunk_id": query_chunk.get("chunk_id"),
        "matched_chunk_id": source_chunk.get("chunk_id"),
        "matched_file": source_metadata.get("source_file"),
        "similarity_score": round(match.get("cosine_similarity", 0), 4),
        "query_passage": get_chunk_text(query_chunk),
        "matched_passage": get_chunk_text(source_chunk),
        "location": location,
        "similarity_scores": {
            "cosine_similarity": round(match.get("cosine_similarity", 0), 4),
            "trigram_jaccard": round(match.get("trigram_jaccard", 0), 4),
            "trigram_containment": round(match.get("trigram_containment") or 0, 4)
        },
        "match_type": match.get("match_type"),
        "match_tier": match.get("match_tier"),
        "match_category": match_category,
        "is_multimodal": is_multimodal
    }


def get_ai_probability(ai_result):
    if ai_result is None:
        return None

    if isinstance(ai_result, (int, float)):
        return float(ai_result)

    if isinstance(ai_result, dict):
        for key in (
            "ai_generated_probability",
            "highest_window_probability",
            "ai_probability"
        ):
            value = ai_result.get(key)

            if isinstance(value, (int, float)):
                return float(value)

        scores = ai_result.get("scores")

        if isinstance(scores, dict):
            value = scores.get("ai_generated_probability")

            if isinstance(value, (int, float)):
                return float(value)

    return None


def get_best_sentence_pair(query_passage, matched_passage):
    query_sentences = [
        sentence.strip()
        for sentence in query_passage.replace("!", ".").replace("?", ".").split(".")
        if sentence.strip()
    ]
    matched_sentences = [
        sentence.strip()
        for sentence in matched_passage.replace("!", ".").replace("?", ".").split(".")
        if sentence.strip()
    ]

    if not query_sentences or not matched_sentences:
        return None

    best_pair = None
    best_score = 0

    for query_sentence in query_sentences:
        for matched_sentence in matched_sentences:
            score = SequenceMatcher(
                None,
                query_sentence.lower(),
                matched_sentence.lower()
            ).ratio()

            if score > best_score:
                best_score = score
                best_pair = (query_sentence, matched_sentence)

    if best_pair and best_score >= 0.30:
        return best_pair

    return None


def format_match_location(location):
    parts = []

    for key, value in location.items():
        if value is None:
            continue

        if key == "query_page":
            parts.append(f"Query page: {value}")
        elif key == "matched_page":
            parts.append(f"Matched page: {value}")
        elif key == "query_paragraphs":
            parts.append(f"Query location: {value}")
        elif key == "matched_paragraphs":
            parts.append(f"Matched location: {value}")
        elif key == "query_timestamp":
            parts.append(f"Query timestamp: {value}")
        elif key == "matched_timestamp":
            parts.append(f"Matched timestamp: {value}")

    return "; ".join(parts) if parts else "Location unavailable"


def write_match_section(file, title, matches, empty_message):
    file.write(f"## {title}\n\n")

    sorted_matches = sorted(
        matches,
        key=lambda match: match.get("similarity_score", 0),
        reverse=True
    )[:10]

    if not sorted_matches:
        file.write(f"{empty_message}\n\n")
        return

    for index, match in enumerate(sorted_matches, start=1):
        file.write(f"### Match {index}\n\n")
        file.write(f"- Matching file: {match.get('matched_file')}\n")
        file.write(f"- Query chunk ID: {match.get('query_chunk_id', 'Unavailable')}\n")
        file.write(f"- Matched chunk ID: {match.get('matched_chunk_id', 'Unavailable')}\n")
        file.write(f"- Similarity: {match.get('similarity_score', 0):.4f}\n")
        file.write(f"- Match type: {match.get('match_type')}\n")
        file.write(f"- Match tier: {match.get('match_tier')}\n")
        file.write(
            f"- Trigram Jaccard: "
            f"{match.get('similarity_scores', {}).get('trigram_jaccard', 0)}\n"
        )
        file.write(
            f"- Trigram containment: "
            f"{match.get('similarity_scores', {}).get('trigram_containment', 0)}\n"
        )
        file.write(
            f"- Location: {format_match_location(match.get('location', {}))}\n\n"
        )

        sentence_pair = get_best_sentence_pair(
            match.get("query_passage", ""),
            match.get("matched_passage", "")
        )

        if sentence_pair:
            file.write("**Closest sentence pair:**\n\n")
            file.write(f"> Query: {sentence_pair[0]}\n\n")
            file.write(f"> Match: {sentence_pair[1]}\n\n")

        file.write("**Query passage:**\n\n")
        file.write(f"> {match.get('query_passage', '')}\n\n")
        file.write("**Matched passage:**\n\n")
        file.write(f"> {match.get('matched_passage', '')}\n\n")


def create_document_reports(
        submission_chunks,
        peer_matches,
        external_matches,
        peer_scores=None,
        external_scores=None,
        output_dir="outputs/reports",
        ai_scores=None,
        document_files=None,
        document_warnings=None,
        template_counts=None):

    from src.scoring.scorer import combine_document_scores

    reports = {}
    peer_scores = peer_scores or {}
    external_scores = external_scores or {}
    ai_scores = ai_scores or {}
    document_warnings = document_warnings or {}
    template_counts = template_counts or {}

    #create empty report for every submission doc
    for chunk in submission_chunks:
        metadata = chunk["metadata"]
        doc_id = metadata["doc_id"]

        if doc_id not in reports:
            reports[doc_id] = {
                "document_id": metadata.get("source_file"),
                "doc_id": doc_id,
                "status": "scored",
                "total_integrity_risk": "LOW",
                "scores": {
                    "peer_similarity_percentage": 0.0,
                    "external_similarity_percentage": 0.0,
                    "ai_generated_probability": None
                },
                "peer_matches": [],
                "multimodal_matches": [],
                "external_matches": [],
                "explanations": [],
                "template_sentences_excluded": template_counts.get(
                    doc_id, 0
                )
            }

    #add reports for documents that did not produce chunks
    if document_files:
        for document in document_files:
            document_path = Path(document)
            doc_id = document_path.stem

            if doc_id not in reports:
                reports[doc_id] = {
                    "document_id": document_path.name,
                    "doc_id": doc_id,
                    "status": "not_scored",
                    "total_integrity_risk": "NOT_SCORED",
                    "scores": {
                        "peer_similarity_percentage": None,
                        "external_similarity_percentage": None,
                        "ai_generated_probability": None
                    },
                    "peer_matches": [],
                    "multimodal_matches": [],
                    "external_matches": [],
                    "explanations": [],
                    "template_sentences_excluded": template_counts.get(
                        doc_id, 0
                    ),
                    "warning": document_warnings.get(
                        doc_id, "No usable chunks were produced."
                    )
                }

    #add peer matches to both docs
    for match in peer_matches:
        chunk1 = match["source_chunk"]
        chunk2 = match["matched_chunk"]

        doc1 = chunk1["metadata"]["doc_id"]
        doc2 = chunk2["metadata"]["doc_id"]

        #first direction
        evidence1 = create_match_evidence(
            chunk1, chunk2, match, "peer"
        )
        target1 = (
            "multimodal_matches"
            if evidence1["is_multimodal"] else "peer_matches"
        )
        reports[doc1][target1].append(evidence1)

        #reverse direction for the matching document
        evidence2 = create_match_evidence(
            chunk2, chunk1, match, "peer"
        )
        target2 = (
            "multimodal_matches"
            if evidence2["is_multimodal"] else "peer_matches"
        )
        reports[doc2][target2].append(evidence2)

    #add external matches to submission document reports
    for match in external_matches:
        query_chunk = match["source_chunk"]
        kb_chunk = match["matched_chunk"]

        doc_id = query_chunk["metadata"]["doc_id"]

        evidence = create_match_evidence(
            query_chunk, kb_chunk, match, "external"
        )
        reports[doc_id]["external_matches"].append(evidence)

    #add document level scores
    for doc_id, score in peer_scores.items():
        if doc_id in reports:
            reports[doc_id]["scores"]["peer_similarity_percentage"] = (
                score.get("peer_similarity_percentage")
            )

    for doc_id, score in external_scores.items():
        if doc_id in reports:
            reports[doc_id]["scores"]["external_similarity_percentage"] = (
                score.get("external_similarity_percentage")
            )

    
    #add AI scores and combine document scores
    for doc_id, report in reports.items():
        ai_probability = get_ai_probability(ai_scores.get(doc_id))

        report["scores"]["ai_generated_probability"] = ai_probability

        scorable_chunks = sum(
            1 for chunk in submission_chunks
            if chunk["metadata"]["doc_id"] == doc_id
            and chunk.get("scoring_text", chunk.get("text", "")).strip()
        )

        warning = document_warnings.get(doc_id) or report.get("warning")

        if warning and report["status"] != "not_scored":
            report["status"] = "warning"
            report["warning"] = warning

        status = (
            "failed" if report["status"] == "not_scored"
            else "warning" if warning
            else "ok"
        )

        combined_scores = combine_document_scores(
            peer_similarity_percentage=report["scores"]["peer_similarity_percentage"],
            external_similarity_percentage=report["scores"]["external_similarity_percentage"],
            ai_generated_probability=ai_probability,
            status=status,
            warning=warning,
            peer_matches=(
                report["peer_matches"] + report["multimodal_matches"]
            ),
            external_matches=report["external_matches"],
            template_sentences_excluded=report["template_sentences_excluded"],
            scorable_chunks=scorable_chunks
        )

        report["total_integrity_risk"] = combined_scores["total_integrity_risk"]
        report["scores"] = combined_scores["scores"]
        report["explanations"] = combined_scores["explanations"]
     
    #gen json and markdown reports
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    for doc_id, report in reports.items():
        document_folder = output_path / doc_id
        document_folder.mkdir(parents=True, exist_ok=True)

        #json report
        json_path = document_folder / "report.json"

        with open(json_path, "w", encoding="utf-8") as file:
            json.dump(report, file, indent=4, ensure_ascii=False)

        # Markdown report
        md_path = document_folder / "report.md"

        with open(md_path, "w", encoding="utf-8") as file:
            file.write(
                f"# Plagiarism Report: {report.get('document_id', doc_id)}\n\n"
            )
            file.write(
                f"**Integrity risk:** {report['total_integrity_risk']}\n\n"
            )

            file.write("## Explanations\n\n")

            if isinstance(report["explanations"], str):
                if report["explanations"]:
                    file.write(f"- {report['explanations']}\n")
                else:
                    file.write("- No explanation available.\n")
            elif report["explanations"]:
                for explanation in report["explanations"]:
                    file.write(f"- {explanation}\n")
            else:
                file.write("- No explanation available.\n")
               

            file.write("\n## Similarity Scores\n\n")
            file.write(
                f"- Peer similarity: "
                f"{report['scores'].get('peer_similarity_percentage')}\n"
            )
            file.write(
                f"- External similarity: "
                f"{report['scores'].get('external_similarity_percentage')}\n"
            )

            ai_score = report["scores"].get("ai_generated_probability")

            if isinstance(ai_score, dict):
                file.write(
                    f"- AI-generated probability: {ai_score.get('value')}\n"
                )
                file.write(f"- AI score note: {ai_score.get('note')}\n\n")
            else:
                file.write(
                    f"- AI-generated probability: {ai_score}\n"
                )

                ai_note = report["scores"].get("ai_score_note")
                if ai_note:
                    file.write(f"- AI score note: {ai_note}\n\n")
                else:
                    file.write("\n")

            write_match_section(
                file,
                "Peer Matches",
                report["peer_matches"],
                "No peer matches detected."
            )
            write_match_section(
                file,
                "Multimodal Matches",
                report["multimodal_matches"],
                "No multimodal matches detected."
            )
            write_match_section(
                file,
                "External Matches",
                report["external_matches"],
                "No external matches detected."
            )
    print("\nREPORT GENERATION")
    print("Documents reported:", len(reports))
    print("Report location:", output_path)

    return reports
