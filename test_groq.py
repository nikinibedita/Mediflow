import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
groq_api_key = os.environ.get("GROQ_API_KEY")
print(f"Key loaded: {bool(groq_api_key)}")

try:
    client = Groq(api_key=groq_api_key)
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": "test"}],
        model="llama-3.1-8b-instant", max_tokens=10
    )
    print("Success:", response.choices[0].message.content)
except Exception as e:
    print("Error:", type(e).__name__)
    print(e)
