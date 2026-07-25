# telemetry.py

from typing import Any

from trace_utils import (generate_trace_id,generate_span_id)

# --------------------------------------------------
# SPAN KINDS
# --------------------------------------------------

SPAN_KIND_INTERNAL = 1
SPAN_KIND_SERVER = 2
SPAN_KIND_CLIENT = 3


# --------------------------------------------------
# STATUS HELPERS
# --------------------------------------------------

def unset_status() -> dict:
    return {}


def ok_status() -> dict:
    return {
        "code": 1
    }


def error_status() -> dict:
    return {
        "code": 2
    }


# --------------------------------------------------
# COMMON ATTRIBUTES
# --------------------------------------------------

def common_attributes(
    run_id: str,
    public_marker: str,
) -> list[dict]:

    return [
        {
            "key": "ga5.run.id",
            "value": {
                "stringValue": run_id
            }
        },
        {
            "key": "ga5.public.marker",
            "value": {
                "stringValue": public_marker
            }
        },
    ]


# --------------------------------------------------
# ATTRIBUTE HELPERS
# --------------------------------------------------

def string_attribute(
    key: str,
    value: str,
) -> dict:

    return {
        "key": key,
        "value": {
            "stringValue": value
        },
    }


def int_attribute(
    key: str,
    value: int,
) -> dict:

    return {
        "key": key,
        "value": {
            "intValue": value
        },
    }


# --------------------------------------------------
# SPAN CREATION
# --------------------------------------------------

def build_span(
    name: str,
    trace_id: str,
    span_id: str,
    kind: int,
    attributes: list[dict] | None = None,
    parent_span_id: str | None = None,
    status: dict | None = None,
) -> dict:

    span = {
        "traceId": trace_id,
        "spanId": span_id,
        "name": name,
        "kind": kind,
        "attributes": attributes or [],
    }

    if parent_span_id:
        span["parentSpanId"] = parent_span_id

    if status:
        span["status"] = status

    return span


# --------------------------------------------------
# SERVER SPAN
# --------------------------------------------------

def build_server_span(
    run_id: str,
    public_marker: str,
) -> tuple[str, str, dict]:

    trace_id = generate_trace_id()
    span_id = generate_span_id()

    attrs = common_attributes(
        run_id,
        public_marker,
    )

    span = build_span(
        name="POST /v2/incidents",
        trace_id=trace_id,
        span_id=span_id,
        kind=SPAN_KIND_SERVER,
        attributes=attrs,
    )

    return trace_id, span_id, span


# --------------------------------------------------
# AGENT SPAN
# --------------------------------------------------

def build_agent_span(
    trace_id: str,
    parent_span_id: str,
    run_id: str,
    public_marker: str,
) -> tuple[str, dict]:

    span_id = generate_span_id()

    attrs = common_attributes(
        run_id,
        public_marker,
    )

    span = build_span(
        name="invoke_agent",
        trace_id=trace_id,
        span_id=span_id,
        kind=SPAN_KIND_INTERNAL,
        attributes=attrs,
        parent_span_id=parent_span_id,
    )

    return span_id, span


# --------------------------------------------------
# MODEL SPAN
# --------------------------------------------------

def build_model_span(
    trace_id: str,
    parent_span_id: str,
    run_id: str,
    public_marker: str,
) -> dict:

    span_id = generate_span_id()

    attrs = common_attributes(
        run_id,
        public_marker,
    )

    attrs.append(
        string_attribute(
            "gen_ai.operation.name",
            "chat",
        )
    )

    attrs.append(
        string_attribute(
            "gen_ai.request.model",
            "gpt-4o-mini",
        )
    )

    return build_span(
        name="chat incident-plan",
        trace_id=trace_id,
        span_id=span_id,
        kind=SPAN_KIND_CLIENT,
        attributes=attrs,
        parent_span_id=parent_span_id,
    )


# --------------------------------------------------
# TOOL SPAN
# --------------------------------------------------

def build_execute_tool_span(
    trace_id: str,
    parent_span_id: str,
    run_id: str,
    public_marker: str,
    action_id: str,
    call_id: str,
    tool_name: str,
) -> tuple[str, dict]:

    span_id = generate_span_id()

    attrs = common_attributes(
        run_id,
        public_marker,
    )

    attrs.extend([
        string_attribute(
            "ga5.action.id",
            action_id,
        ),
        string_attribute(
            "gen_ai.tool.name",
            tool_name,
        ),
        string_attribute(
            "gen_ai.tool.call.id",
            call_id,
        ),
        string_attribute(
            "gen_ai.operation.name",
            "execute_tool",
        ),
    ])

    span = build_span(
        name=f"execute_tool {tool_name}",
        trace_id=trace_id,
        span_id=span_id,
        kind=SPAN_KIND_INTERNAL,
        attributes=attrs,
        parent_span_id=parent_span_id,
    )

    return span_id, span


# --------------------------------------------------
# CLIENT TOOL SPAN
# --------------------------------------------------

def build_client_tool_span(
    trace_id: str,
    parent_span_id: str,
    run_id: str,
    public_marker: str,
    action_id: str,
    attempt: int,
    tool_name: str,
) -> tuple[str, dict]:

    span_id = generate_span_id()

    attrs = common_attributes(
        run_id,
        public_marker,
    )

    attrs.extend([
        string_attribute(
            "ga5.action.id",
            action_id,
        ),
        int_attribute(
            "ga5.attempt",
            attempt,
        ),
        string_attribute(
            "http.request.method",
            "POST",
        ),
        int_attribute(
            "http.request.resend_count",
            attempt - 1,
        ),
    ])

    span = build_span(
        name=f"POST tool/{tool_name}",
        trace_id=trace_id,
        span_id=span_id,
        kind=SPAN_KIND_CLIENT,
        attributes=attrs,
        parent_span_id=parent_span_id,
    )

    return span_id, span


# --------------------------------------------------
# INCIDENT JOIN SPAN
# --------------------------------------------------

def build_join_span(
    trace_id: str,
    parent_span_id: str,
    run_id: str,
    public_marker: str,
) -> dict:

    return build_span(
        name="incident.join",
        trace_id=trace_id,
        span_id=generate_span_id(),
        kind=SPAN_KIND_INTERNAL,
        attributes=common_attributes(
            run_id,
            public_marker,
        ),
        parent_span_id=parent_span_id,
    )


# --------------------------------------------------
# APPROVAL SPAN
# --------------------------------------------------

def build_approval_gate_span(
    trace_id: str,
    parent_span_id: str,
    run_id: str,
    public_marker: str,
    approval_id: str,
) -> dict:

    attrs = common_attributes(
        run_id,
        public_marker,
    )

    attrs.append(
        string_attribute(
            "ga5.approval.id",
            approval_id,
        )
    )

    return build_span(
        name="approval_gate",
        trace_id=trace_id,
        span_id=generate_span_id(),
        kind=SPAN_KIND_INTERNAL,
        attributes=attrs,
        parent_span_id=parent_span_id,
    )


# --------------------------------------------------
# OTLP WRAPPER
# --------------------------------------------------

def wrap_otlp(
    spans: list[dict],
) -> dict:

    return {
        "resourceSpans": [
            {
                "scopeSpans": [
                    {
                        "spans": spans
                    }
                ]
            }
        ]
    }