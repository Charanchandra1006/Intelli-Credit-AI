import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ai_models.document_ai.parser import DocumentParser

file_path = os.path.join(PROJECT_ROOT, "sample_docs", "fy24-annual-report-kinara-capital.pdf")

print("Initializing Parser...")
parser = DocumentParser()

print("Detecting Pages...")
financial_pages = parser.detect_financial_pages(file_path)

print("Extracting Data...")
try:
    data = parser.extract_financial_data(financial_pages)
    print("Mined Data:", data)
except Exception as e:
    print("Error:", e)
