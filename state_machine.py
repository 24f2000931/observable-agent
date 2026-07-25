# state_machine.py

from copy import deepcopy

from planner import (
    generate_id,
)

from trace_utils import (
    generate_traceparent,
)


# --------------------------------------------------
# DISPATCH HELPERS
# --------------------------------------------------

def find_dispatch(
    dispatches: list[dict],
    action_id: str,
) -> dict | None:
    """
    Finds a dispatch by action ID.
    """

    for dispatch in dispatches:

        if dispatch["actionId"] == action_id:
            return dispatch

    return None


def remove_dispatch(
    dispatches: list[dict],
    action_id: str,
) -> list[dict]:
    """
    Removes a dispatch once completed.
    """

    return [
        dispatch
        for dispatch in dispatches
        if dispatch["actionId"] != action_id
    ]


def update_dispatch_attempt(
    dispatch: dict,
) -> dict:
    """
    Creates the single allowed retry.
    """

    new_dispatch = deepcopy(dispatch)

    new_dispatch["attempt"] += 1

    new_dispatch["traceparent"] = (
        generate_traceparent()
    )

    return new_dispatch


# --------------------------------------------------
# RETRY LOGIC
# --------------------------------------------------

def should_retry(
    status: int,
    attempt: int,
) -> bool:
    """
    Only one retry is allowed for 503.
    """

    return (
        status == 503
        and attempt == 1
    )


def timeout_occurred(
    status: int,
    error_type: str | None,
) -> bool:
    """
    Detect timeout failures.
    """

    return (
        status == 0
        and error_type == "timeout"
    )


# --------------------------------------------------
# EFFECT SUPPRESSION
# --------------------------------------------------

def suppress_effect(
    state: dict,
    reason: str,
) -> None:
    """
    Records a suppressed effect.
    """

    suppressed = state.get(
        "suppressed",
        [],
    )

    suppressed.append(reason)

    state["suppressed"] = suppressed


# --------------------------------------------------
# ACTION LOG HELPERS
# --------------------------------------------------

def add_action_log(
    state: dict,
    dispatch: dict,
) -> None:
    """
    Adds an action dispatch
    to the action log.
    """

    log = state.get(
        "actionLog",
        [],
    )

    log.append(dispatch)

    state["actionLog"] = log


# --------------------------------------------------
# RECEIPT LOG HELPERS
# --------------------------------------------------

def add_receipt_log(
    state: dict,
    receipt_entry: dict,
) -> None:
    """
    Adds a receipt entry
    to the receipt log.
    """

    log = state.get(
        "receiptLog",
        [],
    )

    log.append(receipt_entry)

    state["receiptLog"] = log


# --------------------------------------------------
# TERMINAL STATE HELPERS
# --------------------------------------------------

def mark_completed(
    state: dict,
) -> None:

    state["status"] = "completed"


def mark_failed(
    state: dict,
) -> None:

    state["status"] = "failed"


# --------------------------------------------------
# PENDING WORK CHECK
# --------------------------------------------------

def has_pending_dispatches(
    state: dict,
) -> bool:

    return (
        len(
            state.get(
                "dispatches",
                [],
            )
        )
        > 0
    )


def has_pending_approvals(
    state: dict,
) -> bool:

    return (
        len(
            state.get(
                "approvals",
                [],
            )
        )
        > 0
    )


# --------------------------------------------------
# CLEAR PENDING ITEMS
# --------------------------------------------------

def clear_dispatches(
    state: dict,
) -> None:

    state["dispatches"] = []


def clear_approvals(
    state: dict,
) -> None:

    state["approvals"] = []

# --------------------------------------------------
# OUTCOME RECEIPT PROCESSING
# --------------------------------------------------

def process_outcomes(
    state: dict,
    receipt_id: str,
    outcomes: list[dict],
) -> dict:
    """
    Processes all tool outcome receipts.

    Handles:
    - Successful diagnostics
    - Successful effects
    - 503 retries
    - Timeout failures
    """

    pending_dispatches = state.get(
        "dispatches",
        [],
    )

    updated_dispatches = pending_dispatches.copy()

    for outcome in outcomes:

        action_id = outcome["actionId"]
        call_id = outcome["callId"]
        attempt = outcome["attempt"]

        status = outcome["status"]

        result_class = outcome.get(
            "resultClass",
        )

        nonce = outcome.get(
            "nonce",
        )

        error_type = outcome.get(
            "errorType",
        )

        dispatch = find_dispatch(
            updated_dispatches,
            action_id,
        )

        # Ignore unknown dispatches.
        if dispatch is None:
            continue

        # --------------------------------------
        # RECEIPT LOG ENTRY
        # --------------------------------------

        add_receipt_log(
            state,
            {
                "receiptId": receipt_id,
                "actionId": action_id,
                "callId": call_id,
                "attempt": attempt,
                "status": status,
                "resultClass": result_class,
                "nonce": nonce,
            },
        )

        # --------------------------------------
        # 503 RETRY
        # --------------------------------------

        if should_retry(
            status,
            attempt,
        ):

            retry_dispatch = (
                update_dispatch_attempt(
                    dispatch,
                )
            )

            updated_dispatches = (
                remove_dispatch(
                    updated_dispatches,
                    action_id,
                )
            )

            updated_dispatches.append(
                retry_dispatch
            )

            add_action_log(
                state,
                retry_dispatch,
            )

            continue

        # --------------------------------------
        # TIMEOUT FAILURE
        # --------------------------------------

        if timeout_occurred(
            status,
            error_type,
        ):

            suppress_effect(
                state,
                f"{action_id}_timeout",
            )

            updated_dispatches = (
                remove_dispatch(
                    updated_dispatches,
                    action_id,
                )
            )

            continue

        # --------------------------------------
        # SUCCESSFUL CALL
        # --------------------------------------

        if status == 200:

            updated_dispatches = (
                remove_dispatch(
                    updated_dispatches,
                    action_id,
                )
            )

            continue

        # --------------------------------------
        # OTHER FAILURES
        # --------------------------------------

        updated_dispatches = (
            remove_dispatch(
                updated_dispatches,
                action_id,
            )
        )

    state["dispatches"] = (
        updated_dispatches
    )

    return state

