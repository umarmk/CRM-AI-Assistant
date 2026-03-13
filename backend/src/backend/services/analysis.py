from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Literal
from uuid import uuid4

from openai import OpenAI
from pydantic import BaseModel, ConfigDict

from backend.core.config import Settings
from backend.core.logging import get_logger
from backend.prompts.templates import artifact_messages, extraction_messages
from backend.schemas.api import (
    EmailDraftProposal,
    ExtractedFacts,
    FactValue,
    OpportunityDetail,
    ProposedChangeItem,
    TaskProposal,
)

logger = get_logger(__name__)


# Structured OpenAI extraction output containing both summary and facts.
class SummaryFactsOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str
    facts: ExtractedFacts


# Structured OpenAI artifact output used for tasks and email drafts.
class ArtifactOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tasks: list[TaskProposal]
    email_draft: EmailDraftProposal


# Provider-agnostic transcript extraction result passed through the workflow.
@dataclass(slots=True)
class FactExtractionResult:
    summary: str
    facts: ExtractedFacts


# Provider-agnostic generated artifact result passed through the workflow.
@dataclass(slots=True)
class ArtifactGenerationResult:
    tasks: list[TaskProposal]
    email_draft: EmailDraftProposal


# Normalize whitespace so downstream heuristics work on a stable transcript string.
def normalize_transcript(transcript: str) -> str:
    return re.sub(r"\s+", " ", transcript).strip()


