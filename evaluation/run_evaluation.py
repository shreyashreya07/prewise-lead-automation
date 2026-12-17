
import sys
import json
import time
import math
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
)

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.agents.lead_qualifier import qualify_lead
from app.agents.lead_scorer import score_lead
from app.agents.confidence_checker import calculate_confidence
from app.agents.lead_router import route_lead


EVALUATION_DIR = PROJECT_ROOT / "evaluation"
DATASET_PATH = PROJECT_ROOT / "data" / "synthetic_leads.json"

LABELS = ["Hot", "Warm", "Cold"]

QUALIFICATION_FIELDS = [
    "requirement",
    "budget",
    "timeline",
    "decision_maker",
    "location",
]


# --------------------------------------------------
# VALUE COMPARISON
# --------------------------------------------------

def is_missing(value):
    """Handle None and pandas NaN values safely."""

    if value is None:
        return True

    if isinstance(value, float) and math.isnan(value):
        return True

    return False


def values_match(expected, predicted, field):
    """
    Compare expected and predicted extraction values.

    Strings are compared case-insensitively.
    Budgets are compared numerically.
    Boolean values must match exactly.
    """

    expected_missing = is_missing(expected)
    predicted_missing = is_missing(predicted)

    if expected_missing and predicted_missing:
        return True

    if expected_missing or predicted_missing:
        return False

    if field == "budget":
        try:
            return math.isclose(
                float(expected),
                float(predicted),
                rel_tol=0,
                abs_tol=0.01,
            )
        except (TypeError, ValueError):
            return False

    if field == "decision_maker":
        return (
            isinstance(expected, bool)
            and isinstance(predicted, bool)
            and expected == predicted
        )

    if isinstance(expected, str) and isinstance(predicted, str):
        return expected.strip().lower() == predicted.strip().lower()

    return expected == predicted


# --------------------------------------------------
# LOAD DATASET
# --------------------------------------------------

def load_synthetic_leads():
    """Load and validate all 30 synthetic evaluation leads."""

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        leads = json.load(file)

    if not isinstance(leads, list):
        raise ValueError("Dataset must contain a JSON list.")

    if len(leads) != 30:
        raise ValueError(
            f"Expected 30 leads, found {len(leads)}."
        )

    required_fields = {
        "id",
        "category",
        "message",
        "expected",
        "expected_extraction",
    }

    for lead in leads:

        missing = required_fields - lead.keys()

        if missing:
            raise ValueError(
                f"Lead {lead.get('id')} is missing: {missing}"
            )

        if lead["expected"] not in LABELS:
            raise ValueError(
                f"Invalid expected score for lead {lead['id']}"
            )

        expected_extraction = lead["expected_extraction"]

        missing_extraction_fields = (
            set(QUALIFICATION_FIELDS)
            - set(expected_extraction.keys())
        )

        if missing_extraction_fields:
            raise ValueError(
                f"Lead {lead['id']} is missing expected extraction "
                f"fields: {missing_extraction_fields}"
            )

        extra_fields = (
            set(expected_extraction.keys())
            - set(QUALIFICATION_FIELDS)
        )

        if extra_fields:
            raise ValueError(
                f"Lead {lead['id']} contains unknown extraction "
                f"fields: {extra_fields}"
            )

    return leads


# --------------------------------------------------
# DUPLICATE DETECTION
# --------------------------------------------------

def detect_duplicate_leads(leads):
    """
    Evaluate repeated email addresses in the synthetic dataset.

    This is a dataset-level evaluation, not a replacement
    for database duplicate detection.
    """

    seen_emails = set()
    duplicate_results = {}

    for lead in leads:

        email = (lead.get("email") or "").strip().lower()

        is_duplicate = bool(
            email and email in seen_emails
        )

        if email:
            seen_emails.add(email)

        duplicate_results[lead["id"]] = is_duplicate

    return duplicate_results


# --------------------------------------------------
# LEAD EVALUATION
# --------------------------------------------------

