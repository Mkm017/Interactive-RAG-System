from __future__ import annotations

import time
from typing import Any, Generator

import google.generativeai as genai
from loguru import logger

from app.config.settings import get_settings
from app.llm.models import (
    Citation,
    LLMRequest,
    LLMResponse,
)
from app.retrieval.models import RetrievedChunk


class GeminiService:
    def __init__(
        self,
        max_retries: int = 3,
        backoff_seconds: float = 2.0,
    ) -> None:
        self.settings = get_settings()
        self.model = self.settings.llm_model
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        genai.configure(api_key=self.settings.gemini_api_key)
        self.client = genai.GenerativeModel(model_name=self.model)
        logger.info(f"Initialized Gemini with model: {self.model}")

    def generate(self, request: LLMRequest) -> LLMResponse:
        system_prompt, user_prompt = self._build_prompts(request)
        contents = []
        if system_prompt:
            contents.append({"role": "user", "parts": [system_prompt]})
            contents.append({"role": "model", "parts": ["Understood."]})
        contents.append({"role": "user", "parts": [user_prompt]})
        for attempt in range(self.max_retries):
            try:
                response = self.client.generate_content(
                    contents=contents,
                    generation_config=genai.types.GenerationConfig(
                        max_output_tokens=request.max_tokens,
                        temperature=request.temperature,
                        top_p=request.top_p,
                    ),
                )
                answer = response.text or ""
                usage = {
                    "prompt_tokens": response.usage_metadata.prompt_token_count if response.usage_metadata else 0,
                    "completion_tokens": response.usage_metadata.candidates_token_count if response.usage_metadata else 0,
                    "total_tokens": response.usage_metadata.total_token_count if response.usage_metadata else 0,
                }
                citations: list[Citation] = []
                if request.include_citations and request.context_chunks:
                    citations = self._extract_citations(answer, request.context_chunks)
                return LLMResponse(
                    answer=answer,
                    citations=citations,
                    model=self.model,
                    usage=usage,
                )
            except Exception as e:
                wait_time = self.backoff_seconds * (2**attempt)
                logger.warning(f"Gemini attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                else:
                    raise RuntimeError(f"Gemini failed: {e}")

    def generate_stream(self, request: LLMRequest) -> Generator[str, None, None]:
        system_prompt, user_prompt = self._build_prompts(request)
        contents = []
        if system_prompt:
            contents.append({"role": "user", "parts": [system_prompt]})
            contents.append({"role": "model", "parts": ["Understood."]})
        contents.append({"role": "user", "parts": [user_prompt]})
        for attempt in range(self.max_retries):
            try:
                response = self.client.generate_content(
                    contents=contents,
                    generation_config=genai.types.GenerationConfig(
                        max_output_tokens=request.max_tokens,
                        temperature=request.temperature,
                        top_p=request.top_p,
                    ),
                    stream=True,
                )
                for chunk in response:
                    yield chunk.text or ""
                return
            except Exception as e:
                wait_time = self.backoff_seconds * (2**attempt)
                logger.warning(f"Gemini stream attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                else:
                    raise RuntimeError(f"Gemini stream failed: {e}")

    def generate_from_chunks(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        include_citations: bool = True,
    ) -> LLMResponse:
        context_chunks = []
        for chunk in chunks:
            context_chunks.append({
                "chunk_id": chunk.chunk_id,
                "text": chunk.text,
                "parent_chunk_id": chunk.parent_chunk_id,
                "document_id": chunk.metadata.get("document_id", ""),
                "filename": chunk.metadata.get("filename", ""),
                "score": chunk.score,
            })
        return self.generate(LLMRequest(query=query, context_chunks=context_chunks, include_citations=include_citations))

    def generate_from_chunks_stream(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        include_citations: bool = True,
    ) -> Generator[dict[str, Any], None, None]:
        context_chunks = []
        for chunk in chunks:
            context_chunks.append({
                "chunk_id": chunk.chunk_id,
                "text": chunk.text,
                "parent_chunk_id": chunk.parent_chunk_id,
                "document_id": chunk.metadata.get("document_id", ""),
                "filename": chunk.metadata.get("filename", ""),
                "score": chunk.score,
            })
        
        citations = []
        if include_citations and context_chunks:
            for chunk in context_chunks:
                filename = chunk.get("filename", "Unknown")
                citations.append({
                    "chunk_id": chunk.get("chunk_id", ""),
                    "filename": filename,
                    "text": chunk.get("text", ""),
                    "relevance_score": chunk.get("score", 0.0),
                })
        yield {"event": "citations", "citations": citations}

        request = LLMRequest(
            query=query,
            context_chunks=context_chunks,
            include_citations=include_citations,
        )
        
        try:
            for text_chunk in self.generate_stream(request):
                yield {"event": "content", "text": text_chunk}
        except Exception as e:
            yield {"event": "error", "error": str(e)}
            return

        yield {
            "event": "done",
            "model": self.model,
        }

    def _build_prompts(self, request: LLMRequest) -> tuple[str, str]:
        system_prompt = request.system_prompt or (
            "You are a precise, factual AI assistant. "
            "Answer using ONLY the provided context. "
            "If the context lacks information, say so clearly. "
            "Do not make up information. "
            "Format the answer professionally with clear Markdown (use headings (###), bullet points (-), and bold key terms where appropriate for a structured and clean UX)."
        )
        if request.include_citations and request.context_chunks:
            system_prompt += " Include citations as [Source: filename] after statements."
        context_text = self._format_context(request.context_chunks)
        user_prompt = f"""## Context Documents

{context_text}

## Question

{request.query}

## Instructions
- Answer based ONLY on the context above
- Structure the response with clear headings, bullet points, and bold terms where appropriate to ensure an excellent visual layout
- Be concise, professional, and accurate"""
        return system_prompt, user_prompt

    @staticmethod
    def _format_context(context_chunks: list[dict[str, Any]]) -> str:
        if not context_chunks:
            return "No context provided."
        parts = []
        for i, chunk in enumerate(context_chunks, 1):
            filename = chunk.get("filename", "Unknown")
            text = chunk.get("text", "")
            parts.append(f"[Doc {i}: {filename}]\n{text}\n")
        return "\n".join(parts)

    @staticmethod
    def _extract_citations(answer: str, context_chunks: list[dict[str, Any]]) -> list[Citation]:
        seen: set[str] = set()
        citations = []
        for chunk in context_chunks:
            filename = chunk.get("filename", "Unknown")
            if filename in seen:
                continue
            if filename.lower() in answer.lower():
                seen.add(filename)
                citations.append(Citation(
                    chunk_id=chunk.get("chunk_id", ""),
                    document_id=chunk.get("document_id", ""),
                    filename=filename,
                    text=chunk.get("text", "")[:300],
                    relevance_score=chunk.get("score", 0.0),
                ))
        return citations