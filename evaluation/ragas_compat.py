import sys
import types

from langchain_google_vertexai import ChatVertexAI


def install_ragas_vertexai_compat() -> None:
    """
    Compatibility shim for Ragas versions that still import:

        langchain_community.chat_models.vertexai.ChatVertexAI

    The actual class now lives in:

        langchain_google_vertexai.ChatVertexAI
    """

    module_name = (
        "langchain_community.chat_models.vertexai"
    )

    if module_name in sys.modules:
        return

    compatibility_module = types.ModuleType(
        module_name
    )

    compatibility_module.ChatVertexAI = (
        ChatVertexAI
    )

    sys.modules[module_name] = (
        compatibility_module
    )