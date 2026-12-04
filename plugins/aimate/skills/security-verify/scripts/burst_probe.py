#!/usr/bin/env python3
"""Local-only synchronized concurrent burst probe for race-condition and rate-limit testing."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import threading

import http_probe

MAX_COUNT = 50


def run_burst(base_url, method, path, count=10, headers=None, body=None, timeout=10.0):
    http_probe.validate_local_url(base_url)
    if count < 2 or count > MAX_COUNT:
        raise ValueError(f"count must be between 2 and {MAX_COUNT}, got {count}")

    barrier = threading.Barrier(count, timeout=timeout)

    def worker(idx):
        try:
            barrier.wait()
        except threading.BrokenBarrierError:
            pass
        resp = http_probe.send_request(
            base_url, method, path, headers=headers, body=body, timeout=timeout, preview_bytes=200
        )
        return {
            "index": idx,
            "status": resp["status"],
            "elapsed_ms": resp["elapsed_ms"],
            "content_length": resp["content_length"],
            "body_sha256_16": resp["body_sha256_16"],
            "error": resp["error"],
        }

    with ThreadPoolExecutor(max_workers=count) as pool:
        results = list(pool.map(worker, range(count)))

    status_counts = Counter(str(r["status"]) for r in results)
    success_2xx = sum(1 for r in results if r["status"] is not None and 200 <= r["status"] < 300)
    rate_limited_429 = sum(1 for r in results if r["status"] == 429)
    unique_hashes = sorted({r["body_sha256_16"] for r in results if r["body_sha256_16"]})
    latencies = [r["elapsed_ms"] for r in results]

    return {
        "base_url": base_url,
        "method": method.upper(),
        "path": path,
        "count": count,
        "status_counts": dict(sorted(status_counts.items())),
        "success_2xx": success_2xx,
        "rate_limited_429": rate_limited_429,
        "unique_body_hashes": unique_hashes,
        "latency_ms": {
            "min": min(latencies),
            "max": max(latencies),
            "avg": round(sum(latencies) / len(latencies), 1),
        },
        "results": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Synchronized concurrent burst probe (local dev only).")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--method", default="POST")
    parser.add_argument("--path", required=True)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--header", action="append", default=[])
    parser.add_argument("--header-file", default="")
    parser.add_argument("--body", default=None)
    parser.add_argument("--json", dest="json_body", default=None)
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args(argv)

    try:
        headers = http_probe.load_header_file(args.header_file)
        headers.update(http_probe.parse_header_lines(args.header))
        body = args.body
        if args.json_body is not None:
            body = args.json_body
            headers.setdefault("Content-Type", "application/json")
        out = run_burst(
            args.base_url,
            args.method,
            args.path,
            count=args.count,
            headers=headers,
            body=body,
            timeout=args.timeout,
        )
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
