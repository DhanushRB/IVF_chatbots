import google.generativeai as genai
from google.oauth2 import service_account
import os
from dotenv import load_dotenv

load_dotenv()

credentials_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "../google.json")
if not os.path.isabs(credentials_path):
    credentials_path = os.path.join(os.getcwd(), credentials_path)

try:
    credentials = service_account.Credentials.from_service_account_file(
        credentials_path,
        scopes=['https://www.googleapis.com/auth/generative-language']
    )
    genai.configure(credentials=credentials)

    with open("available_models.txt", "w") as f:
        for m in genai.list_models():
            f.write(f"{m.name}\n")
    print("Models saved to available_models.txt")
except Exception as e:
    with open("available_models.txt", "w") as f:
        f.write(f"Error: {e}\n")
    print(f"Error: {e}")
