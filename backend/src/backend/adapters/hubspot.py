from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx


class HubSpotClientError(RuntimeError):
    pass


class HubSpotClient:
    def __init__(self, *, access_token: str, base_url: str) -> None:
        self.access_token = access_token
        self.base_url = base_url.rstrip("/")
        self._association_type_cache: dict[tuple[str, str], int] = {}

    def create_deal(self, properties: dict[str, str]) -> dict[str, str]:
        data = self._request("POST", "/crm/v3/objects/deals", json={"properties": properties})
        object_id = str(data["id"])
        return {"id": object_id, "url": f"{self.base_url}/crm/v3/objects/deals/{object_id}"}

    def create_note(self, *, deal_id: str, body: str) -> dict[str, str]:
        association_type_id = self._association_type_id("notes", "deals")
        data = self._request(
            "POST",
            "/crm/v3/objects/notes",
            json={
                "properties": {
                    "hs_note_body": body,
                    "hs_timestamp": self._timestamp(),
                },
                "associations": [
                    self._association_payload(
                        to_object_id=deal_id,
                        category="HUBSPOT_DEFINED",
                        type_id=association_type_id,
                    )
                ],
            },
        )
        object_id = str(data["id"])
        return {"id": object_id, "url": f"{self.base_url}/crm/v3/objects/notes/{object_id}"}

    def create_task(
        self,
        *,
        deal_id: str,
        subject: str,
        body: str,
        due_label: str,
        owner_id: str,
    ) -> dict[str, str]:
        association_type_id = self._association_type_id("tasks", "deals")
        properties = {
            "hs_task_subject": subject,
            "hs_task_body": body,
            "hs_task_status": "NOT_STARTED",
            "hs_task_priority": "MEDIUM",
            "hs_timestamp": self._due_timestamp_ms(due_label),
            "hubspot_owner_id": owner_id,
        }
        data = self._request(
            "POST",
            "/crm/v3/objects/tasks",
            json={
                "properties": properties,
                "associations": [
                    self._association_payload(
                        to_object_id=deal_id,
                        category="HUBSPOT_DEFINED",
                        type_id=association_type_id,
                    )
                ],
            },
        )
        object_id = str(data["id"])
        return {"id": object_id, "url": f"{self.base_url}/crm/v3/objects/tasks/{object_id}"}

    def _association_type_id(self, from_object: str, to_object: str) -> int:
        cache_key = (from_object, to_object)
        if cache_key in self._association_type_cache:
            return self._association_type_cache[cache_key]

        data = self._request("GET", f"/crm/v4/associations/{from_object}/{to_object}/labels")
        for item in data.get("results", []):
            if item.get("category") == "HUBSPOT_DEFINED" and item.get("typeId") is not None:
                type_id = int(item["typeId"])
                self._association_type_cache[cache_key] = type_id
                return type_id
        raise HubSpotClientError(f"HubSpot association label not found for {from_object}->{to_object}.")

    def _request(self, method: str, path: str, *, json: dict[str, Any] | None = None) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(base_url=self.base_url, headers=headers, timeout=20.0) as client:
                response = client.request(method, path, json=json)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            raise HubSpotClientError(
                f"HubSpot request failed with status {exc.response.status_code}."
            ) from exc
        except httpx.HTTPError as exc:
            raise HubSpotClientError("HubSpot request failed.") from exc

    @staticmethod
    def _association_payload(*, to_object_id: str, category: str, type_id: int) -> dict[str, Any]:
        return {
            "to": {"id": to_object_id},
            "types": [{"associationCategory": category, "associationTypeId": type_id}],
        }

    @staticmethod
    def _timestamp() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _due_timestamp_ms(due_label: str) -> str:
        now = datetime.now(UTC)
        due_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        normalized = due_label.strip().lower()

        if normalized == "today":
            pass
        elif normalized == "tomorrow":
            due_date += timedelta(days=1)
        elif normalized.startswith("next "):
            weekdays = {
                "monday": 0,
                "tuesday": 1,
                "wednesday": 2,
                "thursday": 3,
                "friday": 4,
                "saturday": 5,
                "sunday": 6,
            }
            target = weekdays.get(normalized.removeprefix("next ").strip())
            if target is None:
                due_date += timedelta(days=1)
            else:
                days_ahead = (target - due_date.weekday()) % 7
                due_date += timedelta(days=days_ahead or 7)
        else:
            due_date += timedelta(days=1)

        return str(int(due_date.timestamp() * 1000))
