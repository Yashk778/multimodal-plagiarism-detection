
import re 

def split_sentences(text):
    #protect common abbrivations 
    abbreviations = ["e.g.", "i.e.", "et al.", "vs.", "U.S.", "Rs."]
    
    for i, abbreviation in enumerate(abbreviations):
        text = text.replace(
            abbreviation,
            abbreviation.replace(".", f"ABBR{i}")
        )

    sentences = re.split(
        # FIXED: Removed |\n+ so line breaks alone do not split sentences
        # Split sentences at punctuation followed by whitespace.
        r'(?<=[.!?])\s+(?=[A-Z0-9"“])',
        text
    )

    #restore abbrivations
    for i in range(len(abbreviations)):
        sentences = [
            s.replace(f"ABBR{i}", ".") for s in sentences
        ]

    return [s.strip() for s in sentences if s.strip()] #returns clean sentence



def create_chunks(sentences, target_words=80, overlap=1):

    # groups split sentences into chunks
    chunks = []
    start = 0

    while start < len(sentences):
        end = start
        word_count = 0

        while end < len(sentences) and (
            word_count < target_words or end == start
        ):
            word_count += len(sentences[end].split())
            end += 1

        chunks.append({
            "sentences": sentences[start:end],
            "start": start,
            "end": end
        })

        if end >= len(sentences):
            break

        start = max(start + 1, end - overlap)

    #merging small final chunks into previous chunk
    if len(chunks) > 1:
        last = chunks[-1]

        #count only new sentences, excluding overlap
        new_start = chunks[-2]["end"]
        new_sentences = sentences[new_start:last["end"]]

        if len(" ".join(new_sentences).split()) < 10:
            chunks[-2]["sentences"] = sentences[
                chunks[-2]["start"]:last["end"]
            ]
            chunks[-2]["end"] = last["end"]
            chunks.pop()

    return chunks

def make_chunk(doc_id,chunk_index,sentences,metadata):
     #package each group as str chunk
    return{
        "chunk_id":f"{doc_id}::{chunk_index}",
        "text": " ".join(sentences),
        "sentences": sentences,
        "metadata":metadata
    }

#chunk Pdf 

def chunk_pdf(records, target_words=80, overlap=1):
    chunks = []

    # FIXED: Group all text blocks by their page number
    pages = {}

    for record in records:
        page_number = record["metadata"]["page_number"]

        if page_number not in pages:
            pages[page_number] = []

        pages[page_number].append(record)

    # FIXED: Process all text blocks on a page together
    for page_number, page_records in pages.items():

        # Combine text from all blocks on the same page
        page_text = " ".join(
            record["text"] for record in page_records
        )

        sentences = split_sentences(page_text)
        groups = create_chunks(sentences, target_words, overlap)

        for group in groups:
            index = len(chunks)

            # FIXED: Preserve metadata and page number
            metadata = page_records[0]["metadata"].copy()
            metadata["page_number"] = page_number

            chunks.append(
                make_chunk(
                    metadata["doc_id"],
                    index,
                    group["sentences"],
                    metadata
                )
            )

    return chunks


#chunk docx
def chunk_docx(records,target_words=80,overlap=1):
    chunks = []
    paragrphs=[]

    def process_paragraphs(items):
        sentences=[]
        indexes=[]

        for item in items:
            item_sentences= split_sentences(item["text"])
            sentences.extend(item_sentences)
            indexes.extend(
                [item["metadata"]["item_index"]] * len(item_sentences)
            ) #to get form which para each sentecne comes from

        groups = create_chunks(sentences,target_words,overlap)

        for group in groups:
            group_indexes = indexes[group["start"]:group["end"]]
            #to get paragraph indexes associated with the current chunk

            metadata = items[0]["metadata"].copy()
            metadata["item_index"] = group_indexes[0]  # FIXED: first paragraph index
            metadata["item_index_start"] = min(group_indexes)
            metadata["item_index_end"] = max(group_indexes)

            index = len(chunks)
            chunks.append(
                make_chunk(
                    metadata["doc_id"],
                    index,
                    group["sentences"],
                    metadata
                )
            )

    for record in records:
        #for table 
        if record["metadata"]["content_type"] == "table":
            if paragrphs: #for paras after table
                process_paragraphs(paragrphs)
                paragrphs=[]

            metadata = record["metadata"].copy()
            # FIXED: Add index range for table chunks too
            metadata["item_index_start"] = metadata["item_index"]
            metadata["item_index_end"] = metadata["item_index"]

            index = len(chunks)

            #table becomes its own chunk 
            chunks.append(
                make_chunk(
                    metadata["doc_id"],
                    index,
                    [record["text"]],
                    metadata
                )
            )

        else:
            paragrphs.append(record)

    if paragrphs:
        process_paragraphs(paragrphs)

    return chunks


#chunk video
def chunk_video(records,target_words=80):
    chunks = []
    current=[] #stores consecutive whisper segments
    word_count=0

    for record in records:
        current.append(record)
        word_count += len(record["text"].split())

        if word_count >= target_words:
            metadata = current[0]["metadata"].copy()
            metadata["end_time"] = current[-1]["metadata"]["end_time"]

            sentences = [r["text"] for r in current] #stores org whisper sgemnts
            index = len(chunks)
            #combining trasncript sgmnts
            chunks.append(
                make_chunk(metadata["doc_id"],index,sentences,metadata)
            )

            current = [] #reset and buld next chunk
            word_count=0

    if current:
        metadata = current[0]["metadata"].copy()
        metadata["end_time"] = current[-1]["metadata"]["end_time"]

        sentences= [r["text"] for r in current] 

        if chunks and word_count < 10:
            #merge the small tail into the previous chunk
            chunks[-1]["sentences"].extend(sentences)
            chunks[-1]["text"] = " ".join(chunks[-1]["sentences"])
            chunks[-1]["metadata"]["end_time"] = metadata["end_time"]

        else:
            index = len(chunks)
            chunks.append(
                make_chunk(metadata["doc_id"],index,sentences,metadata)
            )

    return chunks


def chunk_txt(records,target_words=150,overlap=1):
    chunks = []

    if not records:
        return chunks 

    #combine reocrds from kb file
    text = " ".join(record['text'] for record in records)
    sentences = split_sentences(text)
    groups = create_chunks(sentences,target_words,overlap)

    for group in groups:
        metadata = records[0]["metadata"].copy()

        index=len(chunks)

        chunks.append(
            make_chunk(
                metadata["doc_id"],
                index,
                group["sentences"],
                metadata
            )
        ) 

    return chunks



def chunk_records(records,file_type,target_words=80,overlap=1):
    if not records:
        return []

    if file_type == 'pdf':
        return chunk_pdf(records,target_words,overlap)
    if file_type == 'docx':
        return chunk_docx(records,target_words,overlap)
    if file_type == 'mp4':
        return chunk_video(records,target_words)
    if file_type == 'txt':
        return chunk_txt(records,target_words,overlap)

    raise ValueError(f"Unsupported file type: {file_type}")
