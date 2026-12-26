from os import getenv
from pathlib import Path

from dotenv import dotenv_values
from huggingface_hub import HfApi
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint

MODEL = "Qwen/Qwen3-32B"
PROVIDER = "deepinfra"


class SetupError(Exception):
    pass


MODELS = [MODEL, "Qwen/Qwen3-235B-A22B-Instruct-2507", "meta-llama/Llama-3.3-70B-Instruct"]

def build_chat(model=MODEL) -> ChatHuggingFace:
    # Read saved changes without caching an empty token in the server process.
    token = (getenv("HF_TOKEN") or "").strip()
    if not token:
        path = Path(__file__).resolve().parents[1] / ".env"
        token = (dotenv_values(path, encoding="utf-8-sig", interpolate=False).get("HF_TOKEN") or "").strip()
    if not token:
        raise SetupError("Set HF_TOKEN in the project .env file.")

    info = HfApi(token=token).model_info(
        model, expand=["inferenceProviderMapping"], timeout=15
    )
    providers = info.inference_provider_mapping or []
    if not any(
        p.provider == PROVIDER and p.status == "live" and p.task == "conversational"
        for p in providers
    ):
        raise SetupError(f"No live chat route for {model} on {PROVIDER}.")

    endpoint = HuggingFaceEndpoint(
        repo_id=model,
        provider=PROVIDER,
        task="text-generation",
        huggingfacehub_api_token=token,
        timeout=60,
    )
    return ChatHuggingFace(llm=endpoint)




GROQ = "Groq/GPT-OSS 20B"
MODELS.append(GROQ)
if getenv("GROQ_ONLY") == "1":
    MODELS = [GROQ]

def build_groq():
    from langchain_groq import ChatGroq
    path = Path(__file__).resolve().parents[1] / ".env"
    key = (getenv("GROQ_API_KEY") or dotenv_values(
        path, encoding="utf-8-sig", interpolate=False
    ).get("GROQ_API_KEY") or "").strip()
    if not key:
        raise SetupError("Set GROQ_API_KEY in .env to use Groq.")
    return ChatGroq(model="openai/gpt-oss-20b", api_key=key, timeout=60, max_retries=0)

