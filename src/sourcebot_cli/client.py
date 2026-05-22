"""HTTP client wrapper for the SourceBot API.

Handles authentication, error parsing, SSE streaming, and verbose logging.
The client is designed to be lazily initialised so that offline commands
(e.g. ``sourcebot config path``) never need a valid endpoint.
"""

from __future__ import annotations

import json
import ssl
import sys
from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

import httpx

from sourcebot_cli.errors import ApiError, AuthError, ServerConnectionError

if TYPE_CHECKING:
    from sourcebot_cli.config import Config

_USER_AGENT = "sourcebot-cli"
_SSE_DONE_SENTINEL = "[DONE]"


class SourceBotClient:
    """Thin wrapper around :class:`httpx.Client` tailored to the SourceBot API."""

    def __init__(
        self,
        config: Config,
        *,
        timeout: int = 30,
        verbose: bool = False,
    ) -> None:
        endpoint = config.require_endpoint()
        self._base_url = endpoint
        self._token = config.token
        self._verbose = verbose
        self._timeout = timeout

        headers: dict[str, str] = {"User-Agent": _USER_AGENT}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        # SSL verification: --insecure disables it, --ca-bundle points to a
        # custom CA certificate file (e.g. for self-signed internal CAs).
        verify: ssl.SSLContext | bool = True
        if config.insecure:
            verify = False
        elif config.ca_bundle:
            verify = ssl.create_default_context(cafile=config.ca_bundle)

        self._http = httpx.Client(
            base_url=endpoint,
            headers=headers,
            timeout=httpx.Timeout(timeout),
            verify=verify,
        )

    # -- Public request methods -----------------------------------------------

    def get(self, path: str, *, params: dict[str, Any] | None = None) -> httpx.Response:
        """Send a GET request and return the parsed response."""
        return self._request("GET", path, params=params)

    def post(
        self,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> httpx.Response:
        """Send a POST request with a JSON body."""
        return self._request("POST", path, json_body=json_body, timeout=timeout)

    def delete(self, path: str, *, params: dict[str, Any] | None = None) -> httpx.Response:
        """Send a DELETE request."""
        return self._request("DELETE", path, params=params)

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Send an arbitrary request (used by the ``api`` passthrough command)."""
        return self._request(
            method,
            path,
            params=params,
            json_body=json_body,
            extra_headers=headers,
        )

    # -- Streaming ------------------------------------------------------------

    def stream_post(
        self,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> Iterator[bytes]:
        """POST and yield raw byte chunks (used by ``ask`` streaming)."""
        req = self._build_request("POST", path, json_body=json_body)
        self._log_request(req)

        effective_timeout = httpx.Timeout(timeout if timeout is not None else self._timeout)
        try:
            with self._http.stream("POST", path, json=json_body, timeout=effective_timeout) as r:
                self._log_response_status(r)
                self._raise_for_status(r)
                yield from r.iter_bytes()
        except httpx.ConnectError as exc:
            raise ServerConnectionError(f"Cannot reach {self._base_url}: {exc}") from exc

    def stream_sse(
        self,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> Iterator[dict[str, Any]]:
        """POST and yield parsed SSE ``data:`` messages.

        Parses the ``data: <json>`` framing used by ``/api/stream_search``.
        Stops on the ``[DONE]`` sentinel.
        """
        req = self._build_request("POST", path, json_body=json_body)
        self._log_request(req)

        effective_timeout = httpx.Timeout(timeout if timeout is not None else self._timeout)
        try:
            with self._http.stream("POST", path, json=json_body, timeout=effective_timeout) as r:
                self._log_response_status(r)
                self._raise_for_status(r)
                yield from self._parse_sse(r)
        except httpx.ConnectError as exc:
            raise ServerConnectionError(f"Cannot reach {self._base_url}: {exc}") from exc

    # -- Lifecycle ------------------------------------------------------------

    def close(self) -> None:
        self._http.close()

    # -- Internal helpers -----------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        extra_headers: dict[str, str] | None = None,
        timeout: int | None = None,
    ) -> httpx.Response:
        req = self._build_request(
            method,
            path,
            params=params,
            json_body=json_body,
            extra_headers=extra_headers,
        )
        self._log_request(req)

        if timeout is not None:
            req.extensions["timeout"] = httpx.Timeout(timeout).as_dict()
        try:
            resp = self._http.send(req)
        except httpx.ConnectError as exc:
            raise ServerConnectionError(f"Cannot reach {self._base_url}: {exc}") from exc

        self._log_response(resp)
        self._raise_for_status(resp)
        return resp

    def _build_request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> httpx.Request:
        return self._http.build_request(
            method,
            path,
            params=params,
            json=json_body,
            headers=extra_headers,
        )

    # -- SSE parser -----------------------------------------------------------

    @staticmethod
    def _parse_sse(response: httpx.Response) -> Iterator[dict[str, Any]]:
        """Parse a text/event-stream response into JSON messages."""
        buffer = ""
        for chunk in response.iter_text():
            buffer += chunk
            # SSE messages are separated by double newlines.
            while "\n\n" in buffer:
                message, buffer = buffer.split("\n\n", 1)
                message = message.strip()
                if not message:
                    continue

                # Extract the ``data:`` payload.
                for line in message.splitlines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == _SSE_DONE_SENTINEL:
                            return
                        yield json.loads(data)

    # -- Error handling -------------------------------------------------------

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        """Raise a typed error for non-2xx responses."""
        if response.is_success:
            return

        # Try to parse SourceBot's structured error body.
        message = f"HTTP {response.status_code}"
        error_code = ""
        try:
            body = response.json()
            if isinstance(body, dict):
                message = body.get("message", message)
                error_code = body.get("errorCode", "")
        except Exception:  # noqa: S110
            pass

        if response.status_code in (401, 403):
            raise AuthError(message)

        raise ApiError(
            message,
            status_code=response.status_code,
            error_code=error_code,
        )

    # -- Verbose logging (to stderr) ------------------------------------------

    def _log_request(self, req: httpx.Request) -> None:
        if not self._verbose:
            return
        _err(f"> {req.method} {req.url}")
        for key, val in req.headers.items():
            # Never log the actual token value.
            if key.lower() == "authorization":
                val = "Bearer ***"
            _err(f"> {key}: {val}")
        _err("")

    def _log_response_status(self, resp: httpx.Response) -> None:
        if not self._verbose:
            return
        _err(f"< {resp.status_code} {resp.reason_phrase}")
        _err("")

    def _log_response(self, resp: httpx.Response) -> None:
        if not self._verbose:
            return
        _err(f"< {resp.status_code} {resp.reason_phrase}")
        for key, val in resp.headers.items():
            _err(f"< {key}: {val}")
        _err("")


def _err(msg: str) -> None:
    """Write a line to stderr."""
    sys.stderr.write(msg + "\n")
