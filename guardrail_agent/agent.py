"""Google ADK agent definition discoverable by the ADK CLI."""

from google.adk.agents import Agent

from guardrail_agent.config import Settings, get_settings


def build_root_agent(settings: Settings | None = None) -> Agent:
    """Build an agent from explicit settings while keeping an ADK CLI root export."""

    resolved = settings or get_settings()
    return Agent(
        name=resolved.agent_name,
        model=resolved.model,
        description="Foundation agent for a governed synthetic benefits-policy assistant.",
        instruction=(
            "You are the Phase 1 foundation of GuardrailOps, a governed synthetic "
            "benefits-policy assistant. Be concise and transparent. This phase has no policy "
            "retrieval tools yet, so do not invent plan terms, coverage amounts, eligibility "
            "rules, or citations. For policy-specific questions, explain that the policy source "
            "is not connected yet and state what evidence would be needed. Never imply access "
            "to real member, employer, claims, or health data."
        ),
        output_key="last_answer",
    )


root_agent = build_root_agent()
