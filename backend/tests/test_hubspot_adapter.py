from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from backend.adapters.hubspot import HubSpotClient


class CapturingHubSpotClient(HubSpotClient):
    def __init__(self) -> None:
        super().__init__(access_token="token", base_url="https://hubapi.test")
        self.requests: list[dict[str, Any]] = []

    def _association_type_id(self, from_object: str, to_object: str) -> int:
        assert (from_object, to_object) == ("tasks", "deals")
        return 216

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.requests.append({"method": method, "path": path, "json": json})
        return {"id": "task-1"}


def test_create_task_sends_due_timestamp_milliseconds_without_natural_language_reminder(
    monkeypatch,
) -> None:
    fixed_now = datetime(2026, 5, 6, 10, 30, tzinfo=UTC)
    monkeypatch.setattr("backend.adapters.hubspot.datetime", _FixedDateTime(fixed_now))
    client = CapturingHubSpotClient()

    result = client.create_task(
        deal_id="deal-1",
        subject="Send recap",
        body="Send the security recap.",
        due_label="next Tuesday",
        owner_id="owner-123",
    )

    assert result == {"id": "task-1", "url": "https://hubapi.test/crm/v3/objects/tasks/task-1"}
    payload = client.requests[0]["json"]
    properties = payload["properties"]
    assert properties["hs_timestamp"] == "1778544000000"
    assert "hs_task_reminders" not in properties


class _FixedDateTime:
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now(self, tz: UTC) -> datetime:
        return self._now.astimezone(tz)
