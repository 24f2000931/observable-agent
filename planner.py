import re
import uuid
from typing import Any
from trace_utils import generate_traceparent
from models import IncidentRequest


# -----------------------------------------
# EVIDENCE EXTRACTION
# -----------------------------------------


def extract_evidence_ids(transcript: str) -> list[str]:
    """
    Extract evidence IDs from transcript lines.

    Example:
    [ev_123] CPU usage exceeded 95%

    returns:
    ["ev_123"]
    """

    evidence = re.findall(r"\[(.*?)\]", transcript)

    if len(evidence) >= 4:
        return evidence[:4]

    if len(evidence) >= 2:
        return evidence

    return evidence


# -----------------------------------------
# ROOT CAUSE SELECTION
# -----------------------------------------


def choose_root_cause(
    allowed_root_causes: list[str],
) -> str:
    """
    Placeholder planner.

    Later you can replace this with an AI model.
    """

    if not allowed_root_causes:
        return "unknown"

    return allowed_root_causes[0]


# -----------------------------------------
# DIAGNOSTIC TOOL SELECTION
# -----------------------------------------


def select_diagnostics(
    incident_request: IncidentRequest,
) -> list[dict[str, Any]]:
    """
    Picks diagnostics from the tool catalog.
    """

    max_tools = incident_request.policy.maximumDiagnostics

    diagnostics = []

    for tool in incident_request.toolCatalog:

        if len(diagnostics) >= max_tools:
            break

        # Skip effect tools.
        if tool.name in incident_request.policy.effectTools:
            continue

        diagnostics.append(
            {
                "toolName": tool.name,
                "arguments": {},
            }
        )

    return diagnostics


# -----------------------------------------
# ID GENERATORS
# -----------------------------------------


def generate_id() -> str:
    """
    Generates an opaque ID.
    """

    return uuid.uuid4().hex


# -----------------------------------------
# TRACEPARENT GENERATOR
# -----------------------------------------


# -----------------------------------------
# BUILD DIAGNOSIS
# -----------------------------------------


def build_diagnosis(
    incident_request: IncidentRequest,
) -> dict[str, Any]:

    evidence = extract_evidence_ids(
        incident_request.incident.transcript
    )

    root_cause = choose_root_cause(
        incident_request.incident.allowedRootCauses
    )

    return {
        "rootCause": root_cause,
        "evidence": evidence,
    }


# -----------------------------------------
# BUILD DISPATCHES
# -----------------------------------------


def build_dispatches(
    incident_request: IncidentRequest,
    evidence_ids: list[str],
) -> list[dict[str, Any]]:

    dispatches = []

    diagnostics = select_diagnostics(
        incident_request
    )

    for tool in diagnostics:

        action_id = generate_id()
        call_id = generate_id()

        dispatches.append(
            {
                "actionId": action_id,
                "callId": call_id,
                "phase": "diagnostic",
                "toolName": tool["toolName"],
                "arguments": tool["arguments"],
                "evidence": evidence_ids[:1],
                "attempt": 1,
                "traceparent": generate_traceparent(),
            }
        )

    return dispatches