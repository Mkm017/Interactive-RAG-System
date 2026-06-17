from __future__ import annotations

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.services.pipeline import RAGPipeline

sample_dir = Path("data/sample")
pipeline = RAGPipeline()

for file_path in sample_dir.glob("*"):
    if file_path.suffix.lower() in (".txt", ".pdf"):
        print(f"Ingesting: {file_path.name}")
        result = pipeline.ingest_document(file_path)
        print(f"  Parents: {result.statistics.parent_chunks}, Children: {result.statistics.child_chunks}")

stats = pipeline.get_stats()
print(f"\nTotal in DB: {stats['points_count']} points")