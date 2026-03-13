from __future__ import annotations

from backend.models import FollowUpTask


class TaskAdapter:
    def apply(
        self,
        task: FollowUpTask,
        *,
        approved: bool,
        title: str | None,
        description: str | None,
        due_label: str | None,
    ) -> dict:
        if not approved:
            task.status = "rejected"
            return {"task_id": task.id, "status": "rejected"}

        final_title = (title or task.title).strip()
        final_description = (description or task.description).strip()
        final_due_label = (due_label or task.due_label).strip()

        if (
            task.status == "approved"
            and task.approved_title == final_title
            and task.approved_description == final_description
            and task.approved_due_label == final_due_label
        ):
            return {"task_id": task.id, "status": "skipped", "title": final_title}

        task.approved_title = final_title
        task.approved_description = final_description
        task.approved_due_label = final_due_label
        task.status = "approved"
        return {"task_id": task.id, "status": "applied", "title": final_title}
