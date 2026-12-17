
import sys
import json
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.agents.lead_qualifier import qualify_lead
from app.agents.lead_scorer import score_lead
from app.agents.confidence_checker import calculate_confidence
from app.agents.lead_router import route_lead


DATASET_PATH = PROJECT_ROOT / "data" / "synthetic_leads.json"
CONFIDENCE_THRESHOLD = 0.70


# --------------------------------------------------
# EXISTING INDEPENDENT ROUTER POLICY TESTS
# --------------------------------------------------

POLICY_TEST_CASES = [
    {
        "id": 1,
        "category": "High Confidence Hot",
        "score": "Hot",
        "confidence": 1.0,
        "message": "Normal consultation request.",
        "expected_route": "Qualified",
        "expected_action": "Start consultation booking conversation",
    },
    {
        "id": 2,
        "category": "High Confidence Warm",
        "score": "Warm",
        "confidence": 0.75,
        "message": "Normal follow-up request.",
        "expected_route": "Follow-up",
        "expected_action": "Send personalised follow-up",
    },
    {
        "id": 3,
        "category": "High Confidence Cold",
        "score": "Cold",
        "confidence": 0.75,
        "message": "Normal nurture request.",
        "expected_route": "Nurture",
        "expected_action": "Add lead to nurture process",
    },
    {
        "id": 4,
        "category": "Sensitive + Hot",
        "score": "Hot",
        "confidence": 1.0,
        "message": (
            "I need an ecommerce website. "
            "I want to file a complaint."
        ),
        "expected_route": "Human Review",
        "expected_action": "Escalate to human immediately",
    },
]


# --------------------------------------------------
# EXPECTED ROUTING POLICY
# --------------------------------------------------

ESCALATION_PHRASES = [
    "speak to a human",
    "talk to a person",
    "human support",
    "talk to an agent",
    "speak to an agent",
    "complaint",
    "not satisfied",
    "poor service",
    "legal notice",
    "lawyer",
    "legal action",
    "fraud",
    "abuse",
    "scam",
]


def expected_route_from_labels(score, confidence, message):
    """
    Derive the expected route from independent dataset labels
    and the documented routing policy.

    This function does not use the system's predicted score
    or predicted confidence.
    """

    message_lower = message.lower()

    escalation_detected = any(
        phrase in message_lower
        for phrase in ESCALATION_PHRASES
    )

    if escalation_detected:
        return (
            "Human Review",
            "Escalate to human immediately",
        )

    if confidence < CONFIDENCE_THRESHOLD:
        return (
            "Human Review",
            "Escalate to human immediately",
        )

    if score == "Hot":
        return (
            "Qualified",
            "Start consultation booking conversation",
        )

    if score == "Warm":
        return (
            "Follow-up",
            "Send personalised follow-up",
        )

    return (
        "Nurture",
        "Add lead to nurture process",
    )


# --------------------------------------------------
# DATASET HELPERS
# --------------------------------------------------

def get_lead_id(lead, index):
    return lead.get(
        "id",
        lead.get("lead_id", index + 1),
    )



def get_expected_score(lead):
    score = lead.get(
        "expected",
        lead.get(
            "expected_score",
            lead.get("expected_label"),
        ),
    )

    if not score:
        raise ValueError(
            f"Lead {lead.get('id')} is missing its expected score."
        )

    score = str(score).strip().title()

    if score not in {"Hot", "Warm", "Cold"}:
        raise ValueError(
            f"Invalid expected score '{score}' "
            f"for lead {lead.get('id')}."
        )

    return score



def calculate_expected_confidence(expected_extraction):
    """
    Reproduce the documented confidence completeness rule
    using the manually labelled expected extraction.

    Confidence fields:
    requirement, budget, timeline, decision_maker.

    Location is not included in the current confidence formula.
    """

    required_fields = [
        "requirement",
        "budget",
        "timeline",
        "decision_maker",
    ]

    populated = sum(
        expected_extraction.get(field) is not None
        and expected_extraction.get(field) != ""
        for field in required_fields
    )

    return populated / len(required_fields)


