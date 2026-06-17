from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile, HTTPException

from app.api.dependencies import get_pipeline
from app.schemas.ingestion import IngestionResponse, IngestionError
from app.services.pipeline import RAGPipeline

router = APIRouter(prefix="/ingest", tags=["Ingestion"])

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/file", response_model=IngestionResponse)
async def ingest_file(
    file: UploadFile = File(...),
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> IngestionResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    file_path = UPLOAD_DIR / file.filename
    content = await file.read()
    file_path.write_bytes(content)
    try:
        result = pipeline.ingest_document(file_path)
        return IngestionResponse(
            document_id=result.document_id,
            filename=file.filename,
            parent_chunks=result.statistics.parent_chunks,
            child_chunks=result.statistics.child_chunks,
            total_tokens=result.statistics.total_tokens,
            status="success",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/document/{filename}")
async def delete_document(
    filename: str,
    pipeline: RAGPipeline = Depends(get_pipeline),
):
    try:
        deleted_count = pipeline.qdrant_service.delete_document_by_filename(filename)
        # Re-synchronize the BM25 searcher index with Qdrant chunks
        pipeline.retrieval_service._sync_bm25()
        
        # Delete the raw uploaded file if it exists
        file_path = UPLOAD_DIR / filename
        if file_path.exists():
            file_path.unlink()
            
        return {
            "filename": filename,
            "deleted_chunks": deleted_count,
            "status": "success",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents", response_model=list[str])
async def list_documents(
    pipeline: RAGPipeline = Depends(get_pipeline),
) -> list[str]:
    try:
        collections = pipeline.qdrant_service.client.get_collections()
        names = [c.name for c in collections.collections]
        if pipeline.qdrant_service.config.collection_name not in names:
            return []
            
        scroll_result = pipeline.qdrant_service.client.scroll(
            collection_name=pipeline.qdrant_service.config.collection_name,
            limit=10000,
            with_payload=True,
            with_vectors=False,
        )
        records = scroll_result[0]
        filenames = set()
        for r in records:
            if r.payload and "filename" in r.payload:
                filenames.add(r.payload["filename"])
        return sorted(list(filenames))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))