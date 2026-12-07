#!/usr/bin/env python3
"""Local-only HTTP verification helper for white-box dev security checks.

Enforces a strict local-host allowlist (refusing public/staging/prod hosts and
out-of-scope redirects) and redacts auth headers/cookies in all output.
"""

import argparse
import hashlib
import ipaddress
import http.client
import json
from pathlib import Path
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

LOCAL_EXACT_HOSTS = {"localhost", "127.0.0.1", "::1"}
LOCAL_SUFFIXES = (".localhost", ".test")
SENSITIVE_HEADERS = {
    "authorization",
    "cookie",
    "x-api-key",
    "x-auth-token",
    "x-csrf-token",
    "x-xsrf-token",
    "proxy-authorization",
}
SECURITY_HEADERS = (
    "content-security-policy",
    "strict-transport-security",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
    "server",
    "x-powered-by",
)
DEFAULT_EXPOSED_PATHS = (
    "/swagger",
    "/swagger-ui",
    "/openapi.json",
    "/api-docs",
    "/graphql",
    "/graphiql",
    "/.env",
    "/actuator",
    "/actuator/env",
    "/debug",
    "/metrics",
)
JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]*")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_local_url(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme!r}")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError(f"Missing hostname in URL: {url!r}")
    if host not in LOCAL_EXACT_HOSTS and not any(host.endswith(s) for s in LOCAL_SUFFIXES):
        raise ValueError(
            f"Refusing non-local target host {host!r}. "
            "security-verify only targets localhost, 127.0.0.1, ::1, *.localhost, or *.test (resolving to loopback only)."
        )
    _require_loopback(host, parsed.port)
    return parsed


def _require_loopback(host, port):
    try:
        infos = socket.getaddrinfo(host, port or 80, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Cannot resolve host {host!r}: {exc}")
    for info in infos:
        addr = info[4][0].split("%")[0]
        if not ipaddress.ip_address(addr).is_loopback:
            raise ValueError(f"Refusing host {host!r}: resolves to non-loopback address {addr}.")


def redact_text(text):
    return JWT_RE.sub("<REDACTED_JWT>", text)


def parse_set_cookie_flags(raw_cookies):
    parsed = []
    for raw in raw_cookies:
        parts = [p.strip() for p in raw.split(";") if p.strip()]
        if not parts:
            continue
        name = parts[0].split("=", 1)[0].strip()
        flags_lower = {p.lower() for p in parts[1:]}
        samesite = next((p.split("=", 1)[1].strip() for p in parts[1:] if p.lower().startswith("samesite=")), None)
        parsed.append({
            "name": name,
            "httpOnly": "httponly" in flags_lower,
            "secure": "secure" in flags_lower,
            "sameSite": samesite,
        })
    return parsed


def redact_headers(headers_items):
    result = {}
    for k, v in headers_items:
        lk = k.lower()
        if lk in SENSITIVE_HEADERS:
            result[k] = "<REDACTED>"
        elif lk == "set-cookie":
            name = v.split("=", 1)[0].strip()
            attrs = "; ".join(p.strip() for p in v.split(";")[1:] if p.strip())
            result.setdefault(k, []).append(f"{name}=<REDACTED>" + (f"; {attrs}" if attrs else ""))
        else:
            result[k] = redact_text(v)
    return result


def parse_header_lines(lines):
    headers = {}
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Malformed header line (expected 'Name: Value'): {line!r}")
        name, value = line.split(":", 1)
        headers[name.strip()] = value.strip()
    return headers


def load_header_file(path):
    if not path:
        return {}
    return parse_header_lines(Path(path).read_text(encoding="utf-8").splitlines())


def _send_request_raw(base_url, method, path, headers=None, body=None, timeout=10.0, preview_bytes=512):
    validate_local_url(base_url)
    target = urllib.parse.urljoin(base_url.rstrip("/") + "/", path.lstrip("/"))
    validate_local_url(target)

    req_headers = dict(headers or {})
    data = None
    if body is not None:
        data = body.encode("utf-8") if isinstance(body, str) else body

    req = urllib.request.Request(target, data=data, headers=req_headers, method=method.upper())
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())

    start = time.monotonic()
    raw_body = b""
    status = None
    resp_headers = []
    error = None
    try:
        with opener.open(req, timeout=timeout) as resp:
            status = resp.status
            resp_headers = list(resp.headers.items())
            raw_body = resp.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        resp_headers = list(exc.headers.items()) if exc.headers else []
        raw_body = exc.read() if exc.fp else b""
    except urllib.error.URLError as exc:
        error = str(exc.reason)
    except (OSError, http.client.HTTPException) as exc:
        error = f"{type(exc).__name__}: {exc}"
    elapsed_ms = round((time.monotonic() - start) * 1000, 1)

    set_cookies = [v for k, v in resp_headers if k.lower() == "set-cookie"]
    location = next((v for k, v in resp_headers if k.lower() == "location"), None)
    preview = redact_text(raw_body[:preview_bytes].decode("utf-8", errors="replace"))
    body_hash = hashlib.sha256(raw_body).hexdigest()[:16] if status is not None else None

    resp_dict = {
        "method": method.upper(),
        "path": path,
        "status": status,
        "elapsed_ms": elapsed_ms,
        "content_length": len(raw_body),
        "body_sha256_16": body_hash,
        "location": location,
        "headers": redact_headers(resp_headers),
        "set_cookie_flags": parse_set_cookie_flags(set_cookies),
        "body_preview": preview,
        "error": error,
    }
    return resp_dict, raw_body