def load_dataset():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic dataset not found: {DATASET_PATH}"
        )

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict):
        data = data.get("leads", [])

    if not isinstance(data, list):
        raise ValueError(
            "Dataset must contain a list of lead records."
        )

    if len(data) != 30:
        raise ValueError(
            f"Expected 30 synthetic leads, found {len(data)}."
        )

    for index, lead in enumerate(data):
        if not isinstance(lead, dict):
            raise ValueError(
                f"Dataset record {index + 1} is not an object."
            )

        if not lead.get("message"):
            raise ValueError(
                f"Lead {get_lead_id(lead, index)} "
                "is missing its message."
            )

        if not isinstance(lead.get("expected_extraction"), dict):
            raise ValueError(
                f"Lead {get_lead_id(lead, index)} "
                "is missing expected_extraction."
            )

        get_expected_score(lead)

    return data


# --------------------------------------------------
# 30-LEAD END-TO-END EVALUATION
# --------------------------------------------------

def evaluate_dataset_routing():

    leads = load_dataset()
    results = []

    for index, lead in enumerate(leads):

        lead_id = get_lead_id(lead, index)
        message = lead["message"]

        # Actual application pipeline
        qualification = qualify_lead(message)

        scoring = score_lead(
            qualification,
            email=lead.get("email"),
            phone=lead.get("phone"),
        )

        confidence = calculate_confidence(qualification)

        routing = route_lead(
            score=scoring["score"],
            confidence=confidence,
            message=message,
        )

        # Independent expected values from dataset labels
        expected_score = get_expected_score(lead)

        expected_confidence = calculate_expected_confidence(
            lead["expected_extraction"]
        )

        expected_route, expected_action = expected_route_from_labels(
            score=expected_score,
            confidence=expected_confidence,
            message=message,
        )

        route_correct = (
            routing["status"] == expected_route
        )

        action_correct = (
            routing["action"] == expected_action
        )

        results.append({
            "test_id": lead_id,
            "test_type": "dataset_integration",
            "category": lead.get(
                "category",
                lead.get("lead_category", "Uncategorised"),
            ),

            "expected_score": expected_score,
            "predicted_score": scoring["score"],
            "score_points": scoring["score_points"],

            "expected_confidence": round(
                expected_confidence, 4
            ),
            "predicted_confidence": round(
                confidence, 4
            ),

            "expected_route": expected_route,
            "predicted_route": routing["status"],

            "expected_action": expected_action,
            "predicted_action": routing["action"],

            "route_correct": route_correct,
            "action_correct": action_correct,

            "overall_correct": (
                route_correct and action_correct
            ),

            "handover": routing.get("handover", False),
            "escalation_category": routing.get(
                "escalation_category"
            ),

            "score_reason": scoring.get("reason", ""),
            "reason": routing.get("reason", ""),
        })

    return results


# --------------------------------------------------
# INDEPENDENT ROUTER POLICY EVALUATION
# --------------------------------------------------

def evaluate_policy_routing():

    results = []

    for case in POLICY_TEST_CASES:

        routing = route_lead(
            score=case["score"],
            confidence=case["confidence"],
            message=case["message"],
        )

        route_correct = (
            routing["status"] == case["expected_route"]
        )

        action_correct = (
            routing["action"] == case["expected_action"]
        )

        results.append({
            "test_id": f"POLICY-{case['id']}",
            "test_type": "policy",
            "category": case["category"],

            "expected_score": case["score"],
            "predicted_score": case["score"],
            "score_points": None,

            "expected_confidence": case["confidence"],
            "predicted_confidence": case["confidence"],

            "expected_route": case["expected_route"],
            "predicted_route": routing["status"],

            "expected_action": case["expected_action"],
            "predicted_action": routing["action"],

            "route_correct": route_correct,
            "action_correct": action_correct,

            "overall_correct": (
                route_correct and action_correct
            ),

            "handover": routing.get("handover", False),
            "escalation_category": routing.get(
                "escalation_category"
            ),

            "score_reason": "Controlled policy test",
            "reason": routing.get("reason", ""),
        })

    return results


# --------------------------------------------------
# CATEGORY SUMMARY
# --------------------------------------------------

