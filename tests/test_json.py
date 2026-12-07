import json
text = """```json
{
  "financial_data": {
    "revenue": 1000
  }
}
```"""
text = text.strip()
if text.startswith("```json"):
    text = text[7:-3]
print(repr(text))
try:
    data = json.loads(text)
    print("Success")
except Exception as e:
    print("Error:", e)
