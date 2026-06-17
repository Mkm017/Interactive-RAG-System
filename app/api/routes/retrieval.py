from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.api.dependencies import get_pipeline
from app.schemas.retrieval import (
    CitationResponse,
    QueryRequest,
    QueryResponse,
    StatsResponse,
)
from app.services.pipeline import RAGPipeline

router = APIRouter(tags=["Retrieval"])


@router.post("/query", response_model=QueryResponse)
async def query(
    request: QueryRequest,
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> QueryResponse:
    try:
        response = pipeline.query(
            question=request.question,
            top_k=request.top_k,
            final_k=request.final_k,
            filter_document_id=request.filter_document_id,
            filter_filename=request.filter_filename,
        )
        citations = [
            CitationResponse(
                filename=c.filename,
                text=c.text[:200],
                relevance_score=c.relevance_score,
            )
            for c in response.citations
        ]
        return QueryResponse(
            question=request.question,
            answer=response.answer,
            citations=citations,
            model=response.model,
            usage=response.usage,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query/stream")
async def query_stream(
    request: QueryRequest,
    pipeline: RAGPipeline = Depends(get_pipeline),
):
    async def sse_generator():
        try:
            generator = pipeline.query_stream(
                question=request.question,
                top_k=request.top_k,
                final_k=request.final_k,
                filter_document_id=request.filter_document_id,
                filter_filename=request.filter_filename,
            )
            for event_data in generator:
                yield f"data: {json.dumps(event_data)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'error': str(e)})}\n\n"

    return StreamingResponse(sse_generator(), media_type="text/event-stream")


@router.get("/stats", response_model=StatsResponse)
async def stats(
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> StatsResponse:
    try:
        info = pipeline.get_stats()
        return StatsResponse(
            collection_name=info["name"],
            points_count=info["points_count"],
            vectors_count=info["vectors_count"],
            vector_size=info["config"]["vector_size"],
            distance=info["config"]["distance"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))