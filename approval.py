import uuid

from storage import approval_digest


# --------------------------------------------------
# APPROVAL ID GENERATOR
# --------------------------------------------------

def generate_approval_id() -> str:
    """
    Generates an opaque approval ID.
    """

    return uuid.uuid4().hex


# --------------------------------------------------
# BUILD APPROVAL REQUEST
# --------------------------------------------------

def build_approval_request(
    action_id: str,
    tool_name: str,
    arguments: dict,
) -> dict:
    """
    Creates an approval request for
    destructive effect tools.
    """

    return {
        "approvalId": generate_approval_id(),
        "actionId": action_id,
        "toolName": tool_name,
        "argumentsDigest": approval_digest(arguments),
    }


# --------------------------------------------------
# APPROVAL DECISION CHECKS
# --------------------------------------------------

def approval_was_granted(
    decision: str,
) -> bool:
    """
    Returns True if the grader approved
    the pending approval request.
    """

    return decision.lower() == "approved"


def approval_was_rejected(
    decision: str,
) -> bool:
    """
    Returns True if the grader rejected
    the approval request.
    """

    return decision.lower() == "rejected"


# --------------------------------------------------
# FIND PENDING APPROVAL
# --------------------------------------------------

def find_pending_approval(
    approval_id: str,
    pending_approvals: list[dict],
) -> dict | None:
    """
    Finds a pending approval by ID.
    """

    for approval in pending_approvals:

        if approval["approvalId"] == approval_id:
            return approval

    return None


# --------------------------------------------------
# VALIDATE APPROVAL RECEIPT
# --------------------------------------------------

def validate_approval_receipt(
    approval_id: str,
    pending_approvals: list[dict],
) -> bool:
    """
    Checks whether the approval request
    actually exists.
    """

    approval = find_pending_approval(
        approval_id,
        pending_approvals,
    )

    return approval is not None


# --------------------------------------------------
# BUILD APPROVED EFFECT DISPATCH
# --------------------------------------------------

def build_approved_effect_dispatch(
    approval_id: str,
    approval_nonce: str,
    action_id: str,
    call_id: str,
    tool_name: str,
    arguments: dict,
    traceparent: str,
) -> dict:
    """
    Creates the actual effect dispatch
    after approval has been granted.
    """

    return {
        "actionId": action_id,
        "callId": call_id,
        "phase": "effect",
        "toolName": tool_name,
        "arguments": arguments,
        "attempt": 1,
        "traceparent": traceparent,
        "approvalId": approval_id,
        "approvalNonce": approval_nonce,
    }


# --------------------------------------------------
# TOOL CHECK
# --------------------------------------------------

def tool_requires_approval(
    tool_name: str,
    approval_required_for: list[str],
) -> bool:
    """
    Checks whether a tool requires approval.
    """

    return tool_name in approval_required_for


# --------------------------------------------------
# REMOVE APPROVAL
# --------------------------------------------------

def remove_pending_approval(
    approval_id: str,
    pending_approvals: list[dict],
) -> list[dict]:
    """
    Removes an approval once processed.
    """

    return [
        approval
        for approval in pending_approvals
        if approval["approvalId"] != approval_id
    ]