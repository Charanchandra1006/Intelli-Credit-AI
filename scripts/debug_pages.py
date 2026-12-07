"""
Diagnostic: find where the PDF is and print raw text from financial pages.
"""
import fitz
import os
import glob

# Search for any PDF in the project
pdfs = glob.glob("**/*.pdf", recursive=True) + glob.glob("*.pdf") + glob.glob("temp_*.pdf")
print("PDFs found:")
for p in pdfs:
    print(f"  {p} ({os.path.getsize(p)} bytes)")

if not pdfs:
    print("No PDF found! Please copy an annual report PDF into D:\\AI_Engine\\sample_docs\\")
    exit(1)

# Use the first valid PDF
file_path = pdfs[0]
print(f"\nUsing: {file_path}")

KEYWORDS = [
    "balance sheet", "statement of profit and loss", "profit and loss",
    "revenue from operations", "profit after tax", "total assets",
    "borrowings", "cash flow"
]

with fitz.open(file_path) as doc:
    print(f"Total pages: {len(doc)}")
    financial_pages = []
    
    for i in range(len(doc)):
        page = doc[i]
        text = page.get_text()
        if any(kw in text.lower() for kw in KEYWORDS):
            financial_pages.append((i + 1, text))

print(f"Financial pages: {len(financial_pages)}")
print("=" * 80)

for page_num, text in financial_pages[:3]:
    print(f"\n>>> PAGE {page_num}:")
    print(repr(text[:2000]))
    print("-" * 80)
