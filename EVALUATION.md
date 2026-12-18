# EVALUATION.md

## 1. Evaluation Setup

The prototype was evaluated using the synthetic dataset and its ground-truth definitions in `sample_submissions/dataset_manifest.json`.

The dataset contains 14 input files:
- 12 scorable submissions.
- 1 silent MP4 and 1 empty PDF. These degraded inputs are excluded from plagiarism metrics.
- 2 external reference documents in `reference_kb/`.

The evaluation follows the dataset manifest:
- Peer comparisons are evaluated as unordered file pairs.
- A document is never compared against another chunk from itself (self-matches are excluded).
- The three expected peer-match pairs are treated as positive relationships.
- The three acceptable peer-match pairs are treated as neutral and excluded from metric calculations.
- All other peer pairs are treated as negative.
- Boilerplate/template text is excluded from peer similarity scoring.
- The partial cross-modal match between a document and a video transcript is treated as a positive relationship.

In the recorded pipeline run:
- 14 input files were processed and 14 reports were generated.
- 53 chunks were extracted.
- 43 chunks were retained for similarity scoring.
- The degraded inputs were reported as not scored.

## 2. Peer Similarity Evaluation

The dataset manifest defines these three expected positive peer relationships:

1. `source.pdf` ↔ `exact_copy.docx` — exact copy.
2. `source.pdf` ↔ `paraphrase.docx` — paraphrased content.
3. `source.pdf` ↔ `video_reads_source.mp4` — partial cross-modal copy.

The pipeline also reported three acceptable relationships between submissions derived from the same original source. These are neutral relationships, not additional positive or negative cases.

### Results

The recorded pipeline output detected all three expected positive relationships and the three neutral relationships. No unrelated peer relationship was reported.

| Metric | Result |
|---|---:|
| True Positives (TP) | 3 |
| False Positives (FP) | 0 |
| False Negatives (FN) | 0 |
| True Negatives (TN) | 60 |
| Neutral pairs excluded | 3 |
| Precision | 100% |
| Recall | 100% |
| F1-score | 100% |
| Accuracy | 100% |

### How the metrics were calculated

These metrics were calculated manually for this evaluation. They were not produced by an automated evaluation script in the project.

There are 12 scorable submissions, giving:

\[
\frac{12 \times 11}{2} = 66
\]

possible unordered peer pairs.

Of these:
- 3 are expected positive pairs.
- 3 are neutral acceptable pairs, excluded from metric calculations.
- 60 are negative pairs.

The recorded detections were compared with the expected relationships in `sample_submissions/dataset_manifest.json` to determine TP, FP, FN, and TN. Precision, recall, F1-score, and accuracy were then calculated from those counts.

Neutral pairs are not counted as false positives. The six relationships reported by the pipeline consist of the three expected positive pairs and three neutral pairs.

These results describe a small, controlled synthetic dataset. They should not be interpreted as evidence of equivalent accuracy on larger or real-world datasets.

## 3. External-Source Matching Evaluation

The external similarity detector was evaluated against the local reference knowledge base in `reference_kb/`.

The expected reference relationships are:
- `external_copy.pdf` is expected to match `last_mile_transportation.txt`.
- `vertical_integration.txt` is a negative-control reference and is not expected to match a submission.

### Detected match

| Submission | Reference | Match Type |
|---|---|---|
| `external_copy.pdf` | `last_mile_transportation.txt` | Near-verbatim |

Observed similarity measurements:

| Metric | Score |
|---|---:|
| Cosine similarity | 0.881 |
| Word-trigram Jaccard | 0.294 |
| Trigram containment | 0.618 |

### Results

At the submission level, the recorded run identified the one expected external match and did not report an external match for the other 11 scorable submissions.

| Metric | Result |
|---|---:|
| True Positives (TP) | 1 |
| False Positives (FP) | 0 |
| False Negatives (FN) | 0 |
| True Negatives (TN) | 11 |
| Precision | 100% |
| Recall | 100% |
| F1-score | 100% |
| Accuracy | 100% |

These counts are submission-level outcomes against the available reference collection; they are not counts of every individual submission-reference document comparison. They were calculated manually by comparing the recorded output with the expected relationship in `sample_submissions/dataset_manifest.json`. The project does not currently calculate these evaluation metrics automatically.

This result demonstrates identification of the known copied passage against the available local reference. The reference knowledge base is small and does not provide comprehensive internet-wide plagiarism detection.

## 4. AI-Generated Content Detection Evaluation

Three approaches were experimented with:

