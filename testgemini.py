import os
from google import genai

# Gán API key vào biến môi trường cục bộ của file chạy
os.environ["GEMINI_API_KEY"] = "AIzaSyB6A_-fMgipOS1quPXGVmwrBJCBBxwdfY4"

# Client sẽ tự động lấy key từ biến môi trường vừa gán
client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents="Explain how AI works in a few words"
)

print(response.text)