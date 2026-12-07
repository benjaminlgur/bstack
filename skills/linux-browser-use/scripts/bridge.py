#!/usr/bin/env python3
"""Run a temporary Playwright MCP client for an existing Brave profile."""

import argparse
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


EXTENSION_ID = "mmlmfjhmonkocbjadbfplnigmagldckm"
MCP_PACKAGE = "@playwright/mcp@0.0.86"
DEFAULT_DATA_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "BraveSoftware/Brave-Browser"


def profiles(data_dir):
    state = json.loads((data_dir / "Local State").read_text(encoding="utf-8"))
    return {key: value.get("name", key) for key, value in state["profile"]["info_cache"].items()}


def run_bridge(command):
    server = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def send(message):
        print(json.dumps({"jsonrpc": "2.0", **message}), file=server.stdin, flush=True)

    def receive(request_id):
        for line in server.stdout:
            message = json.loads(line)
            if message.get("id") == request_id:
                return message
        raise RuntimeError("Playwright MCP disconnected before returning a response")

    try:
        with ThreadPoolExecutor(max_workers=1) as reader:
            def request(request_id, method, params, timeout=45):
                send({"id": request_id, "method": method, "params": params})
                try:
                    return reader.submit(receive, request_id).result(timeout=timeout)
                except TimeoutError:
                    server.terminate()
                    raise RuntimeError(f"No response to {method} within {timeout} seconds") from None

            initialized = request(1, "initialize", {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "linux-browser-use", "version": "1"},
            })
            if "error" in initialized:
                raise RuntimeError(f"MCP initialization failed: {initialized['error']}")
            send({"method": "notifications/initialized"})
            print("Approve the desired tab in Brave's Connect to Playwright prompt.", flush=True)
            tabs = request(2, "tools/call", {"name": "browser_tabs", "arguments": {"action": "list"}}, timeout=120)
            print(json.dumps(tabs), flush=True)
            if tabs.get("result", {}).get("isError") or "error" in tabs:
                return 1
            for request_id, line in enumerate(sys.stdin, start=3):
                if line.strip() == "quit":
                    break
                try:
                    call = json.loads(line)
                    if not isinstance(call, dict) or not isinstance(call.get("name"), str) or not isinstance(call.get("arguments", {}), dict):
                        raise ValueError("expected an object with a tool name and optional arguments object")
                except ValueError as error:
                    print(f"Invalid tool request: {error}", file=sys.stderr, flush=True)
                    continue
                print(json.dumps(request(request_id, "tools/call", call)), flush=True)
    finally:
        if server.poll() is None:
            server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--list-profiles", action="store_true")
    modes.add_argument("--profile", help="exact Brave profile directory ID or unique display name")
    parser.add_argument("--user-data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--executable", default="brave")
    parser.add_argument("--wayland-display", help="Wayland socket name for the existing desktop, when missing from the shell")
    args = parser.parse_args()
    data_dir = args.user_data_dir.expanduser().resolve()

    try:
        known = profiles(data_dir)
        if args.list_profiles:
            print(json.dumps(known, indent=2, ensure_ascii=False))
            return 0
        matches = [key for key, label in known.items() if args.profile in (key, label)]
        if len(matches) != 1:
            parser.error("profile must match exactly one directory ID or display name from --list-profiles")
        profile = matches[0]
        if not (data_dir / profile / "Extensions" / EXTENSION_ID).is_dir():
            parser.error(f"Playwright Extension is missing from {profile}")
        brave = shutil.which(args.executable)
        npx = shutil.which("npx")
        if not brave or not npx:
            parser.error("Brave and npx must be available")
        os.environ.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
        if args.wayland_display:
            os.environ["WAYLAND_DISPLAY"] = args.wayland_display
        elif not (os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY")):
            sockets = [path.name for path in Path(os.environ["XDG_RUNTIME_DIR"]).glob("wayland-*") if path.is_socket()]
            if len(sockets) != 1:
                parser.error("desktop socket could not be identified uniquely; pass --wayland-display")
            os.environ["WAYLAND_DISPLAY"] = sockets[0]
        os.environ.pop("PLAYWRIGHT_MCP_EXTENSION_TOKEN", None)

        with tempfile.TemporaryDirectory(prefix="linux-browser-use-") as output_dir:
            return run_bridge([
                npx, "--yes", MCP_PACKAGE, "--extension", "--profile-dir-name", profile,
                "--user-data-dir", str(data_dir), "--executable-path", brave,
                "--no-tab-group", "--output-dir", output_dir,
            ])
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(f"Bridge error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
