import json
import os
import time
from pathlib import Path

import pandas as pd
from datasets import Dataset
from dotenv import load_dotenv


# =========================================================
# PROJECT PATHS AND ENVIRONMENT
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load environment variables from:
# D:\Sysquare\rag-platform\.env
load_dotenv(PROJECT_ROOT / ".env")


# =========================================================
# RAGAS COMPATIBILITY SHIM
#
# IMPORTANT:
# This must run BEFORE importing anything from ragas.
# =========================================================

from evaluation.ragas_compat import (
    install_ragas_vertexai_compat,
)

install_ragas_vertexai_compat()


# =========================================================
# RAGAS IMPORTS
# =========================================================

from ragas import evaluate

from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
)

from ragas.llms import LangchainLLMWrapper

from ragas.embeddings import (
    LangchainEmbeddingsWrapper,
)


# =========================================================
# GEMINI LANGCHAIN INTEGRATION
# =========================================================

from langchain_google_genai import (
    ChatGoogleGenerativeAI,
    GoogleGenerativeAIEmbeddings,
)


# =========================================================
# PROJECT RAG ADAPTER
# =========================================================

from evaluation.rag_adapter import (
    RAGEvaluationAdapter,
)


# =========================================================
# PATH CONFIGURATION
# =========================================================

DOCUMENT_PATH = Path(
    os.getenv(
        "EVAL_DOCUMENT_PATH",
        (
            r"D:\Sysquare\rag-platform\data\sample"
            r"\Anthropic_Claude_Recall_Impact_Report.docx"
        ),
    )
)


DATASET_PATH = (
    PROJECT_ROOT
    / "evaluation"
    / "dataset"
    / "eval_dataset.json"
)


RESULTS_DIR = (
    PROJECT_ROOT
    / "evaluation"
    / "results"
)


RAW_OUTPUT_PATH = (
    RESULTS_DIR
    / "rag_outputs.json"
)


SCORES_PATH = (
    RESULTS_DIR
    / "ragas_scores.csv"
)


SUMMARY_PATH = (
    RESULTS_DIR
    / "summary.json"
)


# =========================================================
# EVALUATION CONFIGURATION
# =========================================================

SELECTED_IDS = {
    "eval_001",
    "eval_009",
    "eval_017",
    "eval_023",
}


RAG_REQUEST_DELAY_SECONDS = 20


# =========================================================
# DATASET LOADING
# =========================================================

def load_test_cases() -> list[dict]:
    """
    Load all manually prepared evaluation cases.
    """

    with DATASET_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def select_test_cases(
    all_test_cases: list[dict],
) -> list[dict]:
    """
    Select only the evaluation cases configured in SELECTED_IDS.

    The order from eval_dataset.json is preserved.
    """

    selected_cases = [
        case
        for case in all_test_cases
        if case["id"] in SELECTED_IDS
    ]

    found_ids = {
        case["id"]
        for case in selected_cases
    }

    missing_ids = SELECTED_IDS - found_ids

    if missing_ids:
        raise ValueError(
            "The following selected evaluation IDs "
            f"were not found in the dataset: "
            f"{sorted(missing_ids)}"
        )

    return selected_cases


# =========================================================
# CHECKPOINT HANDLING
# =========================================================