def create_category_summary(df):

    summary = (
        df.groupby(["test_type", "category"], dropna=False)
        .agg(
            total_cases=("test_id", "count"),
            correct_routes=("route_correct", "sum"),
            correct_actions=("action_correct", "sum"),
            overall_correct=("overall_correct", "sum"),
        )
        .reset_index()
    )

    summary["routing_accuracy_percentage"] = (
        summary["correct_routes"]
        / summary["total_cases"]
        * 100
    ).round(2)

    summary["action_accuracy_percentage"] = (
        summary["correct_actions"]
        / summary["total_cases"]
        * 100
    ).round(2)

    summary["overall_accuracy_percentage"] = (
        summary["overall_correct"]
        / summary["total_cases"]
        * 100
    ).round(2)

    return summary


# --------------------------------------------------
# METRICS
# --------------------------------------------------

def calculate_group_metrics(df):

    total = len(df)

    return {
        "total_cases": total,
        "correct_routes": int(df["route_correct"].sum()),
        "correct_actions": int(df["action_correct"].sum()),
        "overall_correct": int(df["overall_correct"].sum()),
        "incorrect_cases": int(
            total - df["overall_correct"].sum()
        ),

        "routing_accuracy": round(
            float(df["route_correct"].mean()), 4
        ) if total else 0,

        "action_accuracy": round(
            float(df["action_correct"].mean()), 4
        ) if total else 0,

        "overall_accuracy": round(
            float(df["overall_correct"].mean()), 4
        ) if total else 0,
    }


def calculate_metrics(df):

    metrics = calculate_group_metrics(df)

    for test_type in [
        "dataset_integration",
        "policy",
    ]:

        subset = df[df["test_type"] == test_type]

        metrics[test_type] = calculate_group_metrics(subset)

    return metrics


# --------------------------------------------------
# SAVE REPORTS
# --------------------------------------------------

