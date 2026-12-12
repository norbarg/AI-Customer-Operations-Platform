import os

from langfuse.openai import AsyncOpenAI

from app.core.config import settings

os.environ["LANGFUSE_PUBLIC_KEY"] = settings.langfuse_public_key
os.environ["LANGFUSE_SECRET_KEY"] = settings.langfuse_secret_key
os.environ["LANGFUSE_BASE_URL"] = settings.langfuse_base_url
os.environ["LANGFUSE_TRACING_ENVIRONMENT"] = settings.langfuse_tracing_environment


openrouter_client = AsyncOpenAI(
    api_key=settings.openrouter_api_key,
    base_url=settings.openrouter_base_url,
)