def load_checkpoint() -> list[dict]:
    """
    Load previously generated RAG outputs.

    Returns an empty list when no checkpoint exists.
    """

    if not RAW_OUTPUT_PATH.exists():
        return []

    try:
        records = json.loads(
            RAW_OUTPUT_PATH.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(records, list):
            print(
                "Checkpoint is not a JSON list. "
                "Starting with an empty checkpoint."
            )
            return []

        return records

    except Exception as exc:
        print(
            f"Could not load checkpoint: {exc}"
        )

        print(
            "Starting with an empty checkpoint."
        )

        return []


def save_checkpoint(
    records: list[dict],
) -> None:
    """
    Save successful RAG outputs immediately.
    """

    RAW_OUTPUT_PATH.write_text(
        json.dumps(
            records,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


# =========================================================
# RAG OUTPUT COLLECTION
# =========================================================

def collect_rag_outputs(
    test_cases: list[dict],
) -> list[dict]:
    """
    Generate answers and collect retrieved contexts.

    Existing completed cases are loaded from the checkpoint
    and skipped.

    The RAG pipeline is only initialized if at least one
    selected case still needs to be generated.
    """

    records = load_checkpoint()

    if records:
        print(
            f"Loaded {len(records)} total completed "
            f"case(s) from checkpoint."
        )


    selected_ids = {
        test_case["id"]
        for test_case in test_cases
    }


    # Remove old checkpoint records that do not belong
    # to the currently selected evaluation subset.
    records = [
        record
        for record in records
        if record.get("id") in selected_ids
    ]


    # Remove duplicate checkpoint entries by ID.
    unique_records_by_id = {}

    for record in records:
        unique_records_by_id[
            record["id"]
        ] = record

    records = list(
        unique_records_by_id.values()
    )


    completed_ids = {
        record["id"]
        for record in records
    }


    pending_cases = [
        case
        for case in test_cases
        if case["id"] not in completed_ids
    ]


    print(
        f"Selected cases: {len(test_cases)}"
    )

    print(
        f"Completed cases: {len(completed_ids)}"
    )

    print(
        f"Pending cases: {len(pending_cases)}"
    )


    # Save the filtered checkpoint so records from older
    # 8-case or 25-case runs do not remain in the file.
    if records:
        save_checkpoint(records)


    if not pending_cases:
        print(
            "\nAll selected RAG cases already exist "
            "in the checkpoint."
        )

        return records


    print(
        "\nInitializing RAG pipeline..."
    )

    adapter = RAGEvaluationAdapter(
        DOCUMENT_PATH
    )


    total = len(test_cases)


    for index, test_case in enumerate(
        test_cases,
        start=1,
    ):
        case_id = test_case["id"]


        if case_id in completed_ids:
            print(
                f"[RAG {index:02d}/{total:02d}] "
                f"{case_id} SKIPPED"
            )

            continue


        print(
            f"[RAG {index:02d}/{total:02d}] "
            f"{case_id}"
        )


        try:
            result = adapter.run(
                question=test_case["question"],
                source_document=test_case[
                    "source_document"
                ],
            )


            record = {
                "id": case_id,

                "category": test_case[
                    "category"
                ],

                "difficulty": test_case[
                    "difficulty"
                ],

                "question": test_case[
                    "question"
                ],

                "answer": result[
                    "answer"
                ],

                "contexts": result[
                    "contexts"
                ],

                "ground_truth": test_case[
                    "reference_answer"
                ],

                "retrieval_metadata": result[
                    "retrieval_metadata"
                ],
            }


            records.append(record)

            completed_ids.add(case_id)


            # Save after every successful question.
            save_checkpoint(records)


            print(
                f"Saved checkpoint: "
                f"{len(records)}/{total}"
            )


        except Exception as exc:
            print(
                f"\nRAG generation failed "
                f"for {case_id}."
            )

            print(
                f"Error: {exc}"
            )

            print(
                "\nThe checkpoint has been preserved."
            )

            print(
                "Run the command again to resume "
                "from completed cases."
            )

            raise


        remaining_pending = [
            case
            for case in test_cases
            if case["id"] not in completed_ids
        ]


        if remaining_pending:
            print(
                f"Waiting "
                f"{RAG_REQUEST_DELAY_SECONDS} seconds "
                f"for API quota..."
            )

            time.sleep(
                RAG_REQUEST_DELAY_SECONDS
            )


    return records


# =========================================================
# BUILD RAGAS DATASET
# =========================================================

def build_ragas_dataset(
    records: list[dict],
) -> Dataset:
    """
    Convert stored RAG outputs into the schema expected
    by Ragas 0.3.x.
    """

    return Dataset.from_dict(
        {
            "question": [
                record["question"]
                for record in records
            ],

            "answer": [
                record["answer"]
                for record in records
            ],

            "contexts": [
                record["contexts"]
                for record in records
            ],

            "ground_truth": [
                record["ground_truth"]
                for record in records
            ],
        }
    )


# =========================================================
# GEMINI EVALUATOR CONFIGURATION
# =========================================================

def get_api_key() -> str:
    """
    Read Gemini API key from supported environment names.
    """

    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )


    if not api_key:
        raise RuntimeError(
            "Gemini API key was not found.\n"
            "\n"
            "Add one of these variables to your .env file:\n"
            "\n"
            "GEMINI_API_KEY=your_key\n"
            "\n"
            "or:\n"
            "\n"
            "GOOGLE_API_KEY=your_key"
        )


    return api_key


def create_evaluator_models(
    api_key: str,
):
    """
    Create Gemini evaluator LLM and embedding wrappers
    for Ragas.
    """

    evaluator_llm = LangchainLLMWrapper(
        ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=api_key,
            temperature=0,
        )
    )


    evaluator_embeddings = (
        LangchainEmbeddingsWrapper(
            GoogleGenerativeAIEmbeddings(
                model=(
                    "models/"
                    "gemini-embedding-001"
                ),
                google_api_key=api_key,
            )
        )
    )


    return (
        evaluator_llm,
        evaluator_embeddings,
    )


# =========================================================
# RAGAS EVALUATION
# =========================================================

def run_ragas_evaluation(
    dataset: Dataset,
    evaluator_llm,
    evaluator_embeddings,
) -> pd.DataFrame:
    """
    Run Ragas metrics one at a time.

    This is safer for low Gemini API quotas and allows
    completed metric results to be saved incrementally.
    """

    metric_configs = [
        (
            "faithfulness",
            faithfulness,
        ),
        (
            "answer_relevancy",
            answer_relevancy,
        ),
        (
            "context_precision",
            context_precision,
        ),
        (
            "context_recall",
            context_recall,
        ),
    ]

    combined_df = None

    for metric_index, (
        metric_name,
        metric,
    ) in enumerate(
        metric_configs,
        start=1,
    ):
        print(
            f"\n{'=' * 60}"
        )

        print(
            f"Running metric "
            f"{metric_index}/"
            f"{len(metric_configs)}: "
            f"{metric_name}"
        )

        print(
            f"{'=' * 60}\n"
        )

        result = evaluate(
            dataset=dataset,

            metrics=[
                metric,
            ],

            llm=evaluator_llm,

            embeddings=evaluator_embeddings,

            raise_exceptions=False,
        )

        metric_df = result.to_pandas()

        if metric_name not in metric_df.columns:
            print(
                f"Warning: {metric_name} "
                f"was not returned."
            )

            continue

        if combined_df is None:
            combined_df = pd.DataFrame(
                index=range(
                    len(metric_df)
                )
            )

        combined_df[
            metric_name
        ] = metric_df[
            metric_name
        ]

        print(
            f"\nCompleted metric: "
            f"{metric_name}"
        )

        print(
            metric_df[
                [
                    metric_name
                ]
            ].to_string(
                index=False
            )
        )

        # Save partial results immediately.
        partial_path = (
            RESULTS_DIR
            / "ragas_scores_partial.csv"
        )

        combined_df.to_csv(
            partial_path,
            index=False,
        )

        print(
            f"\nPartial results saved to:\n"
            f"{partial_path}"
        )

        if metric_index < len(
            metric_configs
        ):
            print(
                "\nWaiting 60 seconds "
                "before next metric..."
            )

            time.sleep(60)

    if combined_df is None:
        raise RuntimeError(
            "No Ragas metrics completed successfully."
        )

    return combined_df

# =========================================================
# RESULT SAVING
# =========================================================

# =========================================================
# RESULT SAVING
# =========================================================

def save_evaluation_results(
    scores_df: pd.DataFrame,
    records: list[dict],
) -> None:
    """
    Add evaluation metadata and save final scores.
    """

    scores_df = scores_df.copy()

    scores_df.insert(
        0,
        "id",
        [
            record["id"]
            for record in records
        ],
    )

    scores_df.insert(
        1,
        "category",
        [
            record["category"]
            for record in records
        ],
    )

    scores_df.insert(
        2,
        "difficulty",
        [
            record["difficulty"]
            for record in records
        ],
    )

    scores_df.to_csv(
        SCORES_PATH,
        index=False,
    )

    metric_columns = [
        "faithfulness",
        "answer_relevancy",
        "context_precision",
        "context_recall",
    ]

    summary = {}

    print("\nAverage metric scores:")

    for metric in metric_columns:

        if metric not in scores_df.columns:
            summary[metric] = None

            print(
                f"{metric:20s}: NOT COMPLETED"
            )

            continue

        metric_series = pd.to_numeric(
            scores_df[metric],
            errors="coerce",
        )

        valid_scores = metric_series.dropna()

        if valid_scores.empty:
            summary[metric] = None

            print(
                f"{metric:20s}: NO VALID SCORES"
            )

            continue

        score = float(valid_scores.mean())

        summary[metric] = score

        print(
            f"{metric:20s}: {score:.4f}"
        )

    SUMMARY_PATH.write_text(
        json.dumps(
            summary,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\nEvaluation complete.")

    print(
        f"\nRaw RAG outputs:\n"
        f"{RAW_OUTPUT_PATH}"
    )

    print(
        f"\nRagas scores:\n"
        f"{SCORES_PATH}"
    )

    print(
        f"\nSummary:\n"
        f"{SUMMARY_PATH}"
    )

# =========================================================
# MAIN
# =========================================================

def main() -> None:

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )


    print(
        f"Evaluation document:\n"
        f"{DOCUMENT_PATH}"
    )


    if not DOCUMENT_PATH.exists():
        raise FileNotFoundError(
            f"Document does not exist: "
            f"{DOCUMENT_PATH}"
        )


    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Evaluation dataset does not exist: "
            f"{DATASET_PATH}"
        )


    # Validate API key before expensive work.
    api_key = get_api_key()


    all_test_cases = load_test_cases()


    test_cases = select_test_cases(
        all_test_cases
    )


    print(
        f"\nLoaded "
        f"{len(test_cases)} "
        f"evaluation cases."
    )


    print(
        "\nCollecting RAG outputs...\n"
    )


    records = collect_rag_outputs(
        test_cases
    )


    if len(records) != len(test_cases):
        raise RuntimeError(
            "RAG output count does not match "
            "selected evaluation case count."
        )


    dataset = build_ragas_dataset(
        records
    )


    print(
        "\nConfiguring Gemini evaluator..."
    )


    (
        evaluator_llm,
        evaluator_embeddings,
    ) = create_evaluator_models(
        api_key
    )


    print(
        "\nRunning Ragas evaluation...\n"
    )


    scores_df = run_ragas_evaluation(
        dataset=dataset,
        evaluator_llm=evaluator_llm,
        evaluator_embeddings=(
            evaluator_embeddings
        ),
    )


    save_evaluation_results(
        scores_df=scores_df,
        records=records,
    )


if __name__ == "__main__":
    main()

