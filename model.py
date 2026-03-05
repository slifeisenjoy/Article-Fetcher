from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import torch
import re

MODEL_NAME = "Vamsi/T5_Paraphrase_Paws"
print(f"✅ Loaded {MODEL_NAME} model for rephrasing...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)


def clean_text(text):
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def chunk_text(text, max_tokens=400):
    """Split long text into manageable chunks."""
    sentences = re.split(r'(?<=[.!?]) +', text)
    chunks, current = [], ""

    for sent in sentences:
        if len(tokenizer.encode(current + sent)) < max_tokens:
            current += " " + sent
        else:
            chunks.append(current.strip())
            current = sent
    if current:
        chunks.append(current.strip())
    return chunks


def paraphrase_chunk(chunk):
    """Rephrase one chunk with T5."""
    prompt = f"paraphrase: {chunk} </s>"
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=512,
            temperature=0.8,
            top_p=0.9,
            do_sample=True,
            num_return_sequences=1
        )
    return tokenizer.decode(outputs[0], skip_special_tokens=True).strip()


def smart_rephrase(text):
    """Safely rephrase large text in chunks."""
    text = clean_text(text)
    chunks = chunk_text(text)
    print(f"🧩 Rephrasing {len(chunks)} chunks...")

    rephrased_chunks = []
    for i, chunk in enumerate(chunks, start=1):
        try:
            rephrased = paraphrase_chunk(chunk)
            rephrased_chunks.append(rephrased)
        except Exception as e:
            print(f"⚠️ Error rephrasing chunk {i}: {e}")
            rephrased_chunks.append(chunk)

    final_output = "\n\n".join(rephrased_chunks)
    return final_output
