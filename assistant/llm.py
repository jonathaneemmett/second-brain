"""Builds the real chat model from settings. Tests use a fake instead."""

from django.conf import settings
from langchain_openrouter import ChatOpenRouter


class ModelNotConfigured(Exception):
    pass


def get_model():
    if not settings.OPENROUTER_API_KEY or not settings.OPENROUTER_MODEL:
        raise ModelNotConfigured("Set OPENROUTER_API_KEY and OPENROUTER_MODEL in .env")
    return ChatOpenRouter(
        api_key=settings.OPENROUTER_API_KEY,
        model=settings.OPENROUTER_MODEL,
        temperature=0,
        max_tokens=1000,
    )
