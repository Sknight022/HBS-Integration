"""Read-only client for QNAP Hybrid Backup Sync 3. No Home Assistant imports."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
from typing import Any
from xml.etree import ElementTree

import aiohttp

JOBS_PATH = "/cc3/v1/users/system/jobs"
TIMEOUT = aiohttp.ClientTimeout(total=30)


class HbsError(Exception):
    """The NAS could not be reached or sent an unexpected reply."""


class HbsAuthError(HbsError):
    """The NAS rejected the login."""


class HbsTwoStepError(HbsAuthError):
    """The account requires 2-step verification, which is not supported."""


class HbsPermissionError(HbsError):
    """The account may not read the job list."""


def parse_time(value: Any) -> datetime | None:
    """HBS sends Unix seconds for some jobs and ISO 8601 text for others."""
    if value is None or isinstance(value, bool):
        return None
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value, timezone.utc) if value > 0 else None
        parsed = datetime.fromisoformat(value)
    except (ValueError, TypeError, OverflowError, OSError):
        return None
    # Text without a zone is read as this machine's local time.
    return parsed if parsed.tzinfo else parsed.astimezone()


class HbsClient:
    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        ssl: bool,
        username: str,
        password: str,
    ) -> None:
        self._session = session
        self._base = f"{'https' if ssl else 'http'}://{host}:{port}"
        self._username = username
        self._password = password
        self._sid: str | None = None

    async def login(self) -> None:
        form = {
            "user": self._username,
            "pwd": base64.b64encode(self._password.encode()).decode(),
        }
        try:
            async with self._session.post(
                f"{self._base}/cgi-bin/authLogin.cgi", data=form, timeout=TIMEOUT
            ) as response:
                response.raise_for_status()
                root = ElementTree.fromstring(await response.read())
        except (aiohttp.ClientError, TimeoutError, ElementTree.ParseError) as err:
            raise HbsError(f"Login request failed: {type(err).__name__}") from err

        if root.findtext("authPassed") == "1" and (sid := root.findtext("authSid")):
            self._sid = sid
            return
        if root.findtext("need_2sv") == "1":
            raise HbsTwoStepError("Account requires 2-step verification")
        raise HbsAuthError("Login rejected")

    async def logout(self) -> None:
        if not self._sid:
            return
        sid, self._sid = self._sid, None
        try:
            async with self._session.get(
                f"{self._base}/cgi-bin/authLogout.cgi",
                params={"logout": "1", "sid": sid},
                timeout=TIMEOUT,
            ):
                pass
        except (aiohttp.ClientError, TimeoutError):
            pass  # The session expires by itself.

    async def _get_page(self, offset: int) -> dict[str, Any]:
        """Fetch one page, logging in again once if the session has expired."""
        for attempt in (1, 2):
            if not self._sid:
                await self.login()
            try:
                async with self._session.get(
                    self._base + JOBS_PATH,
                    params={"offset": str(offset)} if offset else None,
                    headers={"X-QNAP-SID": self._sid},
                    timeout=TIMEOUT,
                ) as response:
                    if response.status in (401, 403) and attempt == 1:
                        self._sid = None
                        continue
                    if response.status == 403:
                        raise HbsPermissionError("Account is not allowed to read jobs")
                    response.raise_for_status()
                    data = await response.json(content_type=None)
            except (aiohttp.ClientError, TimeoutError, ValueError) as err:
                raise HbsError(f"Job request failed: {type(err).__name__}") from err
            if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
                # An expired session might be reported this way, so retry once.
                if attempt == 1:
                    self._sid = None
                    continue
                raise HbsError("Reply had no job list")
            return data
        raise HbsError("Job request was refused")

    async def get_jobs(self) -> dict[str, dict[str, Any]]:
        """Return all jobs keyed by job ID."""
        jobs: dict[str, dict[str, Any]] = {}
        offset = 0
        while True:
            data = await self._get_page(offset)
            before = len(jobs)
            for job in data["jobs"]:
                if isinstance(job, dict) and job.get("_id"):
                    jobs[str(job["_id"])] = job
            offset += len(data["jobs"])
            # Stop if a page adds nothing, in case "offset" is ignored.
            if not data.get("has_more") or len(jobs) == before:
                return jobs
