
from pathlib import Path
import json 
from src.extractors.pdf_extractor import extract_pdf
from src.extractors.docx_extractor import extract_docx
from src.extractors.vid_extractor import extract_video

from src.preprocessor.cleaner import clean_records

from src.preprocessor.chunker import chunk_records

def main(input_dir="sample_submissions", output_dir="outputs"):

    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    supported_types = [".pdf", ".docx", ".mp4"]

    input_files = sorted(
        p for p in input_dir.iterdir()
        if p.is_file() and p.suffix.lower() in supported_types
    )

    #check duplicates

    stems = [p.stem.lower() for p in input_files]
    duplicates={s for s in stems if stems.count(s)>1}

    if duplicates:
        raise ValueError(f"Duplicate file stem found:{duplicates}")

    all_chunks = []
    document_warnings = {}

    #Extarction ,cleaning,chunking

    for filepath in input_files:
        print(f"\nProcessing: {filepath.name}")

        doc_id = filepath.stem
        file_type = filepath.suffix.lower().replace(".", "")

        #call appropriate extractor

        if file_type == 'pdf':
            result = extract_pdf(filepath)

        elif file_type == 'docx':
            result = extract_docx(filepath)

        elif file_type == 'mp4':
            result = extract_video(filepath)

        #Display extraction erros and warnings

        messages = result.get("errors", []) + result.get("warnings", [])
        if messages:
            document_warnings[doc_id] = "; ".join(str(item) for item in messages)

        for error in result.get("errors",[]):
            print("ERROR: ",error)

        for warning in result.get("warnings",[]):
            print("WARNING:",warning)

        records = result.get("records", [])

        if not records:
            print("No records extartced,skipping file")
            document_warnings.setdefault(
                doc_id, "No usable records were extracted."
            )
            continue

        #assign doc_id to all records
        for record in records:
            record["metadata"]["doc_id"] = doc_id

        # #remove repeated headers and footers  
        # if file_type == 'docx':
        #     headers = result.get("headers_footers",[])

        #     for item in headers:
        #         item["metadata"]["doc_id"]=doc_id
        #     headers = remove_repeated_headers_footers(headers)
        #     print("Unique headers/footers:", len(headers))

        # Clean extracted records
        cleaned_records = clean_records(records)

        #clean extracted records
        chunks = chunk_records(
            cleaned_records,
            file_type=file_type,
            target_words=80,
            overlap=1
        )

        all_chunks.extend(chunks)

        print("Extracted records:", len(records))
        print("Cleaned records:", len(cleaned_records))
        print("Generated chunks:", len(chunks))

    # Save all chunks to JSON
    output_file = output_dir / "chunks.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(all_chunks, file, indent=4, ensure_ascii=False)

    print("\nInput pipeline completed!")
    print("Total chunks:", len(all_chunks))
    print("Saved to:", output_file)

    return all_chunks, input_files, document_warnings


if __name__ == "__main__":
    main()

