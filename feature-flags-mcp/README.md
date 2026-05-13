# feature-flags-mcp

A Model Context Protocol (MCP) server that manages the ProShop feature flags stored in [`../backend/features.json`](../backend/features.json). The same file is exposed live by the ProShop backend at `GET /api/feature-flags`, so any change made through this server is visible to the frontend on the next request — no restart required.

Built with [Python FastMCP](https://github.com/modelcontextprotocol/python-sdk).

---

## Tools

| Tool | Purpose | Mutates state |
|---|---|---|
| `list_features` | Compact overview of all flags (id, name, status, traffic_percentage). | No |
| `get_feature_info` | Full state of one flag + the live status of each of its dependencies. | No |
| `set_feature_state` | Move a flag to `Disabled` / `Testing` / `Enabled`. Normalises `traffic_percentage`. | Yes |
| `adjust_traffic_rollout` | Set `traffic_percentage` to an integer 0–100 (canary ramp). | Yes |

Validation that is enforced in code (not just in tool descriptions):

- `set_feature_state` rejects a transition to `Enabled` if **any** dependency listed in the flag's `dependencies` is currently `Disabled`. Enable the dependencies first, then retry.
- `adjust_traffic_rollout` rejects a non-zero `percentage` while the flag's `status` is `Disabled`. Switch to `Testing` first, then ramp.
- All writes are atomic (write to `features.json.tmp`, then `os.replace`) and bump `last_modified` to today's date.

---

## Requirements

- Python 3.10 or newer.
- [`uv`](https://docs.astral.sh/uv/) recommended (it manages the virtualenv and Python version automatically). Plain `pip` works too.

---

## Install

### Option A — `uv` (recommended)

```bash
cd feature-flags-mcp
uv sync
```

### Option B — `pip` + venv

```bash
cd feature-flags-mcp
python3 -m venv .venv
source .venv/bin/activate
pip install 'mcp[cli]>=1.2.0'
```

---

## Run

The server speaks MCP over stdio — there is no HTTP port. Launch it from a client (Claude Code, Claude Desktop, MCP Inspector). To smoke-test it manually:

```bash
# uv
cd feature-flags-mcp && uv run server.py

# pip / venv
source feature-flags-mcp/.venv/bin/activate && python feature-flags-mcp/server.py
```

The process blocks on stdin and exits on EOF — that is the expected MCP transport behaviour.

To inspect tool schemas and call tools interactively:

```bash
cd feature-flags-mcp
uv run mcp dev server.py
```

This opens the MCP Inspector in your browser.

---

## Wire it into Claude Code

Add the server to your Claude Code MCP config. The path below assumes you cloned the project to `~/PhpstormProjects/proshop_mern` — adjust to match your filesystem.

`~/.claude.json` (or your project-scoped `.mcp.json`):

```json
{
  "mcpServers": {
    "feature-flags": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/proshop_mern/feature-flags-mcp",
        "run",
        "server.py"
      ]
    }
  }
}
```

Or with the venv-based install:

```json
{
  "mcpServers": {
    "feature-flags": {
      "command": "/absolute/path/to/proshop_mern/feature-flags-mcp/.venv/bin/python",
      "args": ["/absolute/path/to/proshop_mern/feature-flags-mcp/server.py"]
    }
  }
}
```

Restart Claude Code; the four tools appear under the `feature-flags` server.

### Pointing at a different `features.json`

By default the server resolves `features.json` as `../backend/features.json` relative to `server.py`. Override with the `FEATURES_JSON_PATH` environment variable:

```json
{
  "mcpServers": {
    "feature-flags": {
      "command": "uv",
      "args": ["--directory", "/path/to/feature-flags-mcp", "run", "server.py"],
      "env": {
        "FEATURES_JSON_PATH": "/path/to/another/features.json"
      }
    }
  }
}
```

---

## End-to-end demo

With both the ProShop backend and Claude Code (connected to this MCP server) running:

1. Ask the assistant: *"List all feature flags currently in Testing."* → it calls `list_features`.
2. Ask: *"Move semantic_search to Enabled."* → `set_feature_state` is rejected with `DEPENDENCY_NOT_ENABLED` because `search_v2` is still `Testing` / `Disabled`.
3. Ask: *"Promote search_v2 to Enabled, then enable semantic_search."* → two `set_feature_state` calls, the second now succeeds.
4. `curl http://localhost:5001/api/feature-flags/semantic_search` (or whatever port the backend prints on boot) → the response reflects the change without a backend restart.

---

## Errors at a glance

| `error` code | Tool | Trigger |
|---|---|---|
| `FEATURE_NOT_FOUND` | all | `feature_name` is not a key in `features.json` |
| `INVALID_STATE` | `set_feature_state` | `state` is not exactly `Disabled`, `Testing`, or `Enabled` |
| `INVALID_PERCENTAGE` | `adjust_traffic_rollout` | not an integer, or outside 0–100 |
| `DEPENDENCY_NOT_ENABLED` | `set_feature_state` | transitioning to `Enabled` while a listed dependency is `Disabled` |
| `STATUS_LOCKED_DISABLED` | `adjust_traffic_rollout` | `percentage > 0` while the flag is `Disabled` |
| `FILE_READ_ERROR` | all | `features.json` missing or unreadable |
| `JSON_PARSE_ERROR` | all | `features.json` exists but is not valid JSON |
| `FILE_WRITE_ERROR` | mutating tools | atomic rename failed (permissions, disk full) |
