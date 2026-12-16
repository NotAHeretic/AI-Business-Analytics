
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

if not api_key or not model:
    raise ValueError("GEMINI_API_KEY or GEMINI_MODEL missing from .env")

client = genai.Client(api_key=api_key)

try:
    response = client.models.generate_content(
        model=model,
        contents="Reply with exactly: Gemini API connection successful."
    )

    print("Gemini API connection successful.")
    print("Model:", model)
    print("Response:", response.text)

except Exception as error:
    print("Gemini API request failed.")
    print("Error:", error)
