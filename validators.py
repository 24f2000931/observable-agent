# validators.py

from typing import Any

from storage import (
    load_run,
    request_hash,
    receipt_hash,
)


SUPPORTED_PROFILE = "ga5-incident-agent/v2"


# --------------------------------------------------
# PROFILE VALIDATION
# --------------------------------------------------


def validate_profile(profile: str) -> bool:
    """
    Checks whether the incoming profile is supported.
    """

    return profile == SUPPORTED_PROFILE


# --------------------------------------------------
# RUN ID VALIDATION
# --------------------------------------------------


def validate_run_id(run_id: str) -> bool:
    """
    Basic validation for run IDs.
    """

    if not isinstance(run_id, str):
        return False

    if len(run_id.strip()) == 0:
        return False

    return True


# --------------------------------------------------
# REQUEST REPLAY CHECK
# --------------------------------------------------


def is_request_replay(
    run_id: str,
    incoming_request: dict[str, Any],
) -> bool:
    """
    Returns True if the request is identical
    to the previously stored request.
    """

    state = load_run(run_id)

    if state is None:
        return False

    stored_hash = (
        state.get("requestHash")
    )

    if stored_hash is None:
        return False

    return (
        stored_hash
        == request_hash(incoming_request)
    )


# --------------------------------------------------
# REQUEST CONFLICT CHECK
# --------------------------------------------------


def has_request_conflict(
    run_id: str,
    incoming_request: dict[str, Any],
) -> bool:
    """
    Same runId but different content.
    """

    state = load_run(run_id)

    if state is None:
        return False

    stored_hash = (
        state.get("requestHash")
    )

    if stored_hash is None:
        return False

    return (
        stored_hash
        != request_hash(incoming_request)
    )


# --------------------------------------------------
# RECEIPT REPLAY CHECK
# --------------------------------------------------


def is_receipt_replay(
    run_id: str,
    receipt_id: str,
    receipt_body: dict[str, Any],
) -> bool:

    state = load_run(run_id)

    if state is None:
        return False

    receipt_hashes = (
        state.get("receiptHashes", {})
    )

    if receipt_id not in receipt_hashes:
        return False

    return (
        receipt_hashes[receipt_id]
        == receipt_hash(receipt_body)
    )


# --------------------------------------------------
# RECEIPT CONFLICT CHECK
# --------------------------------------------------


def has_receipt_conflict(
    run_id: str,
    receipt_id: str,
    receipt_body: dict[str, Any],
) -> bool:

    state = load_run(run_id)

    if state is None:
        return False

    receipt_hashes = (
        state.get("receiptHashes", {})
    )

    if receipt_id not in receipt_hashes:
        return False

    return (
        receipt_hashes[receipt_id]
        != receipt_hash(receipt_body)
    )


# --------------------------------------------------
# DIAGNOSTIC LIMIT CHECK
# --------------------------------------------------


def validate_maximum_diagnostics(
    dispatches: list[dict],
    maximum: int,
) -> bool:

    return len(dispatches) <= maximum


# --------------------------------------------------
# EFFECT TOOL CHECK
# --------------------------------------------------


def is_effect_tool(
    tool_name: str,
    effect_tools: list[str],
) -> bool:

    return tool_name in effect_tools


# --------------------------------------------------
# APPROVAL REQUIRED CHECK
# --------------------------------------------------


def approval_required(
    tool_name: str,
    approval_tools: list[str],
) -> bool:

    return tool_name in approval_tools


# --------------------------------------------------
# ACTION ID VALIDATION
# --------------------------------------------------


def validate_action_id(
    action_id: str,
) -> bool:

    return (
        isinstance(action_id, str)
        and len(action_id) >= 8
    )


# --------------------------------------------------
# CALL ID VALIDATION
# --------------------------------------------------


def validate_call_id(
    call_id: str,
) -> bool:

    return (
        isinstance(call_id, str)
        and len(call_id) >= 8
    )


# --------------------------------------------------
# ATTEMPT VALIDATION
# --------------------------------------------------


def validate_attempt(
    attempt: int,
) -> bool:

    return attempt >= 1


# --------------------------------------------------
# SENSITIVE DATA CHECK
# --------------------------------------------------


def contains_sensitive_data(
    payload: dict[str, Any],
    forbidden_keys: list[str],
) -> bool:
    """
    Recursively checks for forbidden keys.
    """

    if isinstance(payload, dict):

        for key, value in payload.items():

            if key in forbidden_keys:
                return True

            if contains_sensitive_data(
                value,
                forbidden_keys,
            ):
                return True

    elif isinstance(payload, list):

        for item in payload:

            if contains_sensitive_data(
                item,
                forbidden_keys,
            ):
                return True

    return False


# --------------------------------------------------
# TERMINAL STATE CHECK
# --------------------------------------------------


def is_terminal_state(
    status: str,
) -> bool:

    return status in (
        "completed",
        "failed",
    )