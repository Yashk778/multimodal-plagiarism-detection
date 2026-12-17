from pathlib import Path
from docx import Document
from docx.table import Table                               


def extract_docx(filepath):
    filepath = Path(filepath)
    records = []
    headers_footers = []
    errors = []
    warnings = []                                           

    try:
        document = Document(filepath)

        # Extracting paragraphs and tables from the document body
        for index, item in enumerate(document.iter_inner_content(), start=1):

            if isinstance(item, Table):                   
                text = "\n".join(                           # joins all rows using newline
                    "|".join(cell.text.strip() for cell in row.cells)
                    for row in item.rows
                )
                content_type = "table"
            else:
                text = item.text.strip()
                content_type = "paragraph"

            if text:
                records.append({
                    "text": text,
                    "metadata": {
                        "source_file": filepath.name,
                        "doc_id": filepath.stem,
                        "file_type": "docx",
                        "page_number": None,
                        "start_time": None,
                        "end_time": None,
                        "content_type": content_type,
                        "item_index": index
                    }
                })

        # Extract headers and footers (kept separate from the body text)
        for section_index, section in enumerate(document.sections, start=1):
            for part_name, part in [("header", section.header),
                                    ("footer", section.footer)]:
                for paragraph in part.paragraphs:
                    text = paragraph.text.strip()
                    if text:
                        headers_footers.append({
                            "text": text,
                            "metadata": {
                                "source_file": filepath.name,
                                "doc_id": filepath.stem,
                                "file_type": "docx",
                                "content_type": part_name,
                                "section_index": section_index
                            }
                        })

    except Exception as e:
        errors.append(f"Could not read DOCX: {e}")          

    if not records and not errors:                          
        warnings.append("DOCX contains no body text")

    # NEW: one status so the pipeline and the report can tell outcomes apart
    if not errors and not warnings:
        status = "ok"
    elif errors and not records:
        status = "failed"
    else:
        status = "warning"

    return {
        "records": records,
        "headers_footers": headers_footers,
        "errors": errors,
        "warnings": warnings,
        "status": status
    }