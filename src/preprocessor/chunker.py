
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

    #groups splitted sentences into groups 
    chunks = []
    start = 0 

    while start < len(sentences):
        end = start 
        word_count = 0 

        while end < len(sentences) and (
            word_count < target_words or end == start
        ):

            word_count += len(sentences[end].split())
            end += 1 #keep adding until reach target word

        chunks.append(sentences[start:end])

        if end >= len(sentences):
            break #if reached the last sentence stop creating chunks

        start = max(start + 1, end - overlap) #to get where next chuk begins

    #merging small final chunks
    if len(chunks) > 1 and len(" ".join(chunks[-1]).split()) < 10:
        chunks[-2].extend(chunks[-1][overlap:]) #chunk -1:last chunk , -2:previous chunk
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


#Chunk Pdf 

def chunk_pdf(records,target_words=80,overlap=1):
    chunks = []
    for record in records:
        sentences=split_sentences(record["text"])
        groups = create_chunks(sentences,target_words,overlap)

        for group in groups:
            index = len(chunks) #gives next chunk index
            metadata= record["metadata"].copy()
            chunks.append(
                make_chunk(metadata["doc_id"],index,group,metadata)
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
        position = 0 #to find where each chunk starts

        for group in groups:
            group_indexes = indexes[position:position + len(group)]
            position += len(group) - overlap
            #to get paragraph indexes associated with the current chunk

            metadata = items[0]["metadata"].copy()
            metadata["item_index_start"] = min(group_indexes)
            metadata["item_index_end"]=max(group_indexes)

            index = len(chunks)
            chunks.append(
                make_chunk(metadata["doc_id"],index,group,metadata)
            )

    for record in records:
        #for table 
        if record["metadata"]["content_type"] == "table":
            if paragrphs: #for paras after table
                process_paragraphs(paragrphs)
                paragrphs=[]

            metadata = record["metadata"].copy()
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
        index = len(chunks)

        chunks.append(
            make_chunk(metadata["doc_id"],index,sentences,metadata)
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

    raise ValueError(f"Unsupported file type: {file_type}")
