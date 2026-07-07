from pathlib import Path

from app.services.pipeline import RAGPipeline


class RAGEvaluationAdapter:
    def __init__(self, document_path: Path) -> None:
        self.document_path = document_path

        if not self.document_path.exists():
            raise FileNotFoundError(
                f"Evaluation document not found: "
                f"{self.document_path}"
            )

        self.pipeline = RAGPipeline()

    def run(
        self,
        question: str,
        source_document: str | None = None,
    ) -> dict:
        return self.pipeline.query_for_evaluation(
            question=question,
            top_k=20,
            final_k=5,
            filter_filename=source_document,
        )