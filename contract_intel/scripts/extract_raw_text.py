"""
Utility script to extract raw text from PDF files for GT building.

This script extracts text from PDFs and saves them as .txt files
that can be used by the GT builder.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

try:
    import pdfplumber
except ImportError:
    print("ERROR: pdfplumber not installed. Install with: pip install pdfplumber")
    sys.exit(1)


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extract text from PDF using pdfplumber."""
    texts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            texts.append(page_text)
    return "\n".join(texts)


def main():
    """Extract text from PDFs in raw directory."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Extract raw text from PDF files for GT building"
    )
    parser.add_argument(
        "--pdf-dir",
        type=str,
        default="data/contracts/raw",
        help="Directory containing PDF files"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/contracts/raw",
        help="Directory to save extracted text files"
    )
    args = parser.parse_args()
    
    pdf_dir = Path(args.pdf_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Find PDF files
    pdf_files = sorted(pdf_dir.glob("*.pdf"))
    
    if not pdf_files:
        print(f"No PDF files found in {pdf_dir}")
        return
    
    print(f"Found {len(pdf_files)} PDF file(s) to process.\n")
    
    for pdf_path in pdf_files:
        print(f"Processing {pdf_path.name}...")
        try:
            text = extract_text_from_pdf(pdf_path)
            
            # Save as .txt file
            txt_path = output_dir / f"{pdf_path.stem}.txt"
            with txt_path.open("w", encoding="utf-8") as f:
                f.write(text)
            
            print(f"  → Extracted {len(text)} characters to {txt_path.name}")
        except Exception as e:
            print(f"  → ERROR: {e}")
            continue
    
    print("\nDone!")


if __name__ == "__main__":
    main()


