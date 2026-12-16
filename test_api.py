import os

from dotenv import load_dotenv
from sarvamai import SarvamAI


load_dotenv()

api_key = os.getenv("SARVAM_API_KEY")


if not api_key:

    print("API key not found!")
    print("Check your .env file.")

else:

    try:

        client = SarvamAI(
            api_subscription_key=api_key
        )

        print("Connecting to Sarvam AI...")

        response = client.text.translate(
            input="Hello, welcome to our project.",
            source_language_code="en-IN",
            target_language_code="kn-IN",
            model="sarvam-translate:v1"
        )

        print("\nSUCCESS! Sarvam AI Connected!")

        print(
            "English: Hello, welcome to our project."
        )

        print(
            "Kannada:",
            response.translated_text
        )

    except Exception as error:

        print("Connection failed:", error)