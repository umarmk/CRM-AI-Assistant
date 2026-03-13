from __future__ import annotations

TRANSCRIPT_SCENARIOS: list[dict[str, object]] = [
    {
        "id": "scenario_acme_budget_confirmed",
        "title": "Discovery call with clear budget and next step",
        "opportunity_id": "opp_acme_q3_expand",
        "expected_outcomes": [
            "Budget should move to Confirmed.",
            "Decision maker should identify Dana Ruiz.",
            "Next step should reference a proposal by next Tuesday.",
        ],
        "transcript": (
            "Thanks everyone. Dana Ruiz, our VP of Operations, said she will make the final call. "
            "They confirmed budget is approved for Q3 as long as the proposal stays under the current estimate. "
            "The team wants the rollout ready before peak season. Next step is for us to send the proposal by next Tuesday."
        ),
    },
    {
        "id": "scenario_northstar_security",
        "title": "Evaluation call with security review risk",
        "opportunity_id": "opp_northstar_security_review",
        "expected_outcomes": [
            "Risk should stay medium or move high.",
            "Tasks should mention the security questionnaire.",
        ],
        "transcript": (
            "Priya Shah said the pilot is still attractive, but security review needs to finish first. "
            "They asked for the questionnaire and architecture packet this week. "
            "MediFlow is still in the conversation, although our workflow depth looks better."
        ),
    },
    {
        "id": "scenario_beacon_budget_blocked",
        "title": "Budget remains blocked",
        "opportunity_id": "opp_beacon_budget_hold",
        "expected_outcomes": [
            "Risk should remain high.",
            "No stage progression should be proposed.",
        ],
        "transcript": (
            "The team likes the dashboard direction, but finance is still saying there is no budget this quarter. "
            "They asked us to come back in the next planning cycle with a tighter ROI story."
        ),
    },
    {
        "id": "scenario_summit_revision",
        "title": "Proposal revision requested",
        "opportunity_id": "opp_summit_proposal",
        "expected_outcomes": [
            "Next step should reference revised proposal.",
            "Budget should remain confirmed.",
        ],
        "transcript": (
            "Elena Torres confirmed funding is still in place. "
            "She wants a revised proposal with phased pricing by Friday so finance can review it before April planning."
        ),
    },
    {
        "id": "scenario_lighthouse_competitor",
        "title": "Competitive evaluation with technical concerns",
        "opportunity_id": "opp_lighthouse_competitive",
        "expected_outcomes": [
            "Competitor should remain ServiceBoard.",
            "Risk should increase because migration concerns were raised.",
        ],
        "transcript": (
            "They are still comparing us against ServiceBoard. "
            "The operations lead said data migration confidence is the biggest concern. "
            "Next step is a technical walkthrough with the platform team next week."
        ),
    },
    {
        "id": "scenario_orbit_fast_close",
        "title": "Quick win with strong alignment",
        "opportunity_id": "opp_orbit_quick_win",
        "expected_outcomes": [
            "Decision maker should stay Janelle Kim.",
            "Risk should stay low.",
        ],
        "transcript": (
            "Janelle Kim said the implementation plan is the only thing still missing. "
            "Budget is already set aside and they want to launch next month. "
            "She asked for the implementation plan by Thursday."
        ),
    },
    {
        "id": "scenario_cascade_conflict",
        "title": "Conflicting timeline statements",
        "opportunity_id": "opp_cascade_stalled",
        "expected_outcomes": [
            "Validation flags should mention conflicting information or uncertainty.",
        ],
        "transcript": (
            "One stakeholder said they want to move this quarter, but another said there may be no movement until next fiscal year. "
            "There is still no clear executive sponsor and GuideTrack keeps coming up in side conversations."
        ),
    },
    {
        "id": "scenario_harbor_procurement",
        "title": "Late-stage negotiation call",
        "opportunity_id": "opp_harbor_procurement",
        "expected_outcomes": [
            "Stage should stay Negotiation.",
            "Task should mention procurement redlines.",
        ],
        "transcript": (
            "Mina Alvarez said the deal is in procurement now. "
            "Budget is approved and they still need us to respond to the contract redlines before the end of the week."
        ),
    },
    {
        "id": "scenario_evergreen_no_update",
        "title": "No real CRM updates yet",
        "opportunity_id": "opp_evergreen_no_change",
        "expected_outcomes": [
            "No major CRM field changes should be proposed.",
        ],
        "transcript": (
            "This was mostly an introductory conversation. "
            "They are still learning what they want and no budget, timeline, or decision maker details were confirmed."
        ),
    },
    {
        "id": "scenario_vertex_exec_case",
        "title": "Executive business case request",
        "opportunity_id": "opp_vertex_exec_alignment",
        "expected_outcomes": [
            "Next step should mention executive business case.",
            "Risk may remain medium because board review is still pending.",
        ],
        "transcript": (
            "Carmen Diaz said the board review is still on track for Q2, but the CFO wants a stronger executive business case. "
            "QueueWorks was mentioned again, mostly because they already have an old contract there. "
            "Next step is for us to prepare the business case deck."
        ),
    },
]
