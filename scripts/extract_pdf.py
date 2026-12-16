
import fitz
from pathlib import Path

PDF_PATH = Path("data/raw/apple_2023_annual_report.pdf")
OUTPUT_PATH = Path("data/processed/apple_2023_extracted.txt")


def extract_pdf_text(pdf_path):
    document = fitz.open(pdf_path)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as output_file:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text()

            output_file.write(f"\n\n--- Page {page_number} ---\n")
            output_file.write(text)

    print(f"Total pages processed: {len(document)}")
    print(f"Extracted text saved to: {OUTPUT_PATH}")

    document.close()


if __name__ == "__main__":
    extract_pdf_text(PDF_PATH)