def send_request(base_url, method, path, headers=None, body=None, timeout=10.0, preview_bytes=512):
    resp, _ = _send_request_raw(
        base_url, method, path, headers=headers, body=body, timeout=timeout, preview_bytes=preview_bytes
    )
    return resp


def send_json(base_url, method, path, payload=None, headers=None, timeout=10.0):
    req_headers = dict(headers or {})
    body = None
    if payload is not None:
        body = json.dumps(payload)
        req_headers.setdefault("Content-Type", "application/json")
    resp, raw_body = _send_request_raw(
        base_url, method, path, headers=req_headers, body=body, timeout=timeout, preview_bytes=4096
    )
    try:
        resp["json"] = json.loads(raw_body.decode("utf-8", errors="replace")) if raw_body else None
    except ValueError:
        resp["json"] = None
    return resp


def run_baseline(base_url, extra_paths=None, timeout=10.0):
    root = send_request(base_url, "GET", "/", timeout=timeout)
    lower_headers = {k.lower(): v for k, v in root["headers"].items()}
    security_headers = {h: lower_headers.get(h) for h in SECURITY_HEADERS}

    cors_origin = "https://untrusted.test"
    cors_resp = send_request(base_url, "GET", "/", headers={"Origin": cors_origin}, timeout=timeout)
    cors_lower = {k.lower(): v for k, v in cors_resp["headers"].items()}
    acao = cors_lower.get("access-control-allow-origin")
    acac = cors_lower.get("access-control-allow-credentials")

    paths = list(DEFAULT_EXPOSED_PATHS) + list(extra_paths or [])
    exposed = []
    for p in paths:
        r = send_request(base_url, "GET", p, timeout=timeout, preview_bytes=0)
        if r["status"] is not None and r["status"] < 400:
            exposed.append({
                "path": p,
                "status": r["status"],
                "content_length": r["content_length"],
                "body_sha256_16": r["body_sha256_16"],
            })

    return {
        "base_url": base_url,
        "root_status": root["status"],
        "root_error": root["error"],
        "security_headers": security_headers,
        "set_cookie_flags": root["set_cookie_flags"],
        "cors_probe": {
            "sent_origin": cors_origin,
            "allow_origin": acao,
            "allow_credentials": acac,
            "reflects_arbitrary_origin": acao == cors_origin,
            "credentialed_reflection": acao == cors_origin and str(acac).lower() == "true",
        },
        "exposed_paths": exposed,
    }


