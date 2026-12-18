
import re
import numpy as np
import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)


MODEL_CANDIDATES = [
    "Hello-SimpleAI/chatgpt-detector-roberta",
    "openai-community/roberta-base-openai-detector"
]

MIN_WORDS = 50
WINDOW_SIZE = 100
MIN_FINAL_WINDOW_TOKENS = 50

DEBUG = False

AI_LABELS = {
    "chatgpt",
    "fake",
    "ai",
    "generated"
}

tokenizer = None
model = None
loaded_model_name = None
ai_label_index = None

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


def load_ai_detector():

    global tokenizer, model, loaded_model_name, ai_label_index

    if model is not None:
        return True

    for model_name in MODEL_CANDIDATES:

        try:
            print(f"\n Loading Ai detector : {model_name}")

            loaded_tokenizer = AutoTokenizer.from_pretrained(
                model_name
            )

            loaded_model = AutoModelForSequenceClassification.from_pretrained(
                model_name
            )

            loaded_model.to(device)
            loaded_model.eval()

            #inspect actual label mapping
            labels = loaded_model.config.id2label
            print("Model id2label:", labels)

            detected_index = None

            for label_id, label_name in labels.items():

                normalized_label = str(label_name).strip().lower()

                if normalized_label in AI_LABELS:
                    detected_index = int(label_id)
                    break

            #do not silently guess if labels are generic
            if detected_index is None:
                print(
                    "Could not identify the AI class from exact labels"
                )
                continue

            print("Selected AI label:",
                  labels[detected_index],
                  "at_index:",
                  detected_index)

            tokenizer = loaded_tokenizer
            model = loaded_model
            loaded_model_name = model_name
            ai_label_index = detected_index

            print("AI detector loaded successfully.")
            return True

        except Exception as error:
            print(f"Could not load {model_name}: {error}")

    print("WARNING: No usable AI detector could be loaded.")
    return False


def prepare_document_text(chunks):

    sentences = []
    seen_sentences = set()

    #chunks must already be grouped by document and in order
    for chunk in chunks:

        text = chunk.get("scoring_text", "").strip()

        if not text:
            continue

        parts = re.split(r"(?<=[.!?])\s+", text)

        for sentence in parts:

            sentence = sentence.strip()

            if not sentence:
                continue

            normalized = " ".join(sentence.lower().split())

            if normalized not in seen_sentences:
                seen_sentences.add(normalized)
                sentences.append(sentence)

    return " ".join(sentences)



def detect_ai_classifier(text):

    if not load_ai_detector():
        return {
            "ai_generated_probability": None,
            "highest_window_probability": None,
            "model": None,
            "windows_scored": 0,
            "window_details": [],
            "status": "model_unavailable"
        }

    # Tokenize entire document without truncation
    tokens = tokenizer.tokenize(text)
    token_ids = tokenizer.convert_tokens_to_ids(tokens)

    if not token_ids:
        return {
            "ai_generated_probability": None,
            "highest_window_probability": None,
            "windows_scored": 0,
            "window_details": [],
            "model": loaded_model_name,
            "status": "insufficient_text"
        }

    # Process document in 100-token windows
    probabilities = []
    weights = []
    details = []

    windows = [
        token_ids[start:start + WINDOW_SIZE]
        for start in range(0, len(token_ids), WINDOW_SIZE)
    ]

    # Skip a short final window instead of merging it
    if (
        len(windows) > 1
        and len(windows[-1]) < MIN_FINAL_WINDOW_TOKENS
    ):
        windows.pop()

    # Process each window
    for window_ids in windows:

        if not window_ids:
            continue

        # Add special tokens directly without decoding and re-tokenizing
        # Add RoBERTa special tokens
        input_ids = (
        [tokenizer.cls_token_id]
        + window_ids
        + [tokenizer.sep_token_id]
        )

        max_positions = getattr(
            model.config, "max_position_embeddings", 512
            )

        if len(input_ids) > max_positions:
            raise ValueError(
                f"Window exceeds model limit: {len(input_ids)} > "
                f"{max_positions}"
            )

        inputs = {
            "input_ids": torch.tensor(
                [input_ids], dtype=torch.long
            ).to(device),
            "attention_mask": torch.ones(
                (1, len(input_ids)), dtype=torch.long
            ).to(device)
        }

        with torch.no_grad():

            outputs = model(**inputs)

            window_probabilities = torch.softmax(
                outputs.logits,
                dim=-1
            )[0]

        # Inspect probabilities for every class
        class_probabilities = {
            str(model.config.id2label[i]): round(
                probability.item() * 100, 4
            )
            for i, probability in enumerate(window_probabilities)
        }

        ai_probability = window_probabilities[
            ai_label_index
        ].item()

        if DEBUG:
            print("Class probabilities:", class_probabilities)

        probabilities.append(ai_probability)
        details.append((len(window_ids), round(ai_probability, 4)))

        # Weight by number of original document tokens
        weights.append(len(window_ids))

    # Handle documents with no eligible windows
    if not probabilities:
        return {
            "ai_generated_probability": None,
            "highest_window_probability": None,
            "windows_scored": 0,
            "window_details": [],
            "model": loaded_model_name,
            "status": "insufficient_text"
        }

    # Calculate weighted document-level probability
    weighted_probability = np.average(
        probabilities,
        weights=weights
    )

    return {
        "ai_generated_probability": round(
            float(weighted_probability) * 100, 2
        ),
        "highest_window_probability": round(
            float(max(probabilities)) * 100, 2
        ),
        "model": loaded_model_name,
        "windows_scored": len(probabilities),
        "window_details": details,
        "status": "analyzed"
    }


#main doc level fn
def detect_ai_content(text):

    if not text or len(text.split()) < MIN_WORDS:

        return {
            "ai_generated_probability": None,
            "highest_window_probability": None,
            "model": None,
            "window_details": [],
            "windows_scored": 0,
            "status": "insufficient_text"
        }

    result = detect_ai_classifier(text)

    #handle unexpected None result
    if result is None:
        return {
            "ai_generated_probability": None,
            "highest_window_probability": None,
            "model": None,
            "windows_scored": 0,
            "window_details": [],
            "status": "detection_failed"
        }

    return {
        "ai_generated_probability": result["ai_generated_probability"],
        "highest_window_probability": result.get(
            "highest_window_probability"
        ),
        "model": result["model"],
        "windows_scored": result.get("windows_scored", 0),
        "window_details": result.get("window_details", []),
        "status": result["status"]
    }
