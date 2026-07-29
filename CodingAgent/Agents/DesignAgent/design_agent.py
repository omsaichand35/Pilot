import json

from langchain_core.messages import AIMessage, SystemMessage

from Agents.CodingAgent.Agents.DesignAgent.design_prompt import DESIGNER_SYSTEM_PROMPT
from Agents.CodingAgent.State.code_state import CodeState
from Agents.CodingAgent.config.config import llm, safe_llm_invoke
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm


def _fallback_design_contract() -> dict:
    return {
        "status": "DESIGNED",
        "platforms": ["web"],
        "product_type": "application",
        "audience": "general users",
        "design_goals": [
            "Create a polished, usable interface that fits the requested product.",
            "Make primary workflows clear on mobile, tablet, and desktop.",
            "Use consistent spacing, typography, color, and interaction states.",
        ],
        "visual_direction": {
            "tone": "clean, modern, purposeful",
            "layout": "responsive app-first layout with clear hierarchy and direct access to the core workflow",
            "typography": "system font stack with distinct heading, body, label, and control sizes",
            "color_system": "neutral foundation with restrained accent colors for actions, status, and focus",
            "spacing": "4px base scale using 8, 12, 16, 24, 32, and 48px rhythm",
            "depth": "subtle borders and shadows only where they clarify grouping",
            "motion": "short transitions for hover, focus, and state changes",
        },
        "responsive_strategy": {
            "mobile": "single-column layout with reachable controls and no horizontal overflow",
            "tablet": "two-column or split layout only when it improves scanning",
            "desktop": "use available width for denser information, persistent navigation, or side panels",
        },
        "screens": [
            {
                "name": "Main",
                "purpose": "Expose the primary product workflow immediately.",
                "layout": "structured header, primary content region, and contextual controls",
                "sections": ["navigation", "primary workspace", "supporting details", "status feedback"],
                "states": ["default", "empty", "error", "loading"],
                "responsive_behavior": "collapse secondary regions below the main workflow on small screens",
            }
        ],
        "components": [
            {
                "name": "Primary action",
                "role": "trigger the main user workflow",
                "states": ["default", "hover", "focus", "disabled"],
                "interaction": "clear pressed and focus feedback",
                "implementation_notes": "Use semantic button elements and visible focus styles.",
            }
        ],
        "implementation_guidance": {
            "target_stack": "match the user's requested platform and technology",
            "structure": ["app shell", "navigation", "main workspace", "feedback region"],
            "styling_strategy": "Use a consistent design system, responsive layout rules, and reusable component styling.",
            "interaction_model": ["state updates", "input handling", "empty/error/success feedback"],
            "accessibility": ["semantic structure", "labels for controls", "keyboard focus states", "clear feedback"],
            "platform_notes": [
                "For vanilla web, use semantic HTML, CSS custom properties, and small focused JavaScript modules.",
                "For framework web, map the design to reusable components and stateful views.",
                "For mobile or desktop, use native platform navigation, density, and control conventions.",
            ],
        },
        "implementation_constraints": [
            "Do not create a generic landing page when the user requested an app or tool.",
            "Keep text readable and prevent overlap across mobile and desktop.",
            "Implement visible hover, focus, disabled, empty, loading, and error states where relevant.",
        ],
        "acceptance_criteria": [
            "The first screen is usable for the main task.",
            "The layout works on mobile, tablet, and desktop widths.",
            "The visual system feels intentional rather than default browser styling.",
        ],
        "next_agent": "Coder",
    }


def design_agent(state: CodeState) -> dict:
    """Create a design contract for UI work before implementation."""
    prompt = SystemMessage(content=DESIGNER_SYSTEM_PROMPT)
    response = safe_llm_invoke(llm, [prompt] + list(state["messages"]))

    try:
        payload = parse_json_from_llm(response.content)
        payload["next_agent"] = "Coder"
    except Exception:
        payload = _fallback_design_contract()

    return {
        "messages": [AIMessage(content=json.dumps(payload, indent=2), name="Designer")],
        "next_step": "Coder",
    }