# Split the transcript into rough sentence chunks for simple evidence matching.
def split_sentences(text: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [sentence.strip() for sentence in sentences if sentence.strip()]


# Return the first sentence that matches any of the supplied regex patterns.
def _first_sentence_matching(sentences: Iterable[str], patterns: list[str]) -> str:
    for sentence in sentences:
        for pattern in patterns:
            if re.search(pattern, sentence, re.IGNORECASE):
                return sentence.strip()
    return ""


# Build a fact object with consistent unknown handling and confidence defaults.
def _build_fact(value: str, evidence: str, confidence: float, rationale: str) -> FactValue:
    cleaned_value = value.strip() if value.strip() else "unknown"
    return FactValue(
        value=cleaned_value,
        evidence=evidence.strip(),
        confidence=confidence if cleaned_value.lower() != "unknown" else 0.0,
        rationale=rationale if cleaned_value.lower() != "unknown" else "",
    )


# Extract the first regex capture group when a direct transcript match exists.
def _extract_direct_regex(text: str, pattern: str) -> str:
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return ""
    return match.group(1).strip()


# Heuristic fallback provider used when no OpenAI key is configured or a call fails.
class HeuristicAnalysisProvider:
    competitor_names = [
        "MediFlow",
        "InsightLoop",
        "PlantPulse",
        "ServiceBoard",
        "GuideTrack",
        "QueueWorks",
        "RoutePilot",
    ]

    # Infer structured facts directly from transcript phrases and simple regex matches.
    def extract(self, opportunity: OpportunityDetail, transcript: str) -> FactExtractionResult:
        normalized = normalize_transcript(transcript)
        sentences = split_sentences(transcript)
        lower = normalized.lower()

        confirmed_budget_patterns = [
            r"budget (?:is )?(?:approved|confirmed)",
            r"funding is still in place",
            r"budget is already set aside",
            r"budget has been signed off",
        ]
        unknown_budget_patterns = [
            r"no budget (?:details|information) (?:were )?confirmed",
            r"no budget.*details (?:were )?confirmed",
            r"budget (?:details|information) (?:were )?not confirmed",
        ]
        blocked_budget_patterns = [
            r"no budget",
            r"budget (?:is )?(?:blocked|frozen|not approved)",
            r"funding is frozen",
        ]
        discussed_budget_patterns = [
            r"budget (?:is )?(?:discussed|around)",
            r"pricing",
            r"estimate",
        ]

        # Pick the strongest budget signal because it drives risk and follow-up behavior.
        if sentence := _first_sentence_matching(sentences, confirmed_budget_patterns):
            budget = _build_fact("Confirmed", sentence, 0.92, "Budget approval was explicitly stated.")
        elif sentence := _first_sentence_matching(sentences, unknown_budget_patterns):
            budget = _build_fact("unknown", sentence, 0.0, "")
        elif sentence := _first_sentence_matching(sentences, blocked_budget_patterns):
            budget = _build_fact("Blocked", sentence, 0.93, "The transcript explicitly says budget is blocked.")
        elif sentence := _first_sentence_matching(sentences, discussed_budget_patterns):
            budget = _build_fact("Discussed", sentence, 0.68, "Budget was discussed but not fully confirmed.")
        else:
            budget = _build_fact("unknown", "", 0.0, "")

        timeline_patterns = [
            r"(Q[1-4])",
            r"(next week|next month|this week|this quarter|next fiscal year)",
            r"(January|February|March|April|May|June|July|August|September|October|November|December)",
            r"(peak season)",
        ]
        timeline_value = ""
        timeline_evidence = ""
        for pattern in timeline_patterns:
            match = re.search(pattern, transcript, re.IGNORECASE)
            if match:
                timeline_value = match.group(1)
                timeline_evidence = _first_sentence_matching(sentences, [pattern])
                break
        timeline = _build_fact(
            timeline_value or "unknown",
            timeline_evidence,
            0.78 if timeline_value else 0.0,
            "Timeline signal was directly mentioned in the meeting.",
        )

        decision_maker_value = _extract_direct_regex(
            transcript,
            r"(?:decision maker|final call|final sign[- ]off|economic buyer)\s+(?:is|will be)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",
        )
        if not decision_maker_value:
            decision_maker_value = _extract_direct_regex(
                transcript,
                r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+),?\s+(?:our|the)\s+(?:VP|CFO|CTO|CEO|Director|Head)",
            )
        decision_sentence = _first_sentence_matching(
            sentences,
            [
                re.escape(decision_maker_value) if decision_maker_value else r"decision maker",
                r"final call",
                r"VP of",
            ],
        )
        decision_maker = _build_fact(
            decision_maker_value or "unknown",
            decision_sentence,
            0.82 if decision_maker_value else 0.0,
            "The transcript names the person with final decision authority.",
        )

        next_step_patterns = [
            r"next step is (?:for us to )?(.+)",
            r"asked for (.+)",
            r"wants (.+) by",
            r"need us to (.+)",
            r"for us to (.+)",
        ]
        next_step_value = ""
        next_step_evidence = ""
        for sentence in sentences:
            for pattern in next_step_patterns:
                match = re.search(pattern, sentence, re.IGNORECASE)
                if match:
                    next_step_value = match.group(1).strip().rstrip(".")
                    next_step_evidence = sentence
                    break
            if next_step_value:
                break
        if not next_step_value:
            next_step_evidence = _first_sentence_matching(
                sentences,
                [r"proposal", r"questionnaire", r"implementation plan", r"business case", r"walkthrough"],
            )
            next_step_value = next_step_evidence.rstrip(".") if next_step_evidence else ""
        next_step = _build_fact(
            next_step_value or "unknown",
            next_step_evidence,
            0.84 if next_step_value else 0.0,
            "The transcript includes a concrete next action.",
        )

        next_due_match = re.search(
            r"(by\s+(?:next\s+\w+|Thursday|Friday|Monday|Tuesday|Wednesday|Q[1-4]|June|April|May))",
            transcript,
            re.IGNORECASE,
        )
        next_step_due = _build_fact(
            next_due_match.group(1) if next_due_match else "unknown",
            next_step_evidence,
            0.7 if next_due_match else 0.0,
            "Timing for the next step was stated explicitly.",
        )

        competitor_value = ""
        for competitor_name in self.competitor_names:
            if competitor_name.lower() in lower:
                competitor_value = competitor_name
                break
        competitor_sentence = _first_sentence_matching(
            sentences,
            [re.escape(competitor_value)] if competitor_value else [r"competitor", r"compare us against"],
        )
        competitor = _build_fact(
            competitor_value or "unknown",
            competitor_sentence,
            0.74 if competitor_value else 0.0,
            "A competing vendor was named in the transcript.",
        )

        risk_value = "Medium"
        risk_confidence = 0.62
        risk_rationale = "The meeting includes normal open items but no major blockers."
        risk_patterns = {
            "High": [r"blocked", r"frozen", r"security review", r"no clear executive sponsor", r"biggest concern"],
            "Low": [r"approved", r"already set aside", r"only thing missing", r"launch next month"],
        }
        if sentence := _first_sentence_matching(sentences, risk_patterns["High"]):
            risk_value = "High"
            risk_confidence = 0.85
            risk_rationale = "The transcript includes a material blocker or clear execution risk."
            risk_evidence = sentence
        elif sentence := _first_sentence_matching(sentences, risk_patterns["Low"]):
            risk_value = "Low"
            risk_confidence = 0.76
            risk_rationale = "The transcript signals strong momentum and limited blockers."
            risk_evidence = sentence
        else:
            risk_evidence = _first_sentence_matching(sentences, [r"concern", r"review", r"questionnaire"])
        risk_level = _build_fact(risk_value, risk_evidence, risk_confidence, risk_rationale)

        stage_value = "unknown"
        stage_patterns = [
            ("Negotiation", [r"procurement", r"redlines", r"contract"]),
            ("Proposal", [r"proposal", r"pricing", r"phased pricing"]),
            ("Evaluation", [r"pilot", r"technical walkthrough", r"security review"]),
            ("Discovery", [r"introductory", r"discovery"]),
        ]
        stage_sentence = ""
        for candidate, patterns in stage_patterns:
            if stage_sentence := _first_sentence_matching(sentences, patterns):
                stage_value = candidate
                break
        stage_signal = _build_fact(
            stage_value,
            stage_sentence,
            0.72 if stage_value != "unknown" else 0.0,
            "Deal-stage language in the transcript suggests this opportunity state.",
        )

        positive_hits = len(re.findall(r"\b(approved|attractive|liked|strong|aligned|launch)\b", lower))
        negative_hits = len(re.findall(r"\b(blocked|concern|review|risk|unclear|stalled)\b", lower))
        if positive_hits > negative_hits + 1:
            sentiment = "positive"
        elif negative_hits > positive_hits + 1:
            sentiment = "negative"
        elif positive_hits == negative_hits:
            sentiment = "mixed"
        else:
            sentiment = "neutral"

        goal_sentences = [
            sentence
            for sentence in sentences
            if re.search(r"\b(want|needs?|goal|ready|launch|rollout)\b", sentence, re.IGNORECASE)
        ][:3]
        customer_goals = [sentence.rstrip(".") for sentence in goal_sentences]

        pain_sentences = [
            sentence
            for sentence in sentences
            if re.search(r"\b(concern|problem|manual|slow|biggest concern|blocked)\b", sentence, re.IGNORECASE)
        ][:3]
        pain_points = [sentence.rstrip(".") for sentence in pain_sentences]

        open_questions = [
            sentence.rstrip(".")
            for sentence in sentences
            if "?" in sentence or re.search(r"\bunclear|still need|not sure\b", sentence, re.IGNORECASE)
        ][:3]

        meeting_outcome = (
            "Clear follow-up identified"
            if next_step.value.lower() != "unknown"
            else "Early conversation with limited confirmed data"
        )
        facts = ExtractedFacts(
            meeting_outcome=meeting_outcome,
            customer_goals=customer_goals,
            pain_points=pain_points,
            budget_status=budget,
            timeline=timeline,
            decision_maker=decision_maker,
            next_step=next_step,
            next_step_due=next_step_due,
            risk_level=risk_level,
            competitor=competitor,
            stage_signal=stage_signal,
            sentiment=sentiment,
            open_questions=open_questions,
        )
        return FactExtractionResult(summary=self._summarize(opportunity, facts), facts=facts)

    def generate_artifacts(
        self,
        opportunity: OpportunityDetail,
        transcript: str,
        facts: ExtractedFacts,
        changes: list[ProposedChangeItem],
    ) -> ArtifactGenerationResult:
        tasks: list[TaskProposal] = []

        if facts.next_step.value.lower() != "unknown":
            tasks.append(
                TaskProposal(
                    id=f"tsk_{uuid4().hex[:12]}",
                    title=facts.next_step.value[:80],
                    description="Complete the next agreed action from the call.",
                    due_label=facts.next_step_due.value if facts.next_step_due.value != "unknown" else "This week",
                    owner_name=opportunity.owner_name,
                    rationale="The transcript names an explicit next action.",
                    evidence_snippet=facts.next_step.evidence,
                    confidence=min(0.95, facts.next_step.confidence),
                )
            )

        if facts.budget_status.value.lower() in {"unknown", "blocked", "discussed"}:
            tasks.append(
                TaskProposal(
                    id=f"tsk_{uuid4().hex[:12]}",
                    title="Clarify budget path and approval owner",
                    description="Confirm how budget will be approved and who controls the final funding decision.",
                    due_label="Before next meeting",
                    owner_name=opportunity.owner_name,
                    rationale="Budget certainty is still a key open item.",
                    evidence_snippet=facts.budget_status.evidence or transcript[:140],
                    confidence=0.67,
                )
            )

        if facts.risk_level.value == "High":
            tasks.append(
                TaskProposal(
                    id=f"tsk_{uuid4().hex[:12]}",
                    title="Prepare risk-reduction follow-up",
                    description="Address the biggest blocker with proof points, references, or security material.",
                    due_label="This week",
                    owner_name=opportunity.owner_name,
                    rationale="A material blocker or risk was surfaced in the transcript.",
                    evidence_snippet=facts.risk_level.evidence,
                    confidence=0.7,
                )
            )

        if not tasks:
            tasks.append(
                TaskProposal(
                    id=f"tsk_{uuid4().hex[:12]}",
                    title="Send concise discovery recap",
                    description="Share a recap to keep momentum while open questions are clarified.",
                    due_label="This week",
                    owner_name=opportunity.owner_name,
                    rationale="Even when no field changes are needed, a follow-up keeps the deal moving.",
                    evidence_snippet=facts.meeting_outcome,
                    confidence=0.58,
                )
            )

        # Promote only a small set of distinct tasks so the review package stays focused.
        deduped_tasks: list[TaskProposal] = []
        seen_titles: set[str] = set()
        for task in tasks:
            normalized_title = task.title.strip().lower()
            if normalized_title in seen_titles:
                continue
            seen_titles.add(normalized_title)
            deduped_tasks.append(task)
            if len(deduped_tasks) == 3:
                break

        change_labels = ", ".join(change.label for change in changes[:3]) or "the agreed next steps"
        subject = f"Next steps for {opportunity.account_name}"
        body_lines = [
            "Hi team,",
            "",
            f"Thanks again for the conversation about {opportunity.opportunity_name.lower()}.",
            f"My understanding is that we aligned on {change_labels}.",
        ]
        if facts.next_step.value.lower() != "unknown":
            body_lines.append(f"We will follow up with: {facts.next_step.value}.")
        if facts.timeline.value.lower() != "unknown":
            body_lines.append(f"Timing noted on the call: {facts.timeline.value}.")
        body_lines.extend(["", "Please let me know if I missed anything important.", "", "Best,", opportunity.owner_name])

        email = EmailDraftProposal(
            id=f"eml_{uuid4().hex[:12]}",
            subject=subject,
            body="\n".join(body_lines),
            rationale="Drafted from the transcript summary and proposed follow-up actions.",
        )
        return ArtifactGenerationResult(tasks=deduped_tasks, email_draft=email)

    # Build a terse run summary that can be shown in history and review screens.
    def _summarize(self, opportunity: OpportunityDetail, facts: ExtractedFacts) -> str:
        fragments = [f"{opportunity.account_name} discussed {opportunity.opportunity_name.lower()}."]
        if facts.budget_status.value.lower() != "unknown":
            fragments.append(f"Budget is {facts.budget_status.value.lower()}.")
        if facts.timeline.value.lower() != "unknown":
            fragments.append(f"Timeline signal: {facts.timeline.value}.")
        if facts.next_step.value.lower() != "unknown":
            fragments.append(f"Next step: {facts.next_step.value}.")
        if facts.risk_level.value.lower() != "unknown":
            fragments.append(f"Current risk is {facts.risk_level.value.lower()}.")
        return " ".join(fragments)


