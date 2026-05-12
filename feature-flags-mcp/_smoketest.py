"""Drives every tool through its happy path and key error branches.

Run from the feature-flags-mcp directory with:  uv run _smoketest.py
Restores features.json before exiting.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import server

FEATURES = server.FEATURES_PATH
BACKUP = FEATURES.with_suffix(FEATURES.suffix + ".smoketest.bak")


def show(label: str, payload: dict) -> None:
    print(f"\n--- {label} ---")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def assert_eq(actual, expected, msg: str) -> None:
    if actual != expected:
        raise AssertionError(f"{msg}: expected {expected!r}, got {actual!r}")


def main() -> int:
    shutil.copy2(FEATURES, BACKUP)
    try:
        out = server.list_features()
        show("list_features", out)
        assert "features" in out and out["count"] == 25

        out = server.get_feature_info("semantic_search")
        show("get_feature_info semantic_search", out)
        assert out["depends_on"][0]["feature_id"] == "search_v2"

        out = server.get_feature_info("does_not_exist")
        show("get_feature_info missing", out)
        assert_eq(out["error"], "FEATURE_NOT_FOUND", "missing flag error code")

        # Disable the dependency so the block fires.
        server.set_feature_state("search_v2", "Disabled")
        out = server.set_feature_state("semantic_search", "Enabled")
        show("set_feature_state semantic_search -> Enabled (dep Disabled)", out)
        assert_eq(
            out["error"],
            "DEPENDENCY_NOT_ENABLED",
            "dependency check should block Enabled when dep is Disabled",
        )
        assert "search_v2" in out["blocking_dependencies"]

        # Enable the dependency, then promote the dependent.
        out = server.set_feature_state("search_v2", "Enabled")
        show("set_feature_state search_v2 -> Enabled", out)
        assert_eq(out["status"], "Enabled", "search_v2 should be Enabled now")
        assert_eq(out["traffic_percentage"], 100, "Enabled forces 100")

        out = server.set_feature_state("semantic_search", "Enabled")
        show("set_feature_state semantic_search -> Enabled (now ok)", out)
        assert_eq(out["status"], "Enabled", "semantic_search should be Enabled")

        out = server.set_feature_state("dark_mode", "enabled")
        show("set_feature_state with lowercase state", out)
        assert_eq(out["error"], "INVALID_STATE", "case-sensitive rejection")

        out = server.set_feature_state("gift_message", "Disabled")
        show("set_feature_state gift_message -> Disabled (already disabled)", out)
        out = server.adjust_traffic_rollout("gift_message", 25)
        show("adjust_traffic_rollout gift_message at 25%% while Disabled", out)
        assert_eq(
            out["error"],
            "STATUS_LOCKED_DISABLED",
            "non-zero on Disabled must be locked",
        )

        out = server.adjust_traffic_rollout("gift_message", 0)
        show("adjust_traffic_rollout gift_message 0%% while Disabled", out)
        assert "error" not in out, "0%% is fine while Disabled"

        out = server.adjust_traffic_rollout("dark_mode", 45)
        show("adjust_traffic_rollout dark_mode -> 45%%", out)
        assert_eq(out["traffic_percentage"], 45, "rollout should set 45")

        out = server.adjust_traffic_rollout("dark_mode", 100)
        show("adjust_traffic_rollout dark_mode -> 100%% (Testing)", out)
        assert out["hint"] and "Enabled" in out["hint"], "expect promotion hint at 100"

        out = server.adjust_traffic_rollout("dark_mode", 150)
        show("adjust_traffic_rollout dark_mode 150%% (oob)", out)
        assert_eq(out["error"], "INVALID_PERCENTAGE", "out-of-range rejected")

        out = server.adjust_traffic_rollout("dark_mode", 33.3)  # type: ignore[arg-type]
        show("adjust_traffic_rollout dark_mode 33.3 (non-int)", out)
        assert_eq(out["error"], "INVALID_PERCENTAGE", "non-int rejected")

        out = server.set_feature_state("infinite_scroll", "Testing")
        show("set_feature_state infinite_scroll -> Testing (was Disabled, 0%%)", out)
        assert_eq(out["traffic_percentage"], 10, "Testing seeds to 10%% when out-of-range")

        print("\nAll smoke-test assertions passed.")
        return 0
    finally:
        shutil.move(BACKUP, FEATURES)
        print("Restored features.json from backup.")


if __name__ == "__main__":
    sys.exit(main())
