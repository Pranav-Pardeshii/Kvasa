import ipaddress
import re
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel

_NUMERIC_IPV4_PART_RE = re.compile(r"(?:0x[0-9a-f]+|[0-9]+)")


class ExtractedContent(BaseModel):
    title: str
    content_markdown: str


class JinaReaderError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class JinaReaderClient:
    def __init__(
        self,
        base_url: str = "https://r.jina.ai",
        timeout: float = 15.0,
        transport: httpx.AsyncBaseTransport | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport
        self.http_client = http_client

    def _validate_public_url(self, url: str) -> str:
        clean_url = url.strip()
        parsed = urlparse(clean_url)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            raise JinaReaderError(
                f"Invalid URL provided: {url!r}. Must include http or https scheme and host.",
                status_code=422,
            )

        hostname = (parsed.hostname or "").lower().strip().rstrip(".")
        if (
            not hostname
            or hostname in {"localhost", "0.0.0.0"}
            or hostname.endswith((".local", ".internal", ".localhost"))
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise JinaReaderError(
                "URLs pointing to private, loopback, or internal network addresses are not permitted.",
                status_code=422,
            )

        try:
            ip = ipaddress.ip_address(hostname)
        except ValueError:
            parts = hostname.split(".")
            if 1 <= len(parts) <= 4 and all(
                _NUMERIC_IPV4_PART_RE.fullmatch(part) for part in parts
            ):
                raise JinaReaderError(
                    "URLs pointing to private, loopback, or internal network addresses are not permitted.",
                    status_code=422,
                ) from None
        else:
            mapped_ip = ip.ipv4_mapped if isinstance(ip, ipaddress.IPv6Address) else None
            if (
                not ip.is_global
                or ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_reserved
                or ip.is_unspecified
                or (
                    mapped_ip is not None
                    and (
                        not mapped_ip.is_global
                        or mapped_ip.is_private
                        or mapped_ip.is_loopback
                        or mapped_ip.is_link_local
                        or mapped_ip.is_multicast
                        or mapped_ip.is_reserved
                        or mapped_ip.is_unspecified
                    )
                )
            ):
                raise JinaReaderError(
                    "URLs pointing to private, loopback, or internal network addresses are not permitted.",
                    status_code=422,
                )

        return clean_url

    async def fetch(self, url: str) -> ExtractedContent:
        clean_url = self._validate_public_url(url)
        target_url = f"{self.base_url}/{clean_url}"
        headers = {"Accept": "text/markdown"}
        try:
            if self.transport is not None or self.http_client is None:
                async with httpx.AsyncClient(
                    timeout=self.timeout,
                    transport=self.transport,
                    follow_redirects=False,
                ) as client:
                    response = await client.get(target_url, headers=headers)
            else:
                response = await self.http_client.get(
                    target_url,
                    headers=headers,
                    timeout=self.timeout,
                    follow_redirects=False,
                )
        except httpx.TimeoutException:
            raise JinaReaderError(
                "Request to fetch URL timed out via Jina Reader. Please check the URL or use raw markdown paste.",
                status_code=502,
            ) from None
        except httpx.RequestError as exc:
            raise JinaReaderError(
                f"Network error contacting Jina Reader: {exc}. Please check the URL or use raw markdown paste.",
                status_code=502,
            ) from exc

        if response.status_code >= 300:
            status = 502 if response.status_code >= 500 else 422
            raise JinaReaderError(
                f"Jina Reader returned HTTP {response.status_code} for URL: {clean_url}. "
                "Please provide content via raw markdown paste.",
                status_code=status,
            )

        text = response.text.strip()
        if len(text) < 50:
            raise JinaReaderError(
                "Extracted content is too short (must be at least 50 characters). "
                "Please provide content via raw markdown paste.",
                status_code=422,
            )

        title = self._extract_title(text, clean_url)
        return ExtractedContent(title=title, content_markdown=text)

    def _extract_title(self, text: str, fallback_url: str) -> str:
        for line in text.splitlines():
            line_str = line.strip()
            if line_str.startswith("Title:"):
                extracted = line_str[len("Title:") :].strip()
                if extracted:
                    return extracted
            if line_str.startswith("# "):
                extracted = line_str[2:].strip()
                if extracted:
                    return extracted
        parsed = urlparse(fallback_url)
        path_name = (
            parsed.path.rstrip("/").split("/")[-1].replace("-", " ").replace("_", " ").title()
        )
        return path_name if path_name else parsed.netloc
