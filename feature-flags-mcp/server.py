"""ProShop feature-flags MCP server.

Reads and writes backend/features.json. The same file is exposed live by the
ProShop backend at GET /api/feature-flags, so any change made through this
server is visible to the frontend on the next request without a restart.

All writes are atomic (write to .tmp + os.replace) and bump last_modified
to today's date.
"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

FEATURES_PATH = Path(
    os.environ.get(
        "FEATURES_JSON_PATH",
        Path(__file__).resolve().parent.parent / "backend" / "features.json",
    )
)

VALID_STATES = ("Disabled", "Testing", "Enabled")

mcp = FastMCP("feature-flags")


# ---------------------------------------------------------------------------
# File I/O — read on every call, atomic write on every mutation.
# ---------------------------------------------------------------------------

def _read_features() -> dict[str, dict[str, Any]] | dict[str, Any]:
    try:
        with FEATURES_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "error": "FILE_READ_ERROR",
            "message": f"features.json not found at {FEATURES_PATH}. "
            f"Set FEATURES_JSON_PATH or place the file at the expected location.",
        }
    except json.JSONDecodeError as e:
        return {
            "error": "JSON_PARSE_ERROR",
            "message": f"features.json is not valid JSON: {e.msg} (line {e.lineno}).",
        }


def _write_features(features: dict[str, Any]) -> dict[str, Any] | None:
    try:
        tmp_path = FEATURES_PATH.with_suffix(FEATURES_PATH.suffix + ".tmp")
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(features, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp_path, FEATURES_PATH)
        return None
    except OSError as e:
        return {
            "error": "FILE_WRITE_ERROR",
            "message": f"Could not write features.json: {e}.",
        }


def _today() -> str:
    return date.today().isoformat()


def _is_error(payload: Any) -> bool:
    return isinstance(payload, dict) and "error" in payload and "message" in payload


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def list_features() -> dict[str, Any]:
    """Return a compact list of every feature flag in features.json.

    Use this when the user asks for an overview ("what flags do we have?",
    "show me all features in Testing", "list everything currently Enabled").
    The response contains only the fields needed to scan and filter — name,
    status, and traffic_percentage — so you can pick a candidate flag without
    pulling the full description blob of every entry.

    Do NOT use this to read a single known flag — call get_feature_info for
    that, it includes dependencies and last_modified. Do NOT use this before
    every other call as a "warm-up"; it is not free, and the model already
    knows feature IDs from prior turns in the same session.

    Returns: {"features": [{"feature_id", "name", "status",
    "traffic_percentage"}, ...]} sorted by feature_id.

    Example user prompts:
    - "What feature flags are currently in Testing?"
    - "Give me a quick summary of all flags."
    - "Which features are still Disabled?"
    """
    features = _read_features()
    if _is_error(features):
        return features

    items = [
        {
            "feature_id": fid,
            "name": f.get("name"),
            "status": f.get("status"),
            "traffic_percentage": f.get("traffic_percentage"),
        }
        for fid, f in sorted(features.items())
    ]
    return {"count": len(items), "features": items}


@mcp.tool()
def get_feature_info(feature_name: str) -> dict[str, Any]:
    """Return the current state of one feature flag plus the state of each
    of its dependencies.

    Use this BEFORE calling set_feature_state to "Enabled" — the response
    tells you whether any dependency is still Disabled, which would cause
    set_feature_state to reject the transition. Also use it whenever the
    user asks about a specific feature ("what's the status of dark_mode?",
    "is search_v2 ready to promote?", "what does cart_redesign depend on?").

    Do NOT use this to enumerate all flags — call list_features. Do NOT use
    this on a feature_name you have not seen in list_features output unless
    the user typed the exact snake_case ID; guessing IDs leads to
    FEATURE_NOT_FOUND noise.

    Parameters:
        feature_name: snake_case key as it appears in features.json
            (e.g. "search_v2", "dark_mode"). Case-sensitive.

    Returns on success:
        {
          "feature_id": "semantic_search",
          "name": "Semantic Vector Search",
          "status": "Disabled",
          "traffic_percentage": 0,
          "last_modified": "2026-02-14",
          "depends_on": [
            {"feature_id": "search_v2", "status": "Testing", "exists": true}
          ]
        }

    Errors: FEATURE_NOT_FOUND if the key is missing.

    Example user prompts:
    - "What's the status of dark_mode?"
    - "Can semantic_search be enabled right now?"
    - "Tell me about cart_redesign and its dependencies."
    """
    features = _read_features()
    if _is_error(features):
        return features

    feature = features.get(feature_name)
    if feature is None:
        return {
            "error": "FEATURE_NOT_FOUND",
            "message": (
                f"No feature with ID '{feature_name}' exists in features.json. "
                f"Call list_features to see the full set of valid IDs."
            ),
            "feature_id": feature_name,
        }

    dep_ids = feature.get("dependencies", []) or []
    depends_on = []
    for dep_id in dep_ids:
        dep = features.get(dep_id)
        depends_on.append(
            {
                "feature_id": dep_id,
                "status": dep.get("status") if dep else None,
                "exists": dep is not None,
            }
        )

    return {
        "feature_id": feature_name,
        "name": feature.get("name"),
        "status": feature.get("status"),
        "traffic_percentage": feature.get("traffic_percentage"),
        "last_modified": feature.get("last_modified"),
        "depends_on": depends_on,
    }


@mcp.tool()
def set_feature_state(
    feature_name: str,
    state: Literal["Disabled", "Testing", "Enabled"],
) -> dict[str, Any]:
    """Change the status of a feature flag and write features.json atomically.

    Use this to roll a feature out, promote it to full release, or kill it
    instantly during an incident ("disable stripe_alternative — payment
    incident", "promote search_v2 to Enabled", "move dark_mode back to
    Disabled while we redesign"). It also normalises traffic_percentage:
    Enabled→100, Disabled→0, Testing→keep current value if 1–99 else 10.

    HARD VALIDATION (enforced in code, not a soft warning):
    Transitioning to "Enabled" is REJECTED if any feature listed in this
    flag's dependencies has status="Disabled". Call get_feature_info first
    if you are not certain; the response includes each dependency's state.

    Do NOT use this just to change traffic_percentage on a feature that is
    already in Testing — that is what adjust_traffic_rollout is for, and
    using set_feature_state will overwrite the percentage to 10 if it is
    currently out of the 1–99 range. Do NOT pass lowercase or capitalised
    values like "enabled" or "ENABLED" — state is case-sensitive.

    Parameters:
        feature_name: snake_case key in features.json.
        state: exactly one of "Disabled", "Testing", "Enabled".

    Side effects on success:
        - status set to the new value
        - traffic_percentage normalised to 0 / 100 or kept in 1–99 (Testing)
        - last_modified bumped to today (YYYY-MM-DD)
        - features.json rewritten atomically

    Errors: FEATURE_NOT_FOUND, INVALID_STATE, DEPENDENCY_NOT_ENABLED,
    FILE_WRITE_ERROR.

    Example user prompts:
    - "Disable stripe_alternative — there's a webhook bug."
    - "Promote search_v2 to Enabled."
    - "Move semantic_search to Testing so we can start the canary."
    """
    if state not in VALID_STATES:
        return {
            "error": "INVALID_STATE",
            "message": (
                f"State '{state}' is not valid. Must be one of: "
                f"{', '.join(VALID_STATES)} (case-sensitive)."
            ),
            "feature_id": feature_name,
        }

    features = _read_features()
    if _is_error(features):
        return features

    feature = features.get(feature_name)
    if feature is None:
        return {
            "error": "FEATURE_NOT_FOUND",
            "message": (
                f"No feature with ID '{feature_name}' exists in features.json. "
                f"Call list_features to see valid IDs."
            ),
            "feature_id": feature_name,
        }

    if state == "Enabled":
        disabled_deps = []
        for dep_id in feature.get("dependencies", []) or []:
            dep = features.get(dep_id)
            if dep is None:
                continue
            if dep.get("status") == "Disabled":
                disabled_deps.append(dep_id)
        if disabled_deps:
            return {
                "error": "DEPENDENCY_NOT_ENABLED",
                "message": (
                    f"Cannot set '{feature_name}' to Enabled: "
                    f"dependency {disabled_deps} is currently Disabled. "
                    f"Enable the dependency first (set_feature_state on each), "
                    f"then retry."
                ),
                "feature_id": feature_name,
                "blocking_dependencies": disabled_deps,
            }

    if state == "Disabled":
        feature["traffic_percentage"] = 0
    elif state == "Enabled":
        feature["traffic_percentage"] = 100
    else:  # Testing
        current = feature.get("traffic_percentage", 0)
        if not isinstance(current, int) or current < 1 or current > 99:
            feature["traffic_percentage"] = 10

    feature["status"] = state
    feature["last_modified"] = _today()

    write_err = _write_features(features)
    if write_err is not None:
        return write_err

    return {
        "feature_id": feature_name,
        "name": feature.get("name"),
        "status": feature["status"],
        "traffic_percentage": feature["traffic_percentage"],
        "last_modified": feature["last_modified"],
    }


@mcp.tool()
def adjust_traffic_rollout(
    feature_name: str,
    percentage: int,
) -> dict[str, Any]:
    """Set the traffic_percentage of a feature flag to a new integer in 0–100.

    Use this to walk a feature up or down the canary ladder while it is in
    Testing ("bump search_v2 from 25% to 50%", "drop product_recommendations
    rollout to 10%", "expand dark_mode to 30%"). It updates last_modified
    and writes features.json atomically. It does NOT change status.

    HARD VALIDATION (enforced in code):
    A non-zero percentage on a flag whose status is "Disabled" is REJECTED.
    A Disabled flag must stay at 0% — call set_feature_state to Testing
    first, then ramp with this tool. Non-integer percentages and values
    outside 0–100 are also rejected.

    Do NOT use this to enable or disable a flag — set_feature_state is the
    right tool for status transitions, and it handles the canonical
    percentage values (0 for Disabled, 100 for Enabled) for you. Do NOT
    call this with percentage=0 to "turn off" a flag — leave the status
    alone or call set_feature_state with "Disabled" if that is the intent.

    Parameters:
        feature_name: snake_case key in features.json.
        percentage: integer from 0 to 100 inclusive.

    Side effects on success:
        - traffic_percentage set to the new value
        - last_modified bumped to today
        - features.json rewritten atomically
        - "hint" field suggests promotion to Enabled at 100 or to Disabled
          at 0 if the status is Testing

    Errors: FEATURE_NOT_FOUND, INVALID_PERCENTAGE, STATUS_LOCKED_DISABLED,
    FILE_WRITE_ERROR.

    Example user prompts:
    - "Bump search_v2 from 25% to 50%."
    - "Drop product_recommendations to 10% while we investigate."
    - "Expand dark_mode rollout to 30%."
    """
    if not isinstance(percentage, int) or isinstance(percentage, bool):
        return {
            "error": "INVALID_PERCENTAGE",
            "message": (
                f"percentage must be an integer, got {type(percentage).__name__}. "
                f"Pass a whole number 0–100, not a float or string."
            ),
            "feature_id": feature_name,
        }
    if percentage < 0 or percentage > 100:
        return {
            "error": "INVALID_PERCENTAGE",
            "message": (
                f"percentage={percentage} is out of range. "
                f"Must be an integer 0–100 inclusive."
            ),
            "feature_id": feature_name,
        }

    features = _read_features()
    if _is_error(features):
        return features

    feature = features.get(feature_name)
    if feature is None:
        return {
            "error": "FEATURE_NOT_FOUND",
            "message": (
                f"No feature with ID '{feature_name}' exists. "
                f"Call list_features for valid IDs."
            ),
            "feature_id": feature_name,
        }

    current_status = feature.get("status")
    if current_status == "Disabled" and percentage > 0:
        return {
            "error": "STATUS_LOCKED_DISABLED",
            "message": (
                f"'{feature_name}' is Disabled; traffic_percentage cannot be "
                f"raised above 0 while in this state. Call set_feature_state "
                f"with state='Testing' first, then retry adjust_traffic_rollout."
            ),
            "feature_id": feature_name,
        }

    feature["traffic_percentage"] = percentage
    feature["last_modified"] = _today()

    write_err = _write_features(features)
    if write_err is not None:
        return write_err

    hint = None
    if current_status == "Testing":
        if percentage == 100:
            hint = (
                "traffic_percentage is now 100. Consider promoting via "
                "set_feature_state(state='Enabled') to lock in full release."
            )
        elif percentage == 0:
            hint = (
                "traffic_percentage is now 0 but status remains Testing. If "
                "the intent is to turn the feature off, call set_feature_state"
                "(state='Disabled')."
            )

    return {
        "feature_id": feature_name,
        "name": feature.get("name"),
        "status": feature["status"],
        "traffic_percentage": feature["traffic_percentage"],
        "last_modified": feature["last_modified"],
        "hint": hint,
    }


if __name__ == "__main__":
    mcp.run()
