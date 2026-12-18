import argparse
from collections import defaultdict
from pathlib import Path

from src.input_layer_runner import main as run_ingestion
from src.detection.template_detector import detect_template_sentences
from src.detection.peer_detector import compare_chunks, calc_peer_scores
from src.detection.external_detector import (
    comapare_extrnl_chunks,
    calc_external_scores
)
from src.detection.ai_detector import (
    prepare_document_text,
    detect_ai_content
)
from src.indexing.embedder import gen_embeddings
from src.indexing.kb_loader import load_kb, embed_kb
from src.indexing.vector_store import store_embeddings
from src.report.reporter import create_document_reports


def run_integrity_check(input_dir, output_dir, kb_dir="reference_kb"):
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    if not input_dir.exists() or not input_dir.is_dir():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    print("\n1. INGESTION")
    submission_chunks, document_files, document_warnings = run_ingestion(
        input_dir=input_dir,
        output_dir=output_dir.parent / "outputs"
    )

    print("\n2. TEMPLATE DETECTION")
    submission_chunks = detect_template_sentences(submission_chunks)

    template_counts = defaultdict(int)
    for chunk in submission_chunks:
        template_counts[chunk["metadata"]["doc_id"]] += len(
            chunk.get("removed_template_sentences", [])
        )

    scoring_chunks = [
        chunk for chunk in submission_chunks
        if chunk.get("scoring_text", "").strip()
    ]

    print("Total extracted chunks:", len(submission_chunks))
    print("Chunks available for scoring:", len(scoring_chunks))

    print("\n3. EMBEDDINGS AND INDEXING")
    submission_embeddings = gen_embeddings(scoring_chunks)

    if len(scoring_chunks) != len(submission_embeddings):
        raise RuntimeError("Mismatch between submission chunks and embeddings.")

    store_embeddings(scoring_chunks, submission_embeddings)

    print("\n4. PEER DETECTION")
    peer_matches = compare_chunks(
        scoring_chunks,
        submission_embeddings,
        threshold=0.80
    )
    peer_scores, pair_results = calc_peer_scores(
        scoring_chunks,
        peer_matches
    )

    print("Peer matches found:", len(peer_matches))
    for doc_id, score in peer_scores.items():
        print(doc_id, score)
    print("\nDocument pair summaries:")
    for pair, summary in pair_results.items():
        print(pair, summary)

    print("\n5. EXTERNAL DETECTION")
    kb_chunks = load_kb(kb_dir)
    kb_embeddings = embed_kb(kb_chunks)

    external_matches = comapare_extrnl_chunks(
        scoring_chunks,
        submission_embeddings,
        kb_chunks,
        kb_embeddings
    )
    external_scores = calc_external_scores(
        scoring_chunks,
        external_matches
    )

    print("Reference KB chunks:", len(kb_chunks))
    print("External matches found:", len(external_matches))

    print("\n6. AI CONTENT DETECTION")
    chunks_by_document = defaultdict(list)
    for chunk in submission_chunks:
        chunks_by_document[chunk["metadata"]["doc_id"]].append(chunk)

    ai_scores = {}
    for doc_id, chunks in chunks_by_document.items():
        document_text = prepare_document_text(chunks)
        ai_scores[doc_id] = detect_ai_content(document_text)
        print(doc_id, ai_scores[doc_id])

    print("\n7. REPORT GENERATION")
    reports = create_document_reports(
        submission_chunks=submission_chunks,
        peer_matches=peer_matches,
        external_matches=external_matches,
        peer_scores=peer_scores,
        external_scores=external_scores,
        output_dir=output_dir,
        ai_scores=ai_scores,
        document_files=document_files,
        document_warnings=document_warnings,
        template_counts=dict(template_counts)
    )

    print("\n PIPELINE COMPLETE")
    print("Documents processed:", len(document_files))
    print("Reports generated:", len(reports))
    print("Reports saved to:", output_dir)

    return {
        "reports": reports,
        "peer_matches": peer_matches,
        "external_matches": external_matches,
        "peer_scores": peer_scores,
        "external_scores": external_scores,
        "pair_results": pair_results,
        "ai_scores": ai_scores
    }


def main():
    parser = argparse.ArgumentParser(
        description="Multimodal plagiarism and integrity detection pipeline."
    )
    parser.add_argument(
        "--input_dir",
        required=True,
        help="Folder containing PDF, DOCX, and MP4 submissions."
    )
    parser.add_argument(
        "--output_dir",
        default="./rep",
        help="Folder where document reports will be saved."
    )
    parser.add_argument(
        "--kb_dir",
        default="./reference_kb",
        help="Folder containing external reference TXT files."
    )

    args = parser.parse_args()

    run_integrity_check(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        kb_dir=args.kb_dir
    )


if __name__ == "__main__":
    main()