def evaluate_leads(leads):
    """Run qualification, scoring, confidence, and routing."""

    results = []

    duplicate_results = detect_duplicate_leads(leads)

    for lead in leads:

        start_time = time.perf_counter()

        qualification = qualify_lead(lead["message"])

        scoring = score_lead(
            qualification,
            email=lead.get("email"),
            phone=lead.get("phone"),
        )

        confidence = calculate_confidence(qualification)

        routing = route_lead(
            score=scoring["score"],
            confidence=confidence,
            message=lead["message"],
        )

        processing_time_ms = (
            time.perf_counter() - start_time
        ) * 1000

        predicted_extraction = {
            field: getattr(qualification, field, None)
            for field in QUALIFICATION_FIELDS
        }

        expected_extraction = lead["expected_extraction"]

        extracted_count = sum(
            not is_missing(value)
            for value in predicted_extraction.values()
        )

        result = {
            "lead_id": lead["id"],
            "category": lead["category"],
            "email": lead.get("email"),

            "expected_score": lead["expected"],
            "predicted_score": scoring["score"],
            "score_points": scoring["score_points"],

            "confidence": confidence,
            "predicted_route": routing["status"],
            "action": routing["action"],

            "extracted_field_count": extracted_count,

            "extraction_completeness": round(
                extracted_count / len(QUALIFICATION_FIELDS),
                2,
            ),

            "duplicate_expected": (
                lead["category"] == "Duplicate"
            ),

            "duplicate_detected": duplicate_results[lead["id"]],

            "processing_time_ms": round(
                processing_time_ms, 3
            ),

            "classification_correct": (
                scoring["score"] == lead["expected"]
            ),
        }

        # Add expected values, predicted values,
        # and correctness for every extraction field.

        for field in QUALIFICATION_FIELDS:

            expected_value = expected_extraction[field]
            predicted_value = predicted_extraction[field]

            result[f"expected_{field}"] = expected_value
            result[f"predicted_{field}"] = predicted_value

            result[f"{field}_correct"] = values_match(
                expected_value,
                predicted_value,
                field,
            )

        result["extraction_exact_match"] = all(
            result[f"{field}_correct"]
            for field in QUALIFICATION_FIELDS
        )

        results.append(result)

    return pd.DataFrame(results)


# --------------------------------------------------
# CLASSIFICATION METRICS
# --------------------------------------------------

def calculate_classification_metrics(df):

    actual = df["expected_score"]
    predicted = df["predicted_score"]

    accuracy = accuracy_score(actual, predicted)

    report = classification_report(
        actual,
        predicted,
        labels=LABELS,
        output_dict=True,
        zero_division=0,
    )

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=LABELS,
    )

    return {
        "accuracy": round(float(accuracy), 4),

        "accuracy_percentage": round(
            float(accuracy * 100), 2
        ),

        "hot_precision": round(
            float(report["Hot"]["precision"]), 4
        ),

        "hot_recall": round(
            float(report["Hot"]["recall"]), 4
        ),

        "hot_f1_score": round(
            float(report["Hot"]["f1-score"]), 4
        ),

        "macro_precision": round(
            float(report["macro avg"]["precision"]), 4
        ),

        "macro_recall": round(
            float(report["macro avg"]["recall"]), 4
        ),

        "macro_f1_score": round(
            float(report["macro avg"]["f1-score"]), 4
        ),

        "weighted_precision": round(
            float(report["weighted avg"]["precision"]), 4
        ),

        "weighted_recall": round(
            float(report["weighted avg"]["recall"]), 4
        ),

        "weighted_f1_score": round(
            float(report["weighted avg"]["f1-score"]), 4
        ),

        "classification_report": report,
        "confusion_matrix": matrix.tolist(),
    }


# --------------------------------------------------
# EXTRACTION METRICS
# --------------------------------------------------