def save_reports(df, metrics):

    output_dir = Path(__file__).resolve().parent
    output_dir.mkdir(exist_ok=True)

    csv_path = output_dir / "routing_evaluation_results.csv"
    json_path = output_dir / "routing_evaluation_report.json"
    text_path = output_dir / "routing_evaluation_report.txt"
    error_path = output_dir / "routing_error_analysis.csv"
    category_path = output_dir / "routing_category_summary.csv"

    df.to_csv(csv_path, index=False)

    errors = df[~df["overall_correct"]].copy()
    errors.to_csv(error_path, index=False)

    category_summary = create_category_summary(df)
    category_summary.to_csv(category_path, index=False)

    dataset_results = metrics["dataset_integration"]
    policy_results = metrics["policy"]

    report = {
        "evaluation_name": "Prewise Routing Evaluation",

        "evaluation_type": (
            "30-lead end-to-end dataset evaluation "
            "plus independent router policy tests"
        ),

        "generated_at": datetime.now(timezone.utc).isoformat(),

        "summary": metrics,

        "category_summary": category_summary.to_dict(
            orient="records"
        ),

        "failure_analysis": errors[
            [
                "test_id",
                "test_type",
                "category",
                "expected_score",
                "predicted_score",
                "expected_route",
                "predicted_route",
                "expected_action",
                "predicted_action",
            ]
        ].to_dict(orient="records"),

        "limitations": [
            "The 30 dataset cases use manually labelled expected scores and expected extraction fields.",
            "Expected routes are derived from expected labels and the documented routing policy.",
            "The dataset is synthetic and does not establish real-world routing accuracy.",
            "Expected confidence is calculated from expected extraction labels using the current field-completeness rule.",
            "Confidence is a field-completeness heuristic, not a calibrated probability.",
            "Policy tests use controlled score and confidence inputs to isolate router behaviour.",
            "Policy tests do not prove that the extraction pipeline naturally generates every score/confidence combination.",
            "The current scoring and confidence design can make high-confidence Cold leads difficult to generate naturally.",
            "Human handover is represented by routing metadata; no real employee notification is sent.",
            "Consultation booking and follow-up delivery are not executed by these routing tests.",
            "The tests do not establish complete detection of every possible sensitive message.",
        ],
    }

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    with open(text_path, "w", encoding="utf-8") as file:

        file.write("PREWISE ROUTING EVALUATION REPORT\n")
        file.write("=" * 50 + "\n\n")

        file.write(f"Generated: {report['generated_at']}\n\n")

        file.write("OVERALL RESULTS\n")
        file.write("-" * 35 + "\n")

        file.write(
            f"Total cases: {metrics['total_cases']}\n"
        )
        file.write(
            f"Correct routes: {metrics['correct_routes']}\n"
        )
        file.write(
            f"Correct actions: {metrics['correct_actions']}\n"
        )
        file.write(
            f"Overall correct: {metrics['overall_correct']}\n"
        )
        file.write(
            f"Overall accuracy: "
            f"{metrics['overall_accuracy'] * 100:.2f}%\n\n"
        )

        file.write("30-LEAD END-TO-END DATASET RESULTS\n")
        file.write("-" * 40 + "\n")

        file.write(
            f"Total: {dataset_results['total_cases']}\n"
        )
        file.write(
            f"Correct routes: {dataset_results['correct_routes']}\n"
        )
        file.write(
            f"Correct actions: {dataset_results['correct_actions']}\n"
        )
        file.write(
            f"Overall correct: {dataset_results['overall_correct']}\n"
        )
        file.write(
            f"Accuracy: "
            f"{dataset_results['overall_accuracy'] * 100:.2f}%\n\n"
        )

        file.write("INDEPENDENT ROUTER POLICY RESULTS\n")
        file.write("-" * 40 + "\n")

        file.write(
            f"Total: {policy_results['total_cases']}\n"
        )
        file.write(
            f"Correct: {policy_results['overall_correct']}\n"
        )
        file.write(
            f"Accuracy: "
            f"{policy_results['overall_accuracy'] * 100:.2f}%\n\n"
        )

        file.write("CATEGORY SUMMARY\n")
        file.write("-" * 35 + "\n")
        file.write(category_summary.to_string(index=False))

        file.write("\n\nFAILURE ANALYSIS\n")
        file.write("-" * 35 + "\n")

        if errors.empty:
            file.write("No routing or action failures.\n")
        else:
            file.write(errors.to_string(index=False))

        file.write("\n\nLIMITATIONS\n")
        for limitation in report["limitations"]:
            file.write(f"- {limitation}\n")

    return {
        "csv": csv_path,
        "json": json_path,
        "text": text_path,
        "errors": error_path,
        "category_summary": category_path,
    }


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("\n==========================================")
    print("       PREWISE ROUTING EVALUATION")
    print("==========================================")

    dataset_results = evaluate_dataset_routing()
    policy_results = evaluate_policy_routing()

    all_results = dataset_results + policy_results

    df = pd.DataFrame(all_results)

    metrics = calculate_metrics(df)

    print("\n========== OVERALL RESULTS ==========\n")

    print("Total cases:", metrics["total_cases"])
    print("Correct routes:", metrics["correct_routes"])
    print("Correct actions:", metrics["correct_actions"])
    print("Overall correct:", metrics["overall_correct"])

    print(
        "Overall accuracy:",
        round(metrics["overall_accuracy"] * 100, 2),
        "%",
    )

    print("\n========== 30-LEAD DATASET RESULTS ==========\n")
    print(metrics["dataset_integration"])

    print("\n========== INDEPENDENT POLICY RESULTS ==========\n")
    print(metrics["policy"])

    print("\n========== INDIVIDUAL RESULTS ==========\n")
    print(df.to_string(index=False))

    print("\n========== CATEGORY SUMMARY ==========\n")
    print(create_category_summary(df).to_string(index=False))

    print("\n========== FAILURE ANALYSIS ==========\n")

    errors = df[~df["overall_correct"]]

    if errors.empty:
        print("No routing or action failures.")
    else:
        print(errors.to_string(index=False))

    saved = save_reports(df, metrics)

    print("\n========== GENERATED FILES ==========\n")

    for name, path in saved.items():
        print(f"{name}: {path}")

    print("\nRouting evaluation completed.")


if __name__ == "__main__":
    main()