| Approach | Method | Observed result |
|---|---|---|
| DistilGPT-2 | Perplexity and burstiness | Reported AI likelihood of 0.0 for the known AI-generated document. |
| RoBERTa | `Hello-SimpleAI/chatgpt-detector-roberta` | One experiment reported a score of 0.36 for the known AI-generated document. A separate 100-token experiment reported approximately 0.89%. |
| GLYPH v1.1 | Hugging Face AI-content detection model | Reported AI scores of 2.46% for the AI-generated sample and 1.65% for the human-written sample. |

The RoBERTa values above come from separate experiment outputs and should not be treated as the same run. The raw output's score scale should be checked before interpreting a value such as `0.36` as a percentage or probability.

### DistilGPT-2

For `ai_gen_doc`, the experiment reported:
- Word count: 376.
- AI likelihood: 0.0.
- Average perplexity: 494.26.
- Burstiness: 1.2009.

It also reported:
- `video_original`: AI likelihood 0.0.
- `video_reads_source`: AI likelihood 11.17%.

The known AI-generated document was not identified as AI-generated by this experiment.

### GLYPH v1.1

| Document label | Human score | AI score |
|---|---:|---:|
| AI_GENERATED | 97.54% | 2.46% |
| HUMAN_WRITTEN | 98.35% | 1.65% |
| PDF_EXTRACTED | 97.15% | 2.85% |

The AI-generated and human-written samples received very similar scores. The model did not meaningfully distinguish them in this experiment.

### RoBERTa

The `Hello-SimpleAI/chatgpt-detector-roberta` model was tested with Human and ChatGPT labels.

In one experiment, the known AI-generated document received:
- AI score: 0.36 (as reported by the experiment).
- Highest window AI score: 0.36.
- Status: analyzed.

A separate experiment using 100-token windows reported approximately 0.89% for the known AI-generated document. Another window-level experiment showed a short 34-token fragment receiving approximately 95.58%, while a preceding 400-token window scored approximately 0.36%.

These results are from different experiment runs/configurations. The score units and aggregation method must be interpreted according to each experiment's raw output; the values should not be compared as if they came from one consistent scoring setup.

### AI detection conclusion

The tested approaches did not reliably distinguish the known AI-generated document from human-written content in the available experiments. The AI detector is therefore experimental. Its scores are not treated as definitive proof of authorship and are not used as decisive evidence in the plagiarism-risk score.

### AI-detector experiment files

The `experiments/` folder contains the raw text outputs from the three AI-detection experiments, along with the test script used to run the detector checks:

| File | Description |
|---|---|
| `OUTPUT of DistilGPT-2.txt` | Recorded output from the DistilGPT-2 perplexity and burstiness experiment. |
| `OUTPUT of Glyph.txt` | Recorded output from the GLYPH v1.1 AI-content detection experiment. |
| `OUTPUT of RoBERTa.txt` | Recorded output from the RoBERTa-based AI-content detection experiment. |
| `test_ai_detector.py` | Test script used to run the AI-detector evaluation on the sample documents. |

These files are included so reviewers can inspect the experiment outputs directly and compare them with the observations summarized above. The three output files are experiment evidence; `test_ai_detector.py` is the code used to run the test. These experiments are separate from the main plagiarism-detection pipeline.

## 5. Failure Case Analysis

### Failure 1: Known AI-generated content received low AI scores

The known AI-generated document received low AI scores in the reported experiments:
- DistilGPT-2 reported an AI likelihood of 0.0.
- GLYPH v1.1 reported an AI score of 2.46%.
- RoBERTa experiments also reported low scores for the known AI-generated sample.

This is a false-negative-type outcome: the detectors did not assign a meaningfully high AI score to the known AI-generated sample.

**Possible reasons:**
- AI-generated and human-written text can have overlapping linguistic characteristics.
- The detector models may not generalize to the writing style and document format in this dataset.
- Perplexity and burstiness are indirect statistical signals, not reliable authorship indicators.
- Predictions depend on the input text, model training data, and text segmentation.

**Possible improvements:**
- Evaluate additional detectors using a larger and more diverse labelled dataset.
- Calibrate thresholds using validation data rather than arbitrary cutoffs.
- Compare multiple independent signals while preserving uncertainty.
- Keep AI detection separate from plagiarism decisions.

### Failure 2: Unstable predictions on short text windows

In one RoBERTa experiment, a short 34-token fragment received an approximately 95.58% AI score, while a 400-token window scored approximately 0.36%.

This large variation indicates that predictions can be unstable when the input is too short.

**Possible reasons:**
- Short fragments provide limited linguistic context.
- Individual phrases can disproportionately influence model predictions.
- A short trailing window can distort document-level aggregation.

