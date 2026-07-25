from pathlib import Path
from typing import Any
import hashlib
import json


# ----------------------------------------
# STORAGE LOCATION
# ----------------------------------------

BASE_DIR = Path("data")
RUNS_DIR = BASE_DIR / "runs"

RUNS_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------------------
# RUN FILE HELPERS
# ----------------------------------------

def get_run_path(run_id: str) -> Path:
    """
    Returns the path of the JSON file for a run.
    """

    return RUNS_DIR / f"{run_id}.json"


def run_exists(run_id: str) -> bool:
    """
    Checks whether a run already exists.
    """

    return get_run_path(run_id).exists()


# ----------------------------------------
# SAVE / LOAD OPERATIONS
# ----------------------------------------

def save_run(run_id: str, data: dict[str, Any]) -> None:
    """
    Saves a run state to disk.
    """

    path = get_run_path(run_id)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False,
        )


def load_run(run_id: str) -> dict[str, Any] | None:
    """
    Loads the JSON state of a run.
    """

    path = get_run_path(run_id)

    if not path.exists():
        return None

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


# ----------------------------------------
# DELETE OPERATION (OPTIONAL)
# ----------------------------------------

def delete_run(run_id: str) -> None:
    """
    Deletes a stored run.
    Useful during local testing.
    """

    path = get_run_path(run_id)

    if path.exists():
        path.unlink()


# ----------------------------------------
# HASH HELPERS
# ----------------------------------------

def sha256_hash(data: Any) -> str:
    """
    Generates a SHA-256 hash of any JSON-serializable object.
    """

    serialized = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


# ----------------------------------------
# REQUEST HASHING
# ----------------------------------------

def request_hash(request_body: dict[str, Any]) -> str:
    """
    Hash for replay detection.
    """

    return sha256_hash(request_body)


def receipt_hash(receipt_body: dict[str, Any]) -> str:
    """
    Hash for receipt replay detection.
    """

    return sha256_hash(receipt_body)


# ----------------------------------------
# COMPACT JSON
# ----------------------------------------

def compact_sorted_json(data: Any) -> str:
    """
    Returns compact key-sorted JSON.

    Required for approval argument digests.
    """

    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


# ----------------------------------------
# APPROVAL DIGEST
# ----------------------------------------

def approval_digest(arguments: dict[str, Any]) -> str:
    """
    Generates the SHA-256 digest of
    compact sorted JSON arguments.
    """

    compact_json = compact_sorted_json(arguments)

    return hashlib.sha256(
        compact_json.encode("utf-8")
    ).hexdigest()