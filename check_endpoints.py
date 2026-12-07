#!/usr/bin/env python3
"""Zero-dependency concurrent health and latency checker for OpenAI-compatible endpoints."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Concurrently test OpenAI-compatible /chat/completions endpoints."
    )
    parser.add_argument(
        "--config",
        default="endpoints.json",
        help="Path to endpoints JSON config file (default: endpoints.json).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="Per-request timeout in seconds (default: 15.0).",
    )
    parser.add_argument(
        "--prompt",
        default="Reply with OK",
        help="Short test prompt sent to each endpoint (default: 'Reply with OK').",
    )
    return parser.parse_args()


def resolve_api_key(entry: dict[str, Any]) -> str:
    """Resolve API key from environment variable (preferred) or inline config."""
    env_name = str(entry.get("api_key_env", "")).strip()
    if env_name:
        env_val = os.environ.get(env_name, "").strip()
        if env_val:
            return env_val

    inline_key = str(entry.get("api_key", "")).strip()
    if inline_key and not inline_key.startswith("YOUR_"):
        return inline_key

    return ""


def build_completions_url(base_url: str) -> str:
    """Normalize a base URL to its /chat/completions endpoint."""
    cleaned = base_url.strip().rstrip("/")
    if cleaned.endswith("/chat/completions"):
        return cleaned
    return f"{cleaned}/chat/completions"


def check_single_endpoint(
    entry: dict[str, Any], timeout: float, prompt: str
) -> dict[str, Any]:
    """Send a minimal chat completion request and measure status and latency."""
    name = str(entry.get("name") or entry.get("base_url") or "Unnamed")
    model = str(entry.get("model") or "")
    base_url = str(entry.get("base_url") or "")

    if not base_url or not model:
        return {
            "name": name,
            "model": model or "-",
            "ok": False,
            "status": "CONFIG",
            "latency_ms": float("inf"),
            "detail": "Missing base_url or model",
        }

    api_key = resolve_api_key(entry)
    if not api_key and not entry.get("allow_empty_key", False):
        env_hint = entry.get("api_key_env") or "api_key"
        return {
            "name": name,
            "model": model,
            "ok": False,
            "status": "NO_KEY",
            "latency_ms": float("inf"),
            "detail": f"Missing credentials ({env_hint})",
        }

    url = build_completions_url(base_url)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 16,
        "temperature": 0,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw_body = response.read().decode("utf-8", errors="replace")
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            status_code = response.getcode()
            preview = extract_reply_preview(raw_body)
            return {
                "name": name,
                "model": model,
                "ok": 200 <= status_code < 300,
                "status": str(status_code),
                "latency_ms": elapsed_ms,
                "detail": preview or "OK",
            }
    except urllib.error.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        err_body = exc.read().decode("utf-8", errors="replace").strip()
        snippet = err_body[:80].replace("\n", " ") if err_body else exc.reason
        return {
            "name": name,
            "model": model,
            "ok": False,
            "status": str(exc.code),
            "latency_ms": elapsed_ms,
            "detail": snippet,
        }
    except Exception as exc:  # noqa: BLE001 - report network/timeout errors concisely
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        return {
            "name": name,
            "model": model,
            "ok": False,
            "status": "ERR",
            "latency_ms": elapsed_ms,
            "detail": str(exc)[:80],
        }


def extract_reply_preview(raw_body: str) -> str:
    """Extract a short snippet of the assistant reply from a JSON response."""
    try:
        data = json.loads(raw_body)
        choices = data.get("choices") or []
        if not choices:
            return "Empty choices"
        message = choices[0].get("message") or {}
        content = str(message.get("content") or "").strip().replace("\n", " ")
        return content[:40] if content else "Valid JSON response"
    except json.JSONDecodeError:
        return "Non-JSON response"


def print_results(results: list[dict[str, Any]]) -> None:
    """Print sorted endpoint test results in an aligned table."""
    sorted_results = sorted(
        results, key=lambda r: (not r["ok"], r["latency_ms"], r["name"])
    )
    print(f"\n{'STATUS':<8} {'CODE':<8} {'LATENCY':<10} {'PROVIDER':<28} {'MODEL':<24} DETAIL")
    print("-" * 105)
    for row in sorted_results:
        badge = "PASS" if row["ok"] else "FAIL"
        latency = (
            f"{row['latency_ms']:.0f} ms"
            if row["latency_ms"] != float("inf")
            else "-"
        )
        print(
            f"{badge:<8} {row['status']:<8} {latency:<10} "
            f"{row['name'][:27]:<28} {row['model'][:23]:<24} {row['detail']}"
        )


def main() -> int:
    """Load endpoints config, test enabled endpoints concurrently, and summarize."""
    args = parse_args()
    if not os.path.exists(args.config):
        print(
            f"Config file '{args.config}' not found. "
            "Copy 'endpoints.example.json' to 'endpoints.json' first.",
            file=sys.stderr,
        )
        return 1

    with open(args.config, "r", encoding="utf-8") as fh:
        entries = json.load(fh)

    if not isinstance(entries, list):
        print("Config file must contain a JSON array of endpoint objects.", file=sys.stderr)
        return 1

    enabled_entries = [item for item in entries if item.get("enabled", True)]
    if not enabled_entries:
        print("No enabled endpoints found in config. Set 'enabled': true to test.")
        return 0

    results: list[dict[str, Any]] = []
    max_workers = min(8, len(enabled_entries))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [
            pool.submit(check_single_endpoint, entry, args.timeout, args.prompt)
            for entry in enabled_entries
        ]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    print_results(results)
    passed = sum(1 for item in results if item["ok"])
    print(f"\nSummary: {passed}/{len(results)} endpoints passed.")
    return 0 if passed > 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