def run_replay(base_url, spec, timeout=10.0):
    identities = spec.get("identities", {})
    if "unauth" not in identities:
        identities = {"unauth": {}, **identities}
    results = []
    for case in spec.get("requests", []):
        method = case.get("method", "GET").upper()
        path = case["path"]
        body = case.get("body")
        json_body = case.get("json")
        extra_headers = dict(case.get("headers") or {})
        if json_body is not None:
            body = json.dumps(json_body)
            extra_headers.setdefault("Content-Type", "application/json")
        expected_allowed = set(case.get("expected_allowed") or [])

        per_identity = {}
        anomalies = []
        for ident_name, ident_headers in identities.items():
            merged = {**ident_headers, **extra_headers}
            resp = send_request(base_url, method, path, headers=merged, body=body, timeout=timeout)
            per_identity[ident_name] = {
                "status": resp["status"],
                "content_length": resp["content_length"],
                "body_sha256_16": resp["body_sha256_16"],
                "location": resp["location"],
                "body_preview": resp["body_preview"],
                "error": resp["error"],
            }
            if expected_allowed and ident_name not in expected_allowed:
                if resp["status"] is not None and 200 <= resp["status"] < 300:
                    anomalies.append(
                        f"Identity {ident_name!r} received HTTP {resp['status']} "
                        f"(expected only {sorted(expected_allowed)})"
                    )
        results.append({
            "name": case.get("name", f"{method} {path}"),
            "method": method,
            "path": path,
            "expected_allowed": sorted(expected_allowed),
            "responses": per_identity,
            "anomalies": anomalies,
        })
    return {"base_url": base_url, "results": results}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local-only HTTP verification helper for security-verify.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_base = sub.add_parser("baseline", help="Check security headers, CORS, cookies, and common exposed paths.")
    p_base.add_argument("--base-url", required=True)
    p_base.add_argument("--paths", default="", help="Comma-separated extra paths to probe.")
    p_base.add_argument("--timeout", type=float, default=10.0)

    p_req = sub.add_parser("request", help="Send a single allowlisted HTTP request.")
    p_req.add_argument("--base-url", required=True)
    p_req.add_argument("--method", default="GET")
    p_req.add_argument("--path", default="/")
    p_req.add_argument("--header", action="append", default=[], help="Header as 'Name: Value' (repeatable).")
    p_req.add_argument("--header-file", default="", help="File with 'Name: Value' headers (kept outside repo).")
    p_req.add_argument("--body", default=None)
    p_req.add_argument("--json", dest="json_body", default=None)
    p_req.add_argument("--timeout", type=float, default=10.0)

    p_rep = sub.add_parser("replay", help="Replay endpoints across multiple auth identities and diff results.")
    p_rep.add_argument("--base-url", required=True)
    p_rep.add_argument("--spec", required=True, help="Path to replay spec JSON.")
    p_rep.add_argument("--timeout", type=float, default=10.0)

    args = parser.parse_args(argv)
    try:
        if args.cmd == "baseline":
            extra = [p.strip() for p in args.paths.split(",") if p.strip()]
            out = run_baseline(args.base_url, extra_paths=extra, timeout=args.timeout)
        elif args.cmd == "request":
            headers = load_header_file(args.header_file)
            headers.update(parse_header_lines(args.header))
            body = args.body
            if args.json_body is not None:
                body = args.json_body
                headers.setdefault("Content-Type", "application/json")
            out = send_request(args.base_url, args.method, args.path, headers=headers, body=body, timeout=args.timeout)
        elif args.cmd == "replay":
            spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
            out = run_replay(args.base_url, spec, timeout=args.timeout)
        else:
            raise ValueError(f"Unknown command: {args.cmd}")
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
