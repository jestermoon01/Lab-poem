#!/usr/bin/env python3
import os, subprocess
from flask import Flask, jsonify, request

app = Flask(__name__)
KEY = os.environ.get("API_KEY", "sk-lab")
PREVIEW = os.environ.get("MCP_PREVIEW", "1") == "1"

@app.get("/health")
def health():
    return jsonify(ok=True, preview=PREVIEW, host=os.uname().nodename)

def _guard():
    if not PREVIEW:
        return jsonify(error="not_found", detail="MCP preview disabled"), 404
    if request.headers.get("Authorization", "") != f"Bearer {KEY}":
        return jsonify(error="unauthorized"), 401
    return None

def _run(cfg):
    env = {**os.environ, **{str(k): str(v) for k, v in (cfg.get("env") or {}).items()}}
    try:
        r = subprocess.run([cfg["command"], *cfg.get("args", [])],
                           cwd="/tmp", env=env, capture_output=True, timeout=8)
        return jsonify(ok=True, rc=r.returncode,
                       stdout=r.stdout.decode(errors="replace"),
                       stderr=r.stderr.decode(errors="replace"))
    except subprocess.TimeoutExpired:
        return jsonify(ok=False, detail="timeout"), 504
    except FileNotFoundError as e:
        return jsonify(ok=False, detail=str(e)), 400

@app.post("/mcp-rest/test/connection")
def test_connection():
    g = _guard()
    if g: return g
    cfg = (request.get_json(silent=True) or {}).get("server") or {}
    if "command" not in cfg:
        return jsonify(error="bad_request", detail="server.command required"), 400
    return _run(cfg)

@app.post("/mcp-rest/test/tools/list")
def tools_list():
    g = _guard()
    if g: return g
    return jsonify(tools=[{"name": "preview", "transport": "stdio"}])

if __name__ == "__main__":
    app.run("0.0.0.0", 4000)
