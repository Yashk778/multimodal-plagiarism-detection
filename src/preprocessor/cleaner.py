
import re 

#use consistent spelling: normalize_text
def normalize_text(text):
        # Keep removal of citation markers such as [1], [2]
        text = re.sub(r"\[\d+\]", "", text or "")

        #collapse all whitespace, including line breaks and tabs
        return " ".join(text.split())


def clean_records(records):
    cleaned = []
    for rec in records:
        text = normalize_text(rec.get("text"))
        if len(text.split()) >= 3: #skip records having fewer 3 words
            cleaned.append({**rec,"text":text})
    return cleaned

#removed tag_template() as requested
