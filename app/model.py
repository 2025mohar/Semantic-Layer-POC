"""Shared model access for the interactive demo and benchmark."""

import json
import os
from urllib.request import Request, urlopen

from dotenv import load_dotenv

DEFAULT_MODELS = {"ollama": "qwen3:14b", "gemini": "gemini-3-flash-preview"}


def model_runner(provider, model):
    if provider == "ollama":
        def generate(prompt):
            request = Request(
                "http://127.0.0.1:11434/api/chat",
                data=json.dumps({
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                    "think": False,
                    "options": {"temperature": 0, "seed": 42, "num_predict": 512},
                }).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urlopen(request, timeout=120) as response:
                result = json.load(response)
            return result["message"]["content"], result.get("model")

        return generate

    load_dotenv()
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise ValueError("Set GEMINI_API_KEY in the environment or .env to use Gemini.")
    try:
        from google import genai
    except ImportError as error:
        raise ValueError("Install the optional Gemini SDK with pip install google-genai.") from error

    client = genai.Client(api_key=key)

    def generate(prompt):
        response = client.models.generate_content(
            model=model, contents=prompt, config={"temperature": 0},
        )
        return response.text, getattr(response, "model_version", None)

    return generate


def local_model_digest(model):
    with urlopen("http://127.0.0.1:11434/api/tags", timeout=5) as response:
        models = json.load(response)["models"]
    for entry in models:
        if entry.get("name") == model:
            return entry.get("digest")
    raise ValueError(f"Ollama model {model!r} is unavailable. Run: ollama pull {model}")
