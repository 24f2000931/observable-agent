import secrets


# --------------------------------------------------
# HEX GENERATORS
# --------------------------------------------------

def generate_trace_id() -> str:
    """
    Generates a 32-character lowercase hexadecimal trace ID.

    Example:
    4bf92f3577b34da6a3ce929d0e0e4736
    """

    trace_id = secrets.token_hex(16)

    # Prevent an all-zero trace ID.
    if trace_id == ("0" * 32):
        return generate_trace_id()

    return trace_id


def generate_span_id() -> str:
    """
    Generates a 16-character lowercase hexadecimal span ID.

    Example:
    00f067aa0ba902b7
    """

    span_id = secrets.token_hex(8)

    # Prevent an all-zero span ID.
    if span_id == ("0" * 16):
        return generate_span_id()

    return span_id


# --------------------------------------------------
# TRACEPARENT HELPERS
# --------------------------------------------------

def build_traceparent(
    trace_id: str,
    span_id: str,
) -> str:
    """
    Builds a valid W3C traceparent header.

    Format:
    00-<trace-id>-<span-id>-01
    """

    return f"00-{trace_id}-{span_id}-01"


def generate_traceparent() -> str:
    """
    Generates an entirely new traceparent.
    """

    trace_id = generate_trace_id()
    span_id = generate_span_id()

    return build_traceparent(
        trace_id,
        span_id,
    )


# --------------------------------------------------
# TRACEPARENT PARSING
# --------------------------------------------------

def parse_traceparent(
    traceparent: str,
) -> tuple[str, str] | None:
    """
    Parses a W3C traceparent header.

    Returns:
        (trace_id, span_id)

    Returns None if invalid.
    """

    try:
        parts = traceparent.split("-")

        if len(parts) != 4:
            return None

        version = parts[0]
        trace_id = parts[1]
        span_id = parts[2]

        if version != "00":
            return None

        if len(trace_id) != 32:
            return None

        if len(span_id) != 16:
            return None

        return (
            trace_id,
            span_id,
        )

    except Exception:
        return None


# --------------------------------------------------
# CONTEXT CREATION
# --------------------------------------------------

def create_new_trace_context() -> dict[str, str]:
    """
    Creates a fresh trace context.

    Returns:
    {
        "trace_id": "...",
        "span_id": "...",
        "traceparent": "..."
    }
    """

    trace_id = generate_trace_id()
    span_id = generate_span_id()

    return {
        "trace_id": trace_id,
        "span_id": span_id,
        "traceparent": build_traceparent(
            trace_id,
            span_id,
        ),
    }


# --------------------------------------------------
# CLIENT SPAN HELPERS
# --------------------------------------------------

def new_client_traceparent(
    trace_id: str,
) -> tuple[str, str]:
    """
    Creates a new CLIENT span ID while
    preserving the existing trace ID.

    Returns:
        (span_id, traceparent)
    """

    span_id = generate_span_id()

    traceparent = build_traceparent(
        trace_id,
        span_id,
    )

    return (
        span_id,
        traceparent,
    )