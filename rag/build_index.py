# Step: build the search index from the articles in rag/knowledge/.
# Run from the project folder:   python rag/build_index.py
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import config, ollama_client

MAX_WORDS = 180   # about one short article per chunk


def read_article(path):
    """Return (title, source, list of paragraphs) for one article file."""
    title = os.path.basename(path)
    source = ""
    paragraphs = []
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        # the first block holds the title and source lines
        if block.startswith("# "):
            for line in block.split("\n"):
                if line.startswith("# "):
                    title = line[2:].strip()
                elif line.lower().startswith("source:"):
                    source = line[7:].strip()
        else:
            paragraphs.append(block)
    return title, source, paragraphs


def make_chunks(filename, title, source, paragraphs):
    """Group paragraphs into chunks of at most MAX_WORDS words."""
    chunks = []
    current = []
    count = 0
    for p in paragraphs:
        words = len(p.split())
        if current and count + words > MAX_WORDS:
            chunks.append("\n\n".join(current))
            current = []
            count = 0
        current.append(p)
        count += words
    if current:
        chunks.append("\n\n".join(current))

    result = []
    for n, text in enumerate(chunks):
        result.append({
            "id": filename + "#" + str(n),
            "file": filename,
            "title": title,
            "source": source,
            "text": text,
        })
    return result


def main():
    all_chunks = []
    for name in sorted(os.listdir(config.KNOWLEDGE_DIR)):
        if not name.endswith(".txt"):
            continue
        path = os.path.join(config.KNOWLEDGE_DIR, name)
        title, source, paragraphs = read_article(path)
        all_chunks.extend(make_chunks(name, title, source, paragraphs))

    if not all_chunks:
        print("No .txt files found in", config.KNOWLEDGE_DIR)
        return

    print("Embedding", len(all_chunks), "chunks with", config.EMBED_MODEL, "...")
    # The embedding model expects this prefix on documents
    texts = ["search_document: " + c["title"] + "\n" + c["text"] for c in all_chunks]
    vectors = []
    for i in range(0, len(texts), 16):          # send 16 at a time
        vectors.extend(ollama_client.embed(texts[i:i + 16]))

    for c, v in zip(all_chunks, vectors):
        c["vector"] = v

    with open(config.INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f)
    print("Saved", len(all_chunks), "chunks to", config.INDEX_FILE)


if __name__ == "__main__":
    main()