def calculate_extraction_metrics(df):
    """
    Compare extracted qualification values against
    manually labelled expected extraction values.
    """

    total_leads = len(df)
    total_fields = total_leads * len(QUALIFICATION_FIELDS)

    field_metrics = {}

    total_correct_fields = 0
    total_expected_present = 0
    total_predicted_present = 0
    total_exact_matches = 0

    for field in QUALIFICATION_FIELDS:

        correct = int(df[f"{field}_correct"].sum())

        expected_column = f"expected_{field}"
        predicted_column = f"predicted_{field}"

        expected_present = int(
            df[expected_column].apply(
                lambda value: not is_missing(value)
            ).sum()
        )

        predicted_present = int(
            df[predicted_column].apply(
                lambda value: not is_missing(value)
            ).sum()
        )

        true_positives = 0
        false_positives = 0
        false_negatives = 0
        incorrect_values = 0

        for _, row in df.iterrows():

            expected = row[expected_column]
            predicted = row[predicted_column]

            expected_missing = is_missing(expected)
            predicted_missing = is_missing(predicted)

            if not expected_missing and not predicted_missing:

                if values_match(expected, predicted, field):
                    true_positives += 1
                else:
                    incorrect_values += 1

            elif expected_missing and not predicted_missing:
                false_positives += 1

            elif not expected_missing and predicted_missing:
                false_negatives += 1

        precision = (
            true_positives / predicted_present
            if predicted_present else 0
        )

        recall = (
            true_positives / expected_present
            if expected_present else 0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        field_metrics[field] = {
            "correct": correct,
            "incorrect": total_leads - correct,
            "total": total_leads,

            "accuracy": round(
                correct / total_leads, 4
            ) if total_leads else 0,

            "accuracy_percentage": round(
                correct / total_leads * 100, 2
            ) if total_leads else 0,

            "expected_present": expected_present,
            "predicted_present": predicted_present,

            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "incorrect_values": incorrect_values,

            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),

            "has_positive_examples": expected_present > 0,
        }

        total_correct_fields += correct
        total_expected_present += expected_present
        total_predicted_present += predicted_present

    exact_match_count = int(
        df["extraction_exact_match"].sum()
    )

    total_exact_matches = exact_match_count

    overall_field_accuracy = (
        total_correct_fields / total_fields
        if total_fields else 0
    )

    return {
        "total_leads": total_leads,
        "total_fields_evaluated": total_fields,

        "correct_field_values": total_correct_fields,
        "incorrect_field_values": (
            total_fields - total_correct_fields
        ),

        "field_value_accuracy": round(
            overall_field_accuracy, 4
        ),

        "field_value_accuracy_percentage": round(
            overall_field_accuracy * 100, 2
        ),

        "exact_match_leads": total_exact_matches,

        "exact_match_accuracy": round(
            exact_match_count / total_leads, 4
        ) if total_leads else 0,

        "exact_match_accuracy_percentage": round(
            exact_match_count / total_leads * 100, 2
        ) if total_leads else 0,

        "expected_present_fields": total_expected_present,
        "predicted_present_fields": total_predicted_present,

        "field_metrics": field_metrics,

        "interpretation": (
            "Field-value accuracy includes correct null matches. "
            "Exact-match accuracy requires all five fields to match "
            "for an individual lead."
        ),
    }


# --------------------------------------------------
# EXTRACTION ERROR ANALYSIS
# --------------------------------------------------

def create_extraction_error_analysis(df):

    errors = []

    for _, row in df.iterrows():

        for field in QUALIFICATION_FIELDS:

            expected = row[f"expected_{field}"]
            predicted = row[f"predicted_{field}"]

            if values_match(expected, predicted, field):
                continue

            if is_missing(expected):
                error_type = "Unexpected extraction"

            elif is_missing(predicted):
                error_type = "Missing extraction"

            else:
                error_type = "Incorrect extracted value"

            errors.append({
                "lead_id": row["lead_id"],
                "category": row["category"],
                "field": field,
                "expected_value": expected,
                "predicted_value": predicted,
                "error_type": error_type,
                "message": next(
                    lead["message"]
                    for lead in CURRENT_LEADS
                    if lead["id"] == row["lead_id"]
                ),
            })

    return pd.DataFrame(
        errors,
        columns=[
            "lead_id",
            "category",
            "field",
            "expected_value",
            "predicted_value",
            "error_type",
            "message",
        ],
    )


# --------------------------------------------------
# DUPLICATE METRICS
# --------------------------------------------------

def calculate_duplicate_metrics(df):

    actual = df["duplicate_expected"]
    predicted = df["duplicate_detected"]

    correct = int((actual == predicted).sum())
    total = len(df)

    true_positives = int((actual & predicted).sum())
    false_positives = int((~actual & predicted).sum())
    false_negatives = int((actual & ~predicted).sum())

    precision = (
        true_positives / (true_positives + false_positives)
        if true_positives + false_positives else 0
    )

    recall = (
        true_positives / (true_positives + false_negatives)
        if true_positives + false_negatives else 0
    )

    return {
        "correct": correct,
        "total": total,

        "accuracy": round(
            correct / total, 4
        ) if total else 0,

        "precision": round(precision, 4),
        "recall": round(recall, 4),

        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }


# --------------------------------------------------
# CATEGORY METRICS
# --------------------------------------------------

def create_category_summary(df):

    return (
        df.groupby("category")
        .agg(
            total_leads=("lead_id", "count"),
            correct_predictions=("classification_correct", "sum"),
            average_confidence=("confidence", "mean"),
            average_processing_time_ms=("processing_time_ms", "mean"),
            average_extraction_completeness=(
                "extraction_completeness", "mean"
            ),
            exact_extraction_matches=(
                "extraction_exact_match", "sum"
            ),
        )
        .reset_index()
        .assign(
            accuracy_percentage=lambda data: (
                data["correct_predictions"]
                / data["total_leads"] * 100
            ).round(2)
        )
    )


# --------------------------------------------------
# SAVE EVALUATION FILES
# --------------------------------------------------

def save_evaluation_results(
    df,
    metrics,
    duplicate_metrics,
    extraction_metrics,
    extraction_errors,
):

    EVALUATION_DIR.mkdir(exist_ok=True)

    results_path = EVALUATION_DIR / "evaluation_results.csv"
    matrix_path = EVALUATION_DIR / "confusion_matrix.csv"
    json_path = EVALUATION_DIR / "evaluation_report.json"
    text_path = EVALUATION_DIR / "evaluation_report.txt"
    category_path = EVALUATION_DIR / "category_summary.csv"
    error_path = EVALUATION_DIR / "error_analysis.csv"
    extraction_summary_path = (
        EVALUATION_DIR / "extraction_accuracy.csv"
    )
    extraction_error_path = (
        EVALUATION_DIR / "extraction_error_analysis.csv"
    )

    # Detailed lead results
    df.to_csv(results_path, index=False)

    # Classification confusion matrix
    matrix_df = pd.DataFrame(
        metrics["confusion_matrix"],
        index=["Actual Hot", "Actual Warm", "Actual Cold"],
        columns=[
            "Predicted Hot",
            "Predicted Warm",
            "Predicted Cold",
        ],
    )

    matrix_df.to_csv(matrix_path)

    # Category summary
    category_summary = create_category_summary(df)
    category_summary.to_csv(category_path, index=False)

    # Classification errors
    classification_errors = df[
        df["expected_score"] != df["predicted_score"]
    ]

    classification_errors.to_csv(error_path, index=False)

    # Extraction field summary
    extraction_summary = pd.DataFrame([
        {
            "field": field,
            **values,
        }
        for field, values in extraction_metrics[
            "field_metrics"
        ].items()
    ])

    extraction_summary.to_csv(
        extraction_summary_path,
        index=False,
    )

    # Extraction errors
    extraction_errors.to_csv(
        extraction_error_path,
        index=False,
    )

    total = len(df)

    workflow_metrics = {
        "total_leads": total,

        "correct_classifications": int(
            df["classification_correct"].sum()
        ),

        "incorrect_classifications": int(
            (~df["classification_correct"]).sum()
        ),

        "average_processing_time_ms": round(
            float(df["processing_time_ms"].mean()), 3
        ),

        "average_extraction_completeness": round(
            float(df["extraction_completeness"].mean()), 4
        ),

        "route_distribution": {
            str(key): int(value)
            for key, value in df["predicted_route"]
            .value_counts().items()
        },

        "duplicate_evaluation": duplicate_metrics,
    }

    limitations = [
        "This report evaluates the deterministic rule-based baseline.",
        "It does not represent live LLM extraction performance.",
        "Extraction completeness measures populated fields, not extraction accuracy.",
        "Expected extraction values are manually labelled synthetic ground truth.",
        "The dataset contains no positive location examples, so location extraction capability is not established.",
        "Processing time measures local workflow execution, not external API latency.",
        "Duplicate evaluation uses repeated email addresses in this synthetic dataset.",
        "This script does not measure real follow-up delivery or meeting bookings.",
        "API cost is not measured by this offline evaluation.",
        "The small synthetic dataset does not establish production performance.",
    ]

    # Full machine-readable report
    report = {
        "evaluation_name": "Prewise Lead Automation",

        "evaluation_type": "Deterministic rule-based baseline",

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "model": {
            "provider": "None",
            "name": "Deterministic rule-based baseline",
            "live_llm_evaluation": False,
        },

        "dataset": {
            "total_leads": total,

            "categories": {
                str(key): int(value)
                for key, value in df["category"]
                .value_counts().items()
            },
        },

        "classification_metrics": metrics,

        "extraction_metrics": extraction_metrics,

        "workflow_metrics": workflow_metrics,

        "limitations": limitations,
    }

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, default=str)

    # Human-readable report
    with open(text_path, "w", encoding="utf-8") as file:

        file.write("PREWISE LEAD AUTOMATION EVALUATION REPORT\n")
        file.write("=" * 50 + "\n\n")

        file.write("Evaluation type: Rule-based baseline\n")
        file.write(f"Generated: {report['generated_at']}\n")
        file.write(f"Total leads: {total}\n\n")

        file.write("CLASSIFICATION PERFORMANCE\n")
        file.write("-" * 38 + "\n")

        file.write(
            f"Accuracy: {metrics['accuracy_percentage']}%\n"
        )

        file.write(
            f"Hot precision: {metrics['hot_precision']}\n"
        )

        file.write(
            f"Hot recall: {metrics['hot_recall']}\n"
        )

        file.write(
            f"Hot F1-score: {metrics['hot_f1_score']}\n"
        )

        file.write(
            f"Macro F1-score: {metrics['macro_f1_score']}\n"
        )

        file.write(
            f"Weighted F1-score: {metrics['weighted_f1_score']}\n\n"
        )

        file.write("EXTRACTION ACCURACY\n")
        file.write("-" * 38 + "\n")

        file.write(
            f"Field-value accuracy: "
            f"{extraction_metrics['field_value_accuracy_percentage']}%\n"
        )

        file.write(
            f"Exact-match accuracy: "
            f"{extraction_metrics['exact_match_accuracy_percentage']}%\n"
        )

        file.write(
            f"Correct field values: "
            f"{extraction_metrics['correct_field_values']}/"
            f"{extraction_metrics['total_fields_evaluated']}\n"
        )

        file.write(
            f"Incorrect field values: "
            f"{extraction_metrics['incorrect_field_values']}\n"
        )

        file.write(
            f"Leads with all five fields correct: "
            f"{extraction_metrics['exact_match_leads']}/{total}\n\n"
        )

        file.write("FIELD-BY-FIELD EXTRACTION RESULTS\n")
        file.write("-" * 38 + "\n")

        for field, values in extraction_metrics[
            "field_metrics"
        ].items():

            file.write(
                f"{field}: "
                f"{values['accuracy_percentage']}% "
                f"({values['correct']}/{values['total']})\n"
            )

            file.write(
                f"  Precision: {values['precision']}, "
                f"Recall: {values['recall']}, "
                f"F1: {values['f1_score']}\n"
            )

        file.write("\nDUPLICATE DETECTION\n")
        file.write("-" * 38 + "\n")

        file.write(
            f"Duplicate accuracy: "
            f"{duplicate_metrics['accuracy'] * 100:.2f}%\n"
        )

        file.write(
            f"Duplicate precision: {duplicate_metrics['precision']}\n"
        )

        file.write(
            f"Duplicate recall: {duplicate_metrics['recall']}\n\n"
        )

        file.write("WORKFLOW PERFORMANCE\n")
        file.write("-" * 38 + "\n")

        file.write(
            f"Average processing time: "
            f"{workflow_metrics['average_processing_time_ms']} ms\n"
        )

        file.write(
            f"Average extraction completeness: "
            f"{workflow_metrics['average_extraction_completeness']}\n\n"
        )

        file.write("CATEGORY-WISE RESULTS\n")
        file.write("-" * 38 + "\n")

        file.write(category_summary.to_string(index=False))
        file.write("\n\n")

        file.write("CLASSIFICATION ERRORS\n")
        file.write("-" * 38 + "\n")

        if classification_errors.empty:
            file.write("No incorrect classifications.\n")
        else:
            for _, row in classification_errors.iterrows():
                file.write(
                    f"Lead {row['lead_id']}: "
                    f"Expected {row['expected_score']}, "
                    f"predicted {row['predicted_score']}\n"
                )

        file.write("\nEXTRACTION ERRORS\n")
        file.write("-" * 38 + "\n")

        if extraction_errors.empty:
            file.write("No extraction errors.\n")
        else:
            for _, row in extraction_errors.iterrows():
                file.write(
                    f"Lead {row['lead_id']} | "
                    f"{row['field']} | "
                    f"{row['error_type']} | "
                    f"Expected: {row['expected_value']} | "
                    f"Predicted: {row['predicted_value']}\n"
                )

        file.write("\nLIMITATIONS\n")
        file.write("-" * 38 + "\n")

        for limitation in limitations:
            file.write(f"- {limitation}\n")

    return {
        "results": results_path,
        "confusion_matrix": matrix_path,
        "json_report": json_path,
        "text_report": text_path,
        "category_summary": category_path,
        "classification_errors": error_path,
        "extraction_accuracy": extraction_summary_path,
        "extraction_errors": extraction_error_path,
    }


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    global CURRENT_LEADS

    print("\n==============================================")
    print("       PREWISE LEAD AUTOMATION EVALUATION")
    print("==============================================")

    leads = load_synthetic_leads()
    CURRENT_LEADS = leads

    print("\nDataset loaded successfully.")
    print("Total synthetic leads:", len(leads))
    print("Expected extraction labels: validated")

    print("\nRunning rule-based evaluation...")

    df = evaluate_leads(leads)

    metrics = calculate_classification_metrics(df)

    extraction_metrics = calculate_extraction_metrics(df)

    extraction_errors = create_extraction_error_analysis(df)

    duplicate_metrics = calculate_duplicate_metrics(df)

    # Classification report
    print("\n========== CLASSIFICATION REPORT ==========\n")

    print(
        classification_report(
            df["expected_score"],
            df["predicted_score"],
            labels=LABELS,
            zero_division=0,
        )
    )

    print(
        "Overall Classification Accuracy:",
        metrics["accuracy_percentage"],
        "%",
    )

    # Extraction report
    print("\n========== EXTRACTION ACCURACY ==========")

    print(
        "Field-value accuracy:",
        extraction_metrics["field_value_accuracy_percentage"],
        "%",
    )

    print(
        "Exact-match accuracy:",
        extraction_metrics["exact_match_accuracy_percentage"],
        "%",
    )

    print(
        "Correct field values:",
        extraction_metrics["correct_field_values"],
        "/",
        extraction_metrics["total_fields_evaluated"],
    )

    print("\n========== FIELD-BY-FIELD RESULTS ==========")

    for field, values in extraction_metrics[
        "field_metrics"
    ].items():

        print(
            f"{field}: "
            f"{values['accuracy_percentage']}% "
            f"({values['correct']}/{values['total']})"
        )

    # Duplicate report
    print("\n========== DUPLICATE DETECTION ==========")

    print(
        "Duplicate Accuracy:",
        duplicate_metrics["accuracy"] * 100,
        "%",
    )

    print("Duplicate Precision:", duplicate_metrics["precision"])
    print("Duplicate Recall:", duplicate_metrics["recall"])

    # Confusion matrix
    print("\n========== CONFUSION MATRIX ==========\n")

    print(
        pd.DataFrame(
            metrics["confusion_matrix"],
            index=["Actual Hot", "Actual Warm", "Actual Cold"],
            columns=[
                "Predicted Hot",
                "Predicted Warm",
                "Predicted Cold",
            ],
        )
    )

    # Extraction errors
    print("\n========== EXTRACTION ERROR ANALYSIS ==========\n")

    if extraction_errors.empty:
        print("No extraction errors.")
    else:
        print(extraction_errors.to_string(index=False))

    # Save reports
    saved_files = save_evaluation_results(
        df,
        metrics,
        duplicate_metrics,
        extraction_metrics,
        extraction_errors,
    )

    # Final summary
    print("\n========== EVALUATION SUMMARY ==========")

    print("Total leads:", len(df))

    print(
        "Classification accuracy:",
        metrics["accuracy_percentage"],
        "%",
    )

    print(
        "Extraction field accuracy:",
        extraction_metrics["field_value_accuracy_percentage"],
        "%",
    )

    print(
        "Extraction exact-match accuracy:",
        extraction_metrics["exact_match_accuracy_percentage"],
        "%",
    )

    print("\n========== GENERATED FILES ==========")

    for name, path in saved_files.items():
        print(f"{name}: {path}")

    print("\nEvaluation completed successfully.")


if __name__ == "__main__":
    CURRENT_LEADS = []
    main()
