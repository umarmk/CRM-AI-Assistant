from __future__ import annotations

from backend.models import EmailDraft


class EmailDraftAdapter:
    def apply(self, email_draft: EmailDraft, *, approved: bool, subject: str | None, body: str | None) -> dict:
        if not approved:
            email_draft.status = "rejected"
            return {"status": "rejected"}

        final_subject = (subject or email_draft.subject).strip()
        final_body = (body or email_draft.body).strip()

        if (
            email_draft.status == "approved"
            and email_draft.approved_subject == final_subject
            and email_draft.approved_body == final_body
        ):
            return {"status": "skipped", "subject": final_subject}

        email_draft.approved_subject = final_subject
        email_draft.approved_body = final_body
        email_draft.status = "approved"
        return {"status": "applied", "subject": final_subject}
