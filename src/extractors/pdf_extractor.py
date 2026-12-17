from pathlib import Path
import pymupdf as fitz


def extract_pdf(filepath):
    filepath = Path(filepath)
    records = []
    errors = []
    warnings = []                                          # NEW: non-fatal issues

    try:
        with fitz.open(filepath) as document:
            if document.page_count == 0:
                return {"records": [], "errors": ["PDF has no pages"],
                        "warnings": [], "status": "failed"}

            for page_number, page in enumerate(document, start=1):
                try:
                    text = page.get_text("text").strip()

                    if not text:
                        warnings.append(f"Page {page_number}: no extractable text")
                        continue                        

                    records.append({
                        "text": text,
                        "metadata": {
                            "source_file": filepath.name,
                            "doc_id": filepath.stem,
                            "file_type": "pdf",
                            "page_number": page_number,
                            "start_time": None,
                            "end_time": None,
                            "content_type": "page_text",   # FIX: was the Page object
                            "item_index": None
                        }
                    })

                except Exception as e:
                    errors.append(f"Page {page_number}: {e}")

    except Exception as e:
        errors.append(f"Could not read PDF: {e}")          #covers zero-byte and corrupt files

    if not records and not errors:                     
        warnings.append("No text could be extracted from this PDF")

   
    if not errors and not warnings:
        status = "ok"
    elif errors and not records:
        status = "failed"
    else:
        status = "warning"

    return {
        "records": records,
        "errors": errors,
        "warnings": warnings,
        "status": status
    }