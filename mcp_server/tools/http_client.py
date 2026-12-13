from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import httpx

_LAST_NCBI_CALL: float = 0.0
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def load_dotenv_if_present(dotenv_path: Path | None = None) -> None:
    """Loads key=value pairs from .env into os.environ via setdefault (never overrides explicit env vars)."""
    candidate = dotenv_path or (_REPO_ROOT / ".env")
    if not candidate.exists() or not candidate.is_file():
        return
    for raw_line in candidate.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value:
            os.environ.setdefault(key, value)


load_dotenv_if_present()


def contact_email() -> str:
    load_dotenv_if_present()
    return os.getenv("MEDSTORY_CONTACT_EMAIL", "medstory-agent@example.org")


def ncbi_api_key() -> str | None:
    load_dotenv_if_present()
    key = os.getenv("NCBI_API_KEY", "").strip()
    return key or None


def openalex_api_key() -> str | None:
    load_dotenv_if_present()
    key = os.getenv("OPENALEX_API_KEY", "").strip()
    return key or None


def polite_headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {
        "User-Agent": f"MedStoryMCP/0.6 (https://github.com/lauyeehow1986-hub/medstory-agent; mailto:{contact_email()})",
        "Accept": "application/json, application/xml, text/html;q=0.9, */*;q=0.8",
    }
    if extra:
        headers.update(extra)
    return headers


async def pace_ncbi() -> None:
    """Enforces NCBI E-utilities rate limits: <=3 req/s without key (0.34s), <=10 req/s with NCBI_API_KEY (0.11s)."""
    global _LAST_NCBI_CALL
    min_interval = 0.11 if ncbi_api_key() else 0.34
    now = time.monotonic()
    wait = min_interval - (now - _LAST_NCBI_CALL)
    if wait > 0:
        await asyncio.sleep(wait)
    _LAST_NCBI_CALL = time.monotonic()


async def resilient_get(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    is_ncbi: bool = False,
    max_retries: int = 3,
) -> httpx.Response:
    """
    Executes an async HTTP GET with NCBI rate pacing, Crossref/OpenAlex polite headers,
    and automatic exponential backoff honoring HTTP 429 Retry-After headers.
    """
    import httpx

    merged_headers = polite_headers(headers)
    last_exc: Exception | None = None

    for attempt in range(max_retries):
        if is_ncbi:
            await pace_ncbi()
        try:
            resp = await client.get(url, params=params, headers=merged_headers)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < max_retries - 1:
                retry_after = resp.headers.get("Retry-After")
                if retry_after and retry_after.replace(".", "", 1).isdigit():
                    delay = min(10.0, float(retry_after))
                else:
                    delay = min(8.0, 0.6 * (2**attempt))
                await asyncio.sleep(delay)
                continue
            return resp
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                await asyncio.sleep(0.5 * (2**attempt))
                continue
            raise
    if last_exc:
        raise last_exc
    raise RuntimeError(f"resilient_get exhausted retries for {url}")
