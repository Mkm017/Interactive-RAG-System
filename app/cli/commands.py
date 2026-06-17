from __future__ import annotations

import argparse
import sys
from pathlib import Path

from loguru import logger

from app.services.pipeline import RAGPipeline


def setup_logging(verbose: bool = False) -> None:
    logger.remove()
    level = "DEBUG" if verbose else "INFO"
    logger.add(
        sys.stderr,
        level=level,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    )


def ingest_command(args: argparse.Namespace) -> None:
    setup_logging(args.verbose)
    pipeline = RAGPipeline()
    file_path = Path(args.file)
    if not file_path.exists():
        logger.error(f"File not found: {file_path}")
        sys.exit(1)
    result = pipeline.ingest_document(file_path)
    print(f"\nDocument ingested successfully:")
    print(f"  ID: {result.document_id}")
    print(f"  Parent chunks: {result.statistics.parent_chunks}")
    print(f"  Child chunks: {result.statistics.child_chunks}")
    print(f"  Total tokens: {result.statistics.total_tokens}")


def query_command(args: argparse.Namespace) -> None:
    setup_logging(args.verbose)
    pipeline = RAGPipeline()
    response = pipeline.query(
        question=args.question,
        top_k=args.top_k,
        final_k=args.final_k,
    )
    print(f"\nQuestion: {args.question}\n")
    print(f"Answer:\n{response.answer}\n")
    if response.citations:
        print("Citations:")
        for i, citation in enumerate(response.citations, 1):
            print(f"  [{i}] {citation.filename} (score: {citation.relevance_score:.3f})")
            print(f"      {citation.text[:150]}...")
    print(f"\nModel: {response.model}")
    print(f"Tokens: {response.usage.get('total_tokens', 0)}")


def stats_command(args: argparse.Namespace) -> None:
    setup_logging(args.verbose)
    pipeline = RAGPipeline()
    info = pipeline.get_stats()
    print(f"\nVector Database Stats:")
    print(f"  Collection: {info['name']}")
    print(f"  Points: {info['points_count']}")
    print(f"  Vectors: {info['vectors_count']}")
    print(f"  Vector size: {info['config']['vector_size']}")
    print(f"  Distance: {info['config']['distance']}")


def chat_command(args: argparse.Namespace) -> None:
    setup_logging(args.verbose)
    pipeline = RAGPipeline()
    try:
        records, _ = pipeline.qdrant_service.client.scroll(
            collection_name=pipeline.qdrant_service.config.collection_name,
            limit=10000,
            with_payload=True,
            with_vectors=False,
        )
    except Exception:
        records = []
    
    filenames = set()
    for r in records:
        if r.payload and "filename" in r.payload:
            filenames.add(r.payload["filename"])
            
    sorted_filenames = sorted(list(filenames))
    
    print("\n=============================================")
    print("      Welcome to the Interactive RAG Chat")
    print("=============================================")
    
    selected_filename = None
    
    if not sorted_filenames:
        print("\nNo documents found in the database.")
        print("Please ingest a document first.")
    else:
        print("\nSelect the document to query:")
        for idx, filename in enumerate(sorted_filenames, 1):
            print(f"  [{idx}] {filename}")
            
    print("  [i] Ingest a new document")
    print("  [q] Quit")
    
    choice = input("\nEnter choice: ").strip().lower()
    if choice == "q":
        print("Goodbye!")
        return
    elif choice == "i":
        file_path_str = input("Enter path to file: ").strip().replace('"', '').replace("'", "")
        if not file_path_str:
            print("Invalid path. Exiting.")
            return
        file_path = Path(file_path_str)
        if not file_path.exists():
            print(f"File not found: {file_path}")
            return
        try:
            print(f"Ingesting {file_path.name}...")
            result = pipeline.ingest_document(file_path)
            print(f"Ingested successfully (ID: {result.document_id})")
            selected_filename = file_path.name
        except Exception as e:
            print(f"Ingestion failed: {e}")
            return
    elif choice.isdigit():
        choice_idx = int(choice)
        if 1 <= choice_idx <= len(sorted_filenames):
            selected_filename = sorted_filenames[choice_idx - 1]
        else:
            print("Invalid selection. Exiting.")
            return
    else:
        print("Invalid choice. Exiting.")
        return
    
    print(f"\n---> Querying Target Document: {selected_filename}")
    print("--- (Type 'exit', 'quit', or 'back' to stop) ---")
    
    while True:
        try:
            question = input("\nAsk a question: ").strip()
            if not question:
                continue
            if question.lower() in ("exit", "quit", "back"):
                print("Returning or exiting chat. Goodbye!")
                break
            
            print("Thinking...")
            stream = pipeline.query_stream(
                question=question,
                filter_filename=selected_filename,
            )
            
            citations = []
            answer_started = False
            
            for event in stream:
                if event.get("event") == "citations":
                    citations = event.get("citations", [])
                elif event.get("event") == "content":
                    if not answer_started:
                        print("\nAnswer:")
                        answer_started = True
                    sys.stdout.write(event.get("text", ""))
                    sys.stdout.flush()
                elif event.get("event") == "error":
                    print(f"\nStream error: {event.get('error')}")
            
            print()  # Final newline after stream ends
            
            if citations:
                print("\nCitations:")
                seen_snippets = set()
                idx = 1
                for c in citations:
                    text_snippet = c.get("text", "").strip()
                    if not text_snippet:
                        continue
                    snippet_sig = text_snippet[:50]
                    if snippet_sig in seen_snippets:
                        continue
                    seen_snippets.add(snippet_sig)
                    
                    filename = c.get("filename", "Unknown")
                    score = c.get("relevance_score", 0.0)
                    print(f"  [{idx}] {filename} (score: {score:.3f})")
                    snippet_preview = text_snippet[:150].replace("\n", "\n      ")
                    print(f"      {snippet_preview}...")
                    idx += 1
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"\nAn error occurred: {e}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Production RAG Platform CLI",
        prog="rag",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    ingest_parser = subparsers.add_parser("ingest", help="Ingest a document")
    ingest_parser.add_argument("file", help="Path to document file")
    ingest_parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    ingest_parser.set_defaults(func=ingest_command)

    query_parser = subparsers.add_parser("query", help="Query the RAG platform")
    query_parser.add_argument("question", help="Question to ask")
    query_parser.add_argument("-k", "--top-k", type=int, default=20, help="Top K chunks (default: 20)")
    query_parser.add_argument("-f", "--final-k", type=int, default=5, help="Final K after dedup (default: 5)")
    query_parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    query_parser.set_defaults(func=query_command)

    stats_parser = subparsers.add_parser("stats", help="Show vector database stats")
    stats_parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    stats_parser.set_defaults(func=stats_command)

    chat_parser = subparsers.add_parser("chat", help="Start an interactive chat session")
    chat_parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    chat_parser.set_defaults(func=chat_command)

    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        sys.exit(0)
    args.func(args)


if __name__ == "__main__":
    main()