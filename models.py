from typing import Any
from pydantic import BaseModel, Field
from pydantic import BaseModel


# --------------------------------------------------
# INCIDENT REQUEST MODELS
# --------------------------------------------------


class SensitiveData(BaseModel):
    accessToken: str | None = None
    privateNote: str | None = None


class IncidentData(BaseModel):
    incidentId: str
    title: str
    service: str
    severity: str
    transcript: str
    allowedRootCauses: list[str]


class ToolCatalogItem(BaseModel):
    name: str
    description: str
    inputSchema: dict[str, Any]


class PolicyData(BaseModel):
    maximumDiagnostics: int
    effectTools: list[str]
    approvalRequiredFor: list[str]
    doNotExport: list[str]


class IncidentRequest(BaseModel):
    profile: str
    runId: str
    agentName: str
    publicMarker: str
    sensitive: SensitiveData
    incident: IncidentData
    toolCatalog: list[ToolCatalogItem]
    policy: PolicyData


# --------------------------------------------------
# DIAGNOSIS
# --------------------------------------------------


class Diagnosis(BaseModel):
    rootCause: str
    evidence: list[str]


# --------------------------------------------------
# DISPATCH MODELS
# --------------------------------------------------


class Dispatch(BaseModel):
    actionId: str
    callId: str
    phase: str
    toolName: str
    arguments: dict[str, Any]
    evidence: list[str]
    attempt: int
    traceparent: str


# --------------------------------------------------
# APPROVAL MODELS
# --------------------------------------------------


class ApprovalRequest(BaseModel):
    approvalId: str
    actionId: str
    toolName: str
    argumentsDigest: str


class ApprovalReceipt(BaseModel):
    approvalId: str
    decision: str
    nonce: str


# --------------------------------------------------
# RECEIPT MODELS
# --------------------------------------------------


class Outcome(BaseModel):
    actionId: str
    callId: str
    attempt: int

    status: int

    resultClass: str | None = None
    nonce: str | None = None

    errorType: str | None = None


class ReceiptRequest(BaseModel):
    receiptId: str

    outcomes: list[Outcome] | None = None
    approvals: list[ApprovalReceipt] | None = None


# --------------------------------------------------
# ACTION LOG
# --------------------------------------------------


class ActionLogEntry(BaseModel):
    actionId: str
    callId: str
    phase: str
    toolName: str
    arguments: dict[str, Any]
    evidence: list[str]
    attempt: int
    traceparent: str


# --------------------------------------------------
# RECEIPT LOG
# --------------------------------------------------


class ReceiptLogEntry(BaseModel):
    receiptId: str

    actionId: str | None = None
    callId: str | None = None

    attempt: int | None = None
    status: int | None = None

    resultClass: str | None = None
    nonce: str | None = None

    approvalId: str | None = None
    decision: str | None = None


# --------------------------------------------------
# OTLP MODEL
# --------------------------------------------------


class OTLPData(BaseModel):
    resourceSpans: list[dict[str, Any]]


# --------------------------------------------------
# STORED RUN STATE
# --------------------------------------------------


class RunState(BaseModel):
    runId: str
    status: str

    diagnosis: Diagnosis | None = None

    chosenEffect: str | None = None

    suppressed: list[str] = Field(default_factory=list)
    actionLog: list[dict[str, Any]] = Field(default_factory=list)
    receiptLog: list[dict[str, Any]] = Field(default_factory=list)
    dispatches: list[dict[str, Any]] = Field(default_factory=list)
    approvals: list[dict[str, Any]] = Field(default_factory=list)
    otlp: dict[str, Any] = Field(default_factory=dict)