# Multimodal Plagiarism Detection System

A local Python prototype for checking PDF, DOCX, and MP4 submissions for possible plagiarism and content similarity. It compares submissions with one another and with a small local reference collection, then generates explainability reports with matching passages and source locations.

## Features

- Ingests PDF, DOCX, and MP4 files.
- Extracts document text and transcribes video audio locally.
- Cleans and chunks text while retaining source metadata.
- Detects and excludes boilerplate/template text from peer scoring.
- Uses sentence embeddings and lexical similarity to identify possible matches.
- Excludes self-matches: chunks from the same document are not compared with one another. Identical passages across different documents can still be detected.
- Checks peer submissions and the local external-reference collection.
- Includes experimental AI-generated-content analysis.
- Produces reports with matched passages, chunk IDs, similarity scores, and page numbers or video timestamps.
- Handles degraded inputs that cannot be scored.

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python |
| PDF extraction | PyMuPDF |
| DOCX extraction | python-docx |
| Video/audio | FFmpeg, Faster-Whisper |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2`) |
| Vector database | ChromaDB |
| Similarity | Cosine similarity, word-trigram Jaccard, trigram containment |
| AI detection experiments | Locally downloaded Hugging Face models; perplexity/burstiness |
| Reports | JSON |

The transcription, embedding, and AI-detection models used in the local experiments run locally. Local inference does not require a Hugging Face API token or a Whisper API key.

## Project Structure

```text
Unstop_assignment/
├── experiments/                 # Standalone AI-detector experiments
├── outputs/                     # Additional generated/working outputs
├── reference_kb/
│   ├── last_mile_transportation.txt
│   └── vertical_integration.txt
├── rep/                          # Generated per-submission reports
│   ├── ai_gen_doc/
│   ├── empty/
│   ├── exact_copy/
│   ├── external_copy/
│   ├── filler_loyalty/
│   ├── filler_pricing/
│   ├── filler_subscription/
│   ├── messy_format/
│   ├── original2/
│   ├── paraphrase/
│   ├── silent/
│   ├── source/
│   ├── video_original/
│   └── video_reads_source/
├── sample_submissions/           # Input dataset and ground-truth manifest
├── src/
│   ├── detection/
│   │   ├── ai_detector.py
│   │   ├── config.py
│   │   ├── external_detector.py
│   │   ├── peer_detector.py
│   │   └── template_detector.py
│   ├── extractors/
│   │   ├── pdf_extractor.py
│   │   ├── docx_extractor.py
│   │   └── vid_extractor.py
│   ├── indexing/
│   ├── preprocessor/
│   ├── report/
│   │   └── reporter.py
│   ├── scoring/
│   │   └── scorer.py
│   ├── __init__.py
│   └── input_layer_runner.py
├── .env                          # Local secrets; do not commit
├── .env.example                  # Environment-variable example
├── .gitignore
├── EVALUATION.md
├── requirements.txt
└── run_integrity_check.py        # Main command-line entry point
```

`__pycache__`, `.pytest_cache`, and the virtual environment (`venv/`) are local/generated folders and are not part of the source code structure.

### Important files and folders

| File/folder | Purpose |
|---|---|
| `run_integrity_check.py` | Main command-line entry point for running the complete pipeline. |
| `src/input_layer_runner.py` | Coordinates input processing and ingestion. |
| `src/extractors/` | Extracts text from PDFs and DOCX files and transcribes MP4 audio. |
| `src/preprocessor/` | Cleans and chunks extracted text while preserving source metadata. |
| `src/indexing/` | Generates embeddings, manages the ChromaDB vector store, and loads reference documents. |
| `src/detection/peer_detector.py` | Compares chunks across different submissions. |
| `src/detection/external_detector.py` | Checks submissions against the local external-reference collection. |
| `src/detection/template_detector.py` | Identifies boilerplate/template text for exclusion. |
| `src/detection/ai_detector.py` | Runs experimental AI-generated-content analysis. |
| `src/scoring/scorer.py` | Produces document-level and pair-level scoring results. |
| `src/report/reporter.py` | Generates explainability reports. |
| `sample_submissions/` | Contains the synthetic input dataset and its ground-truth manifest. |
| `reference_kb/` | Contains local reference texts used for external similarity checks. |
| `rep/` | Contains generated report folders for individual submissions. |
| `experiments/` | Contains standalone experiments for comparing AI-detection approaches. |
| `outputs/` | Holds additional generated or working output artifacts. |

## Dataset Guide

The synthetic dataset contains 14 input files: 12 scorable submissions, one silent MP4, and one empty PDF. The two degraded inputs are retained to test error handling and are excluded from plagiarism metrics. The expected relationships and labels are defined in `sample_submissions/dataset_manifest.json`.

| Filename | What it represents |
|---|---|
| `source.pdf` | Original source document used for peer-copy comparisons. |
| `exact_copy.docx` | Exact-copy version of content from `source.pdf`. |
| `paraphrase.docx` | Paraphrased version of content from `source.pdf`. |
| `video_reads_source.mp4` | Video with an original spoken introduction followed by a partially copied passage read aloud from `source.pdf`. |
| `external_copy.pdf` | Submission containing content copied from `last_mile_transportation.txt`. |
| `ai_gen_doc.pdf` | Known AI-generated sample used in AI-detector experiments. |
| `silent.mp4` | Silent/degraded video used to test handling of inputs without speech audio. |
| `empty.pdf` | Empty/degraded PDF used to test handling of files without extractable text. |
| `messy_format.docx` | Formatting stress-test document containing boilerplate and text with additional document formatting. |
| `original2.pdf` | Additional independent/original submission in the dataset. |
| `video_original.mp4` | Original video transcript comparison sample. |
| `filler_loyalty`, `filler_pricing`, `filler_subscription` | Independent filler submissions on separate topics. |

The filenames above describe the dataset examples; `dataset_manifest.json` is the authoritative source for expected labels and relationships.

### External reference files

- `last_mile_transportation.txt` — expected external source for `external_copy.pdf`.
- `vertical_integration.txt` — negative-control reference, not expected to match a submission.

The reference collection is intentionally small. This prototype does not search the entire internet.

## Setup

### Prerequisites

- Python 3.11 or a compatible Python version supported by the dependencies.
- FFmpeg installed and available on your system `PATH`.

### Windows PowerShell — one-command setup

Run from the project root (with Python and FFmpeg already installed):

```powershell
python -m venv venv; .\venv\Scripts\python.exe -m pip install --upgrade pip; .\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the pipeline:

```powershell
.\venv\Scripts\python.exe run_integrity_check.py --input_dir .\sample_submissions --output_dir .\rep
```

The CLI uses the local `reference_kb` directory by default. To specify it explicitly:

```powershell
.\venv\Scripts\python.exe run_integrity_check.py --input_dir .\sample_submissions --output_dir .\rep --kb_dir .\reference_kb
```

### Linux/macOS

Setup:

```bash
python3 -m venv venv && ./venv/bin/python -m pip install --upgrade pip && ./venv/bin/python -m pip install -r requirements.txt
```

Run:

```bash
./venv/bin/python run_integrity_check.py --input_dir ./sample_submissions --output_dir ./rep
```

## How the Pipeline Works

1. **Ingestion:** Reads PDF, DOCX, and MP4 inputs.
2. **Extraction:** Extracts document text and transcribes video audio.
3. **Preprocessing:** Cleans text and identifies boilerplate/template content.
4. **Chunking:** Splits content into passages while preserving source details.
5. **Indexing:** Generates embeddings and stores chunks in ChromaDB.
6. **Detection:** Compares chunks across different submissions and against the local reference collection.
7. **Scoring and reporting:** Summarizes matches and produces reports with supporting passages and page/timestamp information.
8. **AI-content analysis:** Runs separately as an experimental signal.

## Evaluation

Peer and external-reference results, evaluation methodology, AI-detector experiments, failure cases, and the scaling proposal are documented in [EVALUATION.md](EVALUATION.md).

The reported metrics were calculated manually by comparing recorded pipeline detections with the expected relationships in `sample_submissions/dataset_manifest.json`; the project does not currently include an automated metrics-evaluation script. Results are based on a small, controlled synthetic dataset and are not a guarantee of real-world performance.

## Scaling to 10,000 Submissions

The current project is a local, synchronous prototype. Supporting around 10,000 submissions would require asynchronous processing, distributed workers, and storage designed for larger workloads.

### Proposed architecture

1. **Submission and storage:** Store uploaded PDFs, DOCX files, and videos in S3-compatible object storage. Use PostgreSQL for submission metadata, processing status, and report references.
2. **Asynchronous queues:** Use Celery with RabbitMQ to queue incoming jobs, distribute work across workers, and retry failed tasks. Submissions are processed according to worker capacity rather than all at once.
3. **CPU/GPU workers:** Use CPU workers for file validation, PDF/DOCX extraction, cleaning, boilerplate detection, and chunking. Use GPU-enabled workers for batched embeddings and local video transcription when needed. Separate workers can assemble and publish reports.
4. **Vector search:** Move from local ChromaDB to a production vector database such as Qdrant or Milvus. HNSW approximate-nearest-neighbor indexing can reduce search latency for large collections; Flat/exact search may be suitable for smaller collections where exhaustive search is affordable.
5. **AI-content detection:** For production, evaluate a specialized AI-detection service such as GPTZero or Originality.ai as the primary AI-detection signal, rather than depending only on the older local classifiers tested in this prototype. Keep a local detector as a supplementary signal or fallback. Benchmark providers on a representative, labelled student-submission dataset before choosing one, comparing false positives/negatives, coverage of different writing styles and models, latency, rate limits, and per-submission cost. Student documents should only be sent to an external provider when privacy and institutional data-handling requirements allow it. AI scores should remain advisory and must not independently determine academic misconduct.
6. **Reporting:** Store report data and status in PostgreSQL or object storage so users can retrieve results without occupying processing workers.

### Main bottlenecks

- **Video transcription:** Often more time-consuming than document extraction; use dedicated workers, GPU acceleration where available, and queue limits.
- **Embeddings and vector search:** Large numbers of chunks increase embedding time, index size, and memory use; use batching, horizontal worker scaling, metadata filters, and suitable HNSW settings.
- **AI-detection APIs:** Provider latency, rate limits, cost, and privacy constraints can limit throughput; use bounded concurrency, retries, and provider benchmarking.
- **Storage and database I/O:** Keep large files in object storage and store compact metadata and report references in PostgreSQL.

Throughput, infrastructure size, latency, and cost must be established through load testing with realistic document sizes and video durations. This is a proposed production architecture; the current implementation remains a local prototype and does not implement these distributed components or external AI-detection integrations.

## AI Usage Disclosure

ChatGPT and Claude were used for brainstorming, debugging assistance, and documentation review. The implementation was tested and adapted as part of the project work.
