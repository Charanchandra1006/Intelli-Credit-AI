import sys
from ai_models.document_ai.parser import DocumentParser

file_path = "Annual-Report-2024-25.pdf"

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