**Possible improvements:**
- Enforce minimum document and window lengths.
- Skip undersized trailing windows when appropriate.
- Evaluate document-level aggregation strategies using labelled validation data.
- Report uncertainty when there is insufficient text.

### Additional limitation: Partial cross-modal matching

The `video_reads_source.mp4` sample contains an original spoken introduction followed by part of a paragraph copied from `source.pdf`. The copied passage stops mid-sentence.

Treating the entire transcript as copied would overstate the matching extent.

**Possible improvements:**
- Preserve timestamped transcription segments.
- Compare individual transcript passages against document chunks.
- Report matched spans and timestamps rather than labelling the entire video as copied.
- Improve speech recognition and passage-level alignment for noisy or accented speech.

## 6. Trade-off Analysis

### Embedding model: all-MiniLM-L6

The prototype uses the `all-MiniLM-L6` Sentence Transformers embedding model.

**Why it was selected:**
- Lightweight compared with larger transformer embedding models.
- Suitable for local execution under limited compute resources.
- Produces semantic embeddings that can identify related passages even when wording differs.
- Practical for processing the small evaluation dataset without requiring a dedicated GPU.

**Trade-offs:**
- Smaller models may miss subtle semantic relationships.
- Semantically related but independently written passages can receive high similarity scores.
- Embedding similarity alone cannot reliably distinguish plagiarism from shared subject matter.

To reduce this limitation, the prototype combines semantic similarity with lexical evidence such as word-trigram Jaccard similarity and containment scores.

### Vector index: ChromaDB

ChromaDB was selected as the local vector database.

**Why it was selected:**
- Simple local setup and persistence.
- Integrates directly with embedding workflows.
- Supports metadata storage and similarity retrieval.
- Does not require a separate database server for this prototype.

**Trade-offs:**
- A local ChromaDB setup is appropriate for a small evaluation dataset but is not, by itself, a complete large-scale distributed architecture.
- Larger collections require careful index configuration, batching, memory management, and potentially distributed infrastructure.

### Overall compute trade-off

The project prioritizes a practical local pipeline over computationally expensive models and infrastructure.

The selected approach provides:
- Local document extraction and preprocessing.
- Lightweight sentence embeddings.
- Persistent vector storage.
- Combined semantic and lexical matching.
- Explainable matching evidence.

The main compromise is that lightweight models may sacrifice some semantic understanding and detection robustness compared with larger models.

## 7. Scaling to 10,000 Submissions

The current implementation is a local prototype. A larger deployment could be extended with:

- **Asynchronous queues:** Use Celery with RabbitMQ to queue incoming submissions and distribute extraction, transcription, embedding, and report-generation tasks across workers.
- **CPU/GPU allocation:** Use CPU workers for file extraction, cleaning, and chunking. Use GPU workers for batched embeddings and local video transcription when needed.
- **Object storage:** Store uploaded documents and videos in object storage.
- **Metadata storage:** Use PostgreSQL for submission metadata, processing status, and report details.
- **Vector search:** Consider a scalable vector database such as Qdrant or Milvus. HNSW approximate nearest-neighbor indexing can reduce retrieval latency as the collection grows. Flat/exact search may remain useful for smaller collections where exact results are preferred.
- **AI detection:** Evaluate specialized detection services as an additional production signal, while retaining local models as a supplementary option. Assess accuracy, privacy, cost, latency, and rate limits before selecting a provider.
- **Bottleneck management:** Video transcription, embedding generation, vector indexing/search, storage I/O, and external API limits can affect throughput and cost. Batching, worker scaling, caching, and rate limiting can help manage these constraints.

Ten thousand incoming submissions would be queued and processed according to available worker capacity rather than all being processed simultaneously. Actual throughput, latency, and cost would need to be measured through realistic load tests.

These are proposed scaling improvements, not components implemented in the current local prototype.

## 8. Final Conclusion

The prototype demonstrated:
- Ingestion and processing of PDF, DOCX, and MP4 submissions.
- Peer similarity detection for exact and paraphrased content.
- Partial cross-modal matching between document text and video transcripts.
- External-source matching against a local reference knowledge base.
- Template-text detection and exclusion.
- Explainable reports containing matching evidence and source details.
- Handling of degraded inputs such as empty PDFs and silent videos.

The manually calculated synthetic peer and external evaluation metrics were perfect for the known cases in this small, controlled dataset. The AI-content detection experiments, however, showed significant limitations. The results should not be interpreted as a guarantee of performance on larger or real-world datasets.

The main future improvements are automated metric calculation, stronger AI-content detection evaluation, more robust cross-modal alignment, larger and more diverse test datasets, and scalable ingestion and retrieval infrastructure.
