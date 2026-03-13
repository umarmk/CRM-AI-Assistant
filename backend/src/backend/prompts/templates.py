from __future__ import annotations

from openai.types.chat import ChatCompletionMessageParam

from backend.schemas.api import ExtractedFacts, OpportunityDetail, ProposedChangeItem


def extraction_messages(
    opportunity: OpportunityDetail,
    transcript: str,
) -> list[ChatCompletionMessageParam]:
    return [
        {
            "role": "system",
            "content": (
                "You extract factual CRM updates from sales call transcripts. "
                "Never guess. Use 'unknown' when the transcript does not clearly support a value. "
                "Attach short evidence snippets for every important field and prefer precision over coverage."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Current opportunity context:\n{opportunity.model_dump_json(indent=2)}\n\n"
                f"Transcript:\n{transcript}\n\n"
                f"Return a meeting summary plus structured facts that match the schema for {ExtractedFacts.__name__}."
            ),
        },
    ]


def artifact_messages(
    opportunity: OpportunityDetail,
    transcript: str,
    facts: ExtractedFacts,
    changes: list[ProposedChangeItem],
) -> list[ChatCompletionMessageParam]:
    return [
        {
            "role": "system",
            "content": (
                "You draft follow-up artifacts for a sales representative. "
                "Keep outputs practical, concise, and grounded in the transcript. "
                "Do not invent commitments or timelines that are not supported by the transcript."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Opportunity:\n{opportunity.model_dump_json(indent=2)}\n\n"
                f"Transcript:\n{transcript}\n\n"
                f"Extracted facts:\n{facts.model_dump_json(indent=2)}\n\n"
                f"Proposed CRM changes:\n{[change.model_dump(mode='json') for change in changes]}\n\n"
                "Return only the structured follow-up task list and a plain-text follow-up email draft."
            ),
        },
    ]
