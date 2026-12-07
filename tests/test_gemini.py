import os
from dotenv import load_dotenv
from google import genai
import json

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

text = """
STATEMENT OF PROFIT AND LOSS
(₹ in crores)
Revenue from operations 9,74,864
Net Profit 73,670
"""

prompt = """
Extract these financial fields from the text:
Revenue
Net Profit
Total Debt
Equity
Operating Cash Flow

Return ONLY a valid JSON structure perfectly matching:
{
    "financial_data": {
        "revenue": float,
        "net_profit": float,
        "total_debt": float,
        "equity": float,
        "operating_cash_flow": float
    }
}
Ensure the values are normalized (in absolute numbers, converting millions/billions/crores correctly). 
If a specific value is missing, estimate closely or put 0.
Text:
""" + text

try:
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt
    )
    print(response.text)
except Exception as e:
    print(e)
