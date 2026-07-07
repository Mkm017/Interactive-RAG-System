import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

SCORES_PATH = RESULTS_DIR / "ragas_scores.csv"
RAW_OUTPUT_PATH = RESULTS_DIR / "rag_outputs.json"
REPORT_PATH = RESULTS_DIR / "analysis_report.txt"

THRESHOLDS = {
    "faithfulness": 0.80,
    "answer_relevancy": 0.75,
    "context_precision": 0.70,
    "context_recall": 0.70,
}


def main() -> None:
    scores = pd.read_csv(SCORES_PATH)

    with RAW_OUTPUT_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:
        raw = json.load(file)

    raw_by_id = {
        row["id"]: row
        for row in raw
    }

    lines: list[str] = []

    lines.append("RAG EVALUATION ANALYSIS")
    lines.append("=" * 72)
    lines.append("")

    lines.append("OVERALL METRICS")
    lines.append("-" * 72)

    for metric, threshold in THRESHOLDS.items():
        average = scores[metric].mean()
        status = "PASS" if average >= threshold else "FAIL"

        lines.append(
            f"{metric:24s} average={average:.4f} "
            f"threshold={threshold:.2f} status={status}"
        )

    lines.append("")
    lines.append("AVERAGES BY CATEGORY")
    lines.append("-" * 72)

    category_means = scores.groupby("category")[
        list(THRESHOLDS.keys())
    ].mean()

    lines.append(category_means.to_string())

    lines.append("")
    lines.append("LOW-SCORING CASES")
    lines.append("-" * 72)

    for metric, threshold in THRESHOLDS.items():
        weak = scores[scores[metric] < threshold]

        lines.append("")
        lines.append(
            f"{metric.upper()} BELOW {threshold:.2f}: "
            f"{len(weak)} case(s)"
        )

        for _, row in weak.iterrows():
            lines.append(
                f"  {row['id']} score={row[metric]:.4f} "
                f"question={row['user_input']}"
            )

    lines.append("")
    lines.append("RETRIEVAL DEBUG DETAILS FOR WEAK CONTEXT CASES")
    lines.append("-" * 72)

    weak_context_ids = set(
        scores.loc[
            (scores["context_precision"] < THRESHOLDS["context_precision"])
            | (scores["context_recall"] < THRESHOLDS["context_recall"]),
            "id",
        ]
    )

    for case_id in sorted(weak_context_ids):
        record = raw_by_id[case_id]

        lines.append("")
        lines.append(f"{case_id}: {record['user_input']}")
        lines.append(f"Answer: {record['response']}")
        lines.append("Retrieved chunks:")

        for index, metadata in enumerate(
            record["retrieval_metadata"],
            start=1,
        ):
            lines.append(
                f"  {index}. score={metadata['score']:.4f} "
                f"chunk_id={metadata['chunk_id']}"
            )

    report = "\n".join(lines)
    REPORT_PATH.write_text(report, encoding="utf-8")

    print(report)
    print(f"\nSaved report to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
