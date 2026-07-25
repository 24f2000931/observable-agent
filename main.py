# main.py

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from models import (
    IncidentRequest,
    ReceiptRequest,
)

from storage import (
    save_run,
    load_run,
    run_exists,
    request_hash,
    receipt_hash,
)

from planner import (
    build_diagnosis,
    build_dispatches,
)

from telemetry import (
    build_server_span,
    build_agent_span,
    build_model_span,
    wrap_otlp,
)

from validators import (
    validate_profile,
    validate_run_id,
    is_request_replay,
    has_request_conflict,
    is_receipt_replay,
    has_receipt_conflict,
)

from state_machine import (
    process_outcomes,
    process_approvals,
    finalize_run_state,
    build_waiting_response,
    build_final_response,
)

# --------------------------------------------------
# FASTAPI APP
# --------------------------------------------------

app = FastAPI(
    title="GA5 Incident Response Agent",
    version="2.0.0",
)


# --------------------------------------------------
# ROOT ROUTE (OPTIONAL)
# --------------------------------------------------

@app.get("/")
def root():

    return {
        "message": "GA5 Incident Agent is running."
    }

# --------------------------------------------------
# POST /v2/incidents
# --------------------------------------------------


@app.post("/v2/incidents")
def create_incident(
    incident_request: IncidentRequest,
):

    # --------------------------------------
    # BASIC VALIDATION
    # --------------------------------------

    if not validate_profile(
        incident_request.profile,
    ):
        raise HTTPException(
            status_code=400,
            detail="Unsupported profile.",
        )

    if not validate_run_id(
        incident_request.runId,
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid run ID.",
        )

    request_dict = (
        incident_request.model_dump()
    )

    run_id = incident_request.runId

    # --------------------------------------
    # REPLAY CHECK
    # --------------------------------------

    if run_exists(run_id):

        if is_request_replay(
            run_id,
            request_dict,
        ):

            stored_state = load_run(
                run_id,
            )

            return JSONResponse(
                status_code=200,
                content=stored_state,
            )

        if has_request_conflict(
            run_id,
            request_dict,
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Same runId with "
                    "different content."
                ),
            )

    # --------------------------------------
    # BUILD DIAGNOSIS
    # --------------------------------------

    diagnosis = build_diagnosis(
        incident_request,
    )

    evidence_ids = (
        diagnosis["evidence"]
    )

    dispatches = build_dispatches(
        incident_request,
        evidence_ids,
    )

    # --------------------------------------
    # BUILD BASIC OTLP TRACE
    # --------------------------------------

    trace_id, server_span_id, server_span = (
        build_server_span(
            incident_request.runId,
            incident_request.publicMarker,
        )
    )

    agent_span_id, agent_span = (
        build_agent_span(
            trace_id,
            server_span_id,
            incident_request.runId,
            incident_request.publicMarker,
        )
    )

    model_span = build_model_span(
        trace_id,
        agent_span_id,
        incident_request.runId,
        incident_request.publicMarker,
    )

    otlp = wrap_otlp(
        [
            server_span,
            agent_span,
            model_span,
        ]
    )

    # --------------------------------------
    # BUILD INITIAL STATE
    # --------------------------------------

    state = {
        "runId": run_id,
        "status": "waiting",

        "requestHash":
            request_hash(
                request_dict
            ),

        "receiptHashes": {},

        "diagnosis":
            diagnosis,

        "chosenEffect":
            None,

        "suppressed": [],

        "actionLog":
            dispatches.copy(),

        "receiptLog": [],

        "dispatches":
            dispatches,

        "approvals": [],

        "otlp":
            otlp,
    }

    # --------------------------------------
    # SAVE STATE
    # --------------------------------------

    save_run(
        run_id,
        state,
    )

    # --------------------------------------
    # RETURN WAITING RESPONSE
    # --------------------------------------

    response = build_waiting_response(
        state,
    )

    return JSONResponse(
        status_code=200,
        content=response,
    )

# --------------------------------------------------
# POST /v2/incidents/{runId}/receipts
# --------------------------------------------------


@app.post("/v2/incidents/{run_id}/receipts")
def process_receipt(
    run_id: str,
    receipt_request: ReceiptRequest,
):

    # --------------------------------------
    # RUN MUST EXIST
    # --------------------------------------

    if not run_exists(run_id):

        raise HTTPException(
            status_code=404,
            detail="Run ID not found.",
        )

    state = load_run(run_id)

    receipt_dict = (
        receipt_request.model_dump()
    )

    receipt_id = (
        receipt_request.receiptId
    )

    # --------------------------------------
    # RECEIPT REPLAY CHECK
    # --------------------------------------

    if is_receipt_replay(
        run_id,
        receipt_id,
        receipt_dict,
    ):
        return JSONResponse(
            status_code=200,
            content=state,
        )

    # --------------------------------------
    # RECEIPT CONFLICT CHECK
    # --------------------------------------

    if has_receipt_conflict(
        run_id,
        receipt_id,
        receipt_dict,
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "Same receiptId with "
                "different content."
            ),
        )

    # --------------------------------------
    # STORE RECEIPT HASH
    # --------------------------------------

    receipt_hashes = state.get(
        "receiptHashes",
        {},
    )

    receipt_hashes[
        receipt_id
    ] = receipt_hash(
        receipt_dict
    )

    state[
        "receiptHashes"
    ] = receipt_hashes

    # --------------------------------------
    # PROCESS TOOL OUTCOMES
    # --------------------------------------

    if receipt_request.outcomes:

        outcome_dicts = [
            outcome.model_dump()
            for outcome in receipt_request.outcomes
        ]

        state = process_outcomes(
            state,
            receipt_id,
            outcome_dicts,
        )

    # --------------------------------------
    # PROCESS APPROVALS
    # --------------------------------------

    if receipt_request.approvals:

        approval_dicts = [
            approval.model_dump()
            for approval in receipt_request.approvals
        ]

        state = process_approvals(
            state,
            receipt_id,
            approval_dicts,
        )
        
    # --------------------------------------
    # FINALIZE STATE
    # --------------------------------------

    state = finalize_run_state(
        state,
    )

    # --------------------------------------
    # SAVE UPDATED STATE
    # --------------------------------------

    save_run(
        run_id,
        state,
    )

    # --------------------------------------
    # RETURN RESPONSE
    # --------------------------------------

    if state["status"] == "waiting":

        return JSONResponse(
            status_code=200,
            content=build_waiting_response(
                state
            ),
        )

    return JSONResponse(
        status_code=200,
        content=build_final_response(
            state
        ),
    )
# --------------------------------------------------
# GET /v2/incidents/{runId}
# --------------------------------------------------

@app.get("/v2/incidents/{run_id}")
def get_incident(run_id: str):

    # --------------------------------------
    # RUN MUST EXIST
    # --------------------------------------

    if not run_exists(run_id):

        raise HTTPException(
            status_code=404,
            detail="Run ID not found.",
        )

    state = load_run(run_id)

    # --------------------------------------
    # WAITING STATE
    # --------------------------------------

    if state["status"] == "waiting":

        return JSONResponse(
            status_code=200,
            content=build_waiting_response(
                state
            ),
        )

    # --------------------------------------
    # COMPLETED / FAILED STATE
    # --------------------------------------

    return JSONResponse(
        status_code=200,
        content=build_final_response(
            state
        ),
    )