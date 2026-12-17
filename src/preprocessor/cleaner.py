import re 

def normalie_text(text):
        text = re.sub(r"\[\d+\]", "", text or "") #collapse whitespaces
        return " ".join(text.split())

def clean_records(records):
    cleaned = []
    for rec in records:
        text = normalie_text(rec.get("text"))
        if len(text.split()) >= 3: #skip records having fewer 3 words
            cleaned.append({**rec,"text":text})
    return cleaned

def tag_template(chunks,min_docs=3):
     #identifies identical chunks appearing in multiple documents
    docs_by_text={}

    for c in chunks:
         c["is_template"]=len(docs_by_text[c["text"].lower()]) >= min_docs

    return chunks

