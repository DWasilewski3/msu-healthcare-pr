"""Cached HTTP for the backfill. Responses are stored so a re-run does not refetch."""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "backfill" / "candidates"
UA = "MSU-HealthPR-backfill/1.0 (contact: h0ravpjf@mail.grokbot.com)"
_GOOGLE_API_KEY = re.compile(br"AIza[0-9A-Za-z_-]{35}")
LAST_BY_HOST: dict[str, float] = {}
MIN_INTERVAL = {
    "eutils.ncbi.nlm.nih.gov": 0.4,
    "api.openalex.org": 0.15,
    "api.reporter.nih.gov": 1.1,
    "www.ebi.ac.uk": 0.25,
    "api.biorxiv.org": 1.1,
    "api.crossref.org": 0.15,
    "api.gdeltproject.org": 1.2,
    "api.nsf.gov": 1.1,
    "www.research.gov": 1.1,
}


def redact_secrets(body: bytes) -> bytes:
    return _GOOGLE_API_KEY.sub(b"REDACTED_GOOGLE_API_KEY", body)


def _host(url: str) -> str:
    return urllib.request.urlparse(url).netloc


def cache_path(month: str, name: str) -> Path:
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:20]
    safe = "".join(ch if ch.isalnum() or ch in ".-" else "_" for ch in name)[:80]
    folder = CACHE / month
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{safe}-{digest}"


def get_bytes(url: str, month: str, name: str, data: bytes | None = None, headers: dict | None = None) -> tuple[int, bytes]:
    path = cache_path(month, name)
    meta_path = path.with_suffix(path.suffix + ".meta.json")
    body_path = path.with_suffix(path.suffix + ".body")
    if meta_path.exists() and body_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return int(meta["status"]), body_path.read_bytes()

    host = _host(url)
    wait = MIN_INTERVAL.get(host, 1.1)
    elapsed = time.monotonic() - LAST_BY_HOST.get(host, 0)
    if elapsed < wait:
        time.sleep(wait - elapsed)

    hdrs = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    request = urllib.request.Request(url, data=data, headers=hdrs)
    status = 0
    body = b""
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            status = response.status
            body = response.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read() or b""
        if status in {429, 500, 502, 503, 504}:
            time.sleep(8)
            try:
                with urllib.request.urlopen(request, timeout=25) as response:
                    status = response.status
                    body = response.read()
            except urllib.error.HTTPError as exc2:
                status = exc2.code
                body = exc2.read() or b""
            except (urllib.error.URLError, TimeoutError, OSError):
                status = 0
                body = b""
    except (urllib.error.URLError, TimeoutError, OSError):
        status = 0
        body = b""
    LAST_BY_HOST[host] = time.monotonic()
    if status == 0 or status in {429, 500, 502, 503, 504}:
        return status, body
    body = redact_secrets(body)
    meta_path.write_text(json.dumps({"status": status, "url": url}, indent=2) + "\n", encoding="utf-8")
    body_path.write_bytes(body)
    return status, body


def get_json(url: str, month: str, name: str, data: bytes | None = None, headers: dict | None = None) -> tuple[int, object]:
    status, body = get_bytes(url, month, name, data=data, headers=headers)
    if not body:
        return status, None
    try:
        return status, json.loads(body.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return status, None