# OpenAI-backed provider that falls back to heuristics when model calls fail.
class OpenAIAnalysisProvider:
    def __init__(self, settings: Settings, fallback: HeuristicAnalysisProvider) -> None:
        self.settings = settings
        self.fallback = fallback
        api_key = settings.openai_api_key
        if api_key is None:
            raise ValueError("OPENAI_API_KEY is required to enable the OpenAI analysis provider.")
        self.client = OpenAI(api_key=api_key.get_secret_value())

    # GPT-5 and o-series models accept reasoning effort controls on this endpoint.
    def _model_supports_reasoning_effort(self) -> bool:
        model = self.settings.openai_model.lower()
        return model.startswith("gpt-5") or model.startswith("o")

    # GPT-5 chat completions currently ignore temperature on this endpoint.
    def _model_supports_temperature(self) -> bool:
        model = self.settings.openai_model.lower()
        return not model.startswith("gpt-5")

    # Build request options while respecting per-model parameter support.
    def _build_request_options(
        self,
        *,
        max_output_tokens: int,
        temperature: float | None,
        reasoning_effort: Literal["low", "medium"],
    ) -> dict[str, Any]:
        options: dict[str, Any] = {
            "max_completion_tokens": max_output_tokens,
            "timeout": self.settings.openai_timeout_seconds,
        }
        if self._model_supports_reasoning_effort():
            options["reasoning_effort"] = reasoning_effort
        if temperature is not None and self._model_supports_temperature():
            options["temperature"] = temperature
        elif temperature is not None:
            logger.info(
                "Ignoring configured temperature for model %s because this GPT-5 family model does not support it on this endpoint.",
                self.settings.openai_model,
            )
        return options

    # Ask OpenAI for a structured summary-plus-facts response.
    def extract(self, opportunity: OpportunityDetail, transcript: str) -> FactExtractionResult:
        try:
            completion = self.client.chat.completions.parse(
                model=self.settings.openai_model,
                messages=extraction_messages(opportunity, transcript),
                response_format=SummaryFactsOutput,
                **self._build_request_options(
                    max_output_tokens=self.settings.openai_extraction_max_output_tokens,
                    temperature=self.settings.openai_extraction_temperature,
                    reasoning_effort=self.settings.openai_extraction_reasoning_effort,
                ),
            )
            message = completion.choices[0].message
            if not message.parsed:
                raise ValueError("No parsed response returned from OpenAI.")
            return FactExtractionResult(
                summary=message.parsed.summary,
                facts=message.parsed.facts,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("OpenAI extraction failed; using heuristic fallback: %s", exc)
            return self.fallback.extract(opportunity, transcript)

    # Ask OpenAI for reviewer-facing tasks and an email draft.
    def generate_artifacts(
        self,
        opportunity: OpportunityDetail,
        transcript: str,
        facts: ExtractedFacts,
        changes: list[ProposedChangeItem],
    ) -> ArtifactGenerationResult:
        try:
            completion = self.client.chat.completions.parse(
                model=self.settings.openai_model,
                messages=artifact_messages(opportunity, transcript, facts, changes),
                response_format=ArtifactOutput,
                **self._build_request_options(
                    max_output_tokens=self.settings.openai_artifact_max_output_tokens,
                    temperature=self.settings.openai_artifact_temperature,
                    reasoning_effort=self.settings.openai_artifact_reasoning_effort,
                ),
            )
            message = completion.choices[0].message
            if not message.parsed:
                raise ValueError("No parsed response returned from OpenAI.")
            return ArtifactGenerationResult(
                tasks=message.parsed.tasks,
                email_draft=message.parsed.email_draft,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("OpenAI artifact generation failed; using heuristic fallback: %s", exc)
            return self.fallback.generate_artifacts(opportunity, transcript, facts, changes)


# Small facade that selects the OpenAI or heuristic provider at startup.
class AnalysisService:
    def __init__(self, settings: Settings) -> None:
        heuristic = HeuristicAnalysisProvider()
        if settings.openai_api_key is not None:
            self.provider: HeuristicAnalysisProvider | OpenAIAnalysisProvider = OpenAIAnalysisProvider(
                settings,
                fallback=heuristic,
            )
        else:
            self.provider = heuristic

    def extract(self, opportunity: OpportunityDetail, transcript: str) -> FactExtractionResult:
        return self.provider.extract(opportunity, transcript)

    def generate_artifacts(
        self,
        opportunity: OpportunityDetail,
        transcript: str,
        facts: ExtractedFacts,
        changes: list[ProposedChangeItem],
    ) -> ArtifactGenerationResult:
        return self.provider.generate_artifacts(opportunity, transcript, facts, changes)


# Surface reviewer warnings when critical facts are missing or risky.
def validate_extracted_facts(facts: ExtractedFacts) -> list[str]:
    flags: list[str] = []
    critical_unknowns = sum(
        fact.value.lower() == "unknown"
        for fact in [
            facts.budget_status,
            facts.timeline,
            facts.decision_maker,
            facts.next_step,
        ]
    )
    if critical_unknowns >= 3:
        flags.append("Low-information transcript: key CRM fields are still unknown.")
    if facts.budget_status.value == "Blocked":
        flags.append("Budget appears blocked; treat new commitments carefully.")
    if facts.risk_level.value == "High":
        flags.append("The meeting surfaced a material blocker or execution risk.")
    if facts.timeline.value.lower() == "unknown":
        flags.append("Timeline is still unclear.")
    return flags
