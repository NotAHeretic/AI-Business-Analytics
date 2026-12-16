
import json
import re
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

INPUT_PATH = Path("data/processed/apple_2023_extracted.txt")
OUTPUT_PATH = Path("data/processed/apple_2023_chunks.json")

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def chunk_pdf():
    text = INPUT_PATH.read_text(encoding="utf-8")

    pages = re.split(r"--- Page (\d+) ---", text)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""]
    )

    chunks = []

    for i in range(1, len(pages), 2):
        page_number = int(pages[i])
        page_text = pages[i + 1].strip()

        if not page_text:
            continue

        page_chunks = splitter.split_text(page_text)

        for chunk_index, chunk_text in enumerate(page_chunks):
            chunks.append({
                "page_number": page_number,
                "chunk_index": chunk_index,
                "content": chunk_text
            })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(chunks, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"Total pages processed: {len(pages) // 2}")
    print(f"Total chunks created: {len(chunks)}")
    print(f"Chunks saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    chunk_pdf()
