"""
Parser diagnostic — saves the actual text sent to Gemini to a file.
Run AFTER uploading the PDF through the API (which creates the temp file).
Instead, this script accepts a path argument.

Usage: python debug_gemini_input.py "C:/path/to/pdf"
"""
import sys
import os
import fitz

if len(sys.argv) < 2:
    print("Usage: python debug_gemini_input.py <pdf_path>")
    print("\nTip: Copy Annual-Report-2024-25.pdf into D:\\AI_Engine\\ and run:")
    print("  python debug_gemini_input.py Annual-Report-2024-25.pdf")
    sys.exit(1)

file_path = sys.argv[1]
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    sys.exit(1)

KEYWORDS = [
    "balance sheet", "statement of profit and loss", "profit and loss",
    "revenue from operations", "total assets", "borrowings", "cash flow"
]

with fitz.open(file_path) as doc:
    print(f"Total pages: {len(doc)}")
    pages = []
    for i in range(len(doc)):
        text = doc[i].get_text()
        if any(kw in text.lower() for kw in KEYWORDS):
            pages.append((i + 1, text))

print(f"Financial pages: {len(pages)}")

# Save the first 3 financial pages' text
with open("debug_financial_text.txt", "w", encoding="utf-8") as f:
    for num, text in pages[:5]:
        f.write(f"\n{'='*60}\nPAGE {num}\n{'='*60}\n")
        f.write(text)
        f.write("\n")

print("\nSaved to debug_financial_text.txt")
print("\nSample from first financial page:")
if pages:
    print(repr(pages[0][1][:800]))