# --------------------------------------------------
# APPROVAL RECEIPT PROCESSING
# --------------------------------------------------

from approval import (
    approval_was_granted,
    approval_was_rejected,
    find_pending_approval,
    remove_pending_approval,
)


def process_approvals(
    state: dict,
    receipt_id: str,
    approvals: list[dict],
) -> dict:
    """
    Processes approval receipts.

    Handles:
    - Approved requests
    - Rejected requests
    - Removal of pending approvals
    """

    pending_approvals = state.get(
        "approvals",
        [],
    )

    updated_approvals = (
        pending_approvals.copy()
    )

    for approval in approvals:

        approval_id = approval["approvalId"]
        decision = approval["decision"]
        nonce = approval["nonce"]

        pending = find_pending_approval(
            approval_id,
            updated_approvals,
        )

        # Ignore invalid approval IDs.
        if pending is None:
            continue

        # --------------------------------------
        # LOG APPROVAL RECEIPT
        # --------------------------------------

        add_receipt_log(
            state,
            {
                "receiptId": receipt_id,
                "approvalId": approval_id,
                "decision": decision,
                "nonce": nonce,
            },
        )

        # --------------------------------------
        # APPROVED
        # --------------------------------------

        if approval_was_granted(
            decision,
        ):

            pending["approved"] = True
            pending["approvalNonce"] = nonce

        # --------------------------------------
        # REJECTED
        # --------------------------------------

        elif approval_was_rejected(
            decision,
        ):

            suppress_effect(
                state,
                f"{approval_id}_rejected",
            )

        # --------------------------------------
        # REMOVE FROM PENDING LIST
        # --------------------------------------

        updated_approvals = (
            remove_pending_approval(
                approval_id,
                updated_approvals,
            )
        )

    state["approvals"] = (
        updated_approvals
    )

    return state

# --------------------------------------------------
# FINAL STATE HELPERS
# --------------------------------------------------

def can_complete_run(
    state: dict,
) -> bool:
    """
    A run can be completed if there are
    no pending dispatches or approvals.
    """

    return (
        not has_pending_dispatches(state)
        and not has_pending_approvals(state)
    )


def should_fail_run(
    state: dict,
) -> bool:
    """
    Determines whether the run should fail.

    Currently, a run is considered failed if:
    - No dispatches are pending.
    - No approvals are pending.
    - No effect tool was chosen.
    """

    if has_pending_dispatches(state):
        return False

    if has_pending_approvals(state):
        return False

    chosen_effect = state.get(
        "chosenEffect"
    )

    return chosen_effect is None


# --------------------------------------------------
# CLEANUP HELPERS
# --------------------------------------------------

def cleanup_completed_state(
    state: dict,
) -> None:
    """
    Removes any remaining pending work.
    """

    clear_dispatches(state)
    clear_approvals(state)


# --------------------------------------------------
# TERMINAL STATE LOGIC
# --------------------------------------------------

def finalize_run_state(
    state: dict,
) -> dict:
    """
    Determines whether the run should
    remain waiting, complete successfully,
    or fail.
    """

    # --------------------------------------
    # STILL WAITING
    # --------------------------------------

    if has_pending_dispatches(state):
        state["status"] = "waiting"
        return state

    if has_pending_approvals(state):
        state["status"] = "waiting"
        return state

    # --------------------------------------
    # FAILED
    # --------------------------------------

    if should_fail_run(state):

        cleanup_completed_state(state)

        mark_failed(state)

        return state

    # --------------------------------------
    # COMPLETED
    # --------------------------------------

    if can_complete_run(state):

        cleanup_completed_state(state)

        mark_completed(state)

        return state

    # --------------------------------------
    # DEFAULT
    # --------------------------------------

    state["status"] = "waiting"

    return state


# --------------------------------------------------
# EFFECT TOOL HELPERS
# --------------------------------------------------

def set_chosen_effect(
    state: dict,
    tool_name: str,
) -> None:
    """
    Stores the selected effect tool.
    """

    state["chosenEffect"] = tool_name


# --------------------------------------------------
# WAITING RESPONSE HELPER
# --------------------------------------------------

def build_waiting_response(
    state: dict,
) -> dict:
    """
    Response for pending work.
    """

    return {
        "runId": state["runId"],
        "status": state["status"],
        "diagnosis": state.get(
            "diagnosis"
        ),
        "dispatches": state.get(
            "dispatches",
            [],
        ),
        "approvals": state.get(
            "approvals",
            [],
        ),
    }


# --------------------------------------------------
# COMPLETED RESPONSE HELPER
# --------------------------------------------------

def build_final_response(
    state: dict,
) -> dict:
    """
    Final response returned when a run
    reaches a terminal state.
    """

    return {
        "runId": state["runId"],
        "status": state["status"],
        "diagnosis": state.get(
            "diagnosis"
        ),
        "chosenEffect": state.get(
            "chosenEffect"
        ),
        "suppressed": state.get(
            "suppressed",
            [],
        ),
        "actionLog": state.get(
            "actionLog",
            [],
        ),
        "receiptLog": state.get(
            "receiptLog",
            [],
        ),
        "dispatches": [],
        "approvals": [],
        "otlp": state.get(
            "otlp",
            {},
        ),
    }