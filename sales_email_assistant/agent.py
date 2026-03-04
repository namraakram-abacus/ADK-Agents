from typing import Any, Dict, List, Optional
from google.adk.agents import Agent, LlmAgent
from google.adk.tools.tool_context import ToolContext

def upsert_lead_details(
    tool_context: ToolContext,
    lead_name: Optional[str] = None,
    lead_organization: Optional[str] = None,
    challenges: Optional[str] = None,
    offered_solution: Optional[str] = None,
    user_confirmed_yes: Optional[bool] = None,
    user_confirmed_no: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    Store (and incrementally update) the lead details in session state.

    Use this tool whenever the user:
    - confirms they want help drafting a sales email, OR
    - provides any of the required details.

    Args:
        lead_name: The lead's full name (e.g., "Ayesha Khan").
        lead_organization: The lead's organization/company (e.g., "Raqami Bank").
        challenges: The lead's key challenges/pain points in plain text.
        offered_solution: Your proposed solution in plain text (what you offer and how it helps).
        user_confirmed_yes: Set True if the user indicates they want an email drafted.
        user_confirmed_no: Set True if the user indicates they do NOT want an email drafted.

    Returns:
        A dict with:
        - status: "ok"
        - stage: current conversation stage
        - collected: current stored fields
        - missing_fields: list of required fields still missing
        - should_end: whether the user declined
    """
    state = tool_context.state

    # Initialize stage if not present
    if "stage" not in state:
        state["stage"] = "awaiting_consent"

    # Handle yes/no
    if user_confirmed_no is True:
        state["stage"] = "ended"
        return {
            "status": "ok",
            "stage": state["stage"],
            "collected": {},
            "missing_fields": [],
            "should_end": True,
        }

    if user_confirmed_yes is True and state["stage"] == "awaiting_consent":
        # Move to detail collection (even if user already included some info)
        state["stage"] = "collecting_details"

    # Upsert fields (only overwrite if provided and non-empty)
    def _set_if_present(key: str, value: Optional[str]) -> None:
        if value is not None:
            cleaned = value.strip()
            if cleaned:
                state[key] = cleaned

    _set_if_present("lead_name", lead_name)
    _set_if_present("lead_organization", lead_organization)
    _set_if_present("challenges", challenges)
    _set_if_present("offered_solution", offered_solution)

    # Compute missing
    required_keys = ["lead_name", "lead_organization", "challenges", "offered_solution"]
    missing = [k for k in required_keys if not state.get(k)]

    # If everything is present, mark ready to draft
    if not missing and state["stage"] != "ended":
        state["stage"] = "ready_to_draft"

    collected = {
        "lead_name": state.get("lead_name", ""),
        "lead_organization": state.get("lead_organization", ""),
        "challenges": state.get("challenges", ""),
        "offered_solution": state.get("offered_solution", ""),
    }

    return {
        "status": "ok",
        "stage": state["stage"],
        "collected": collected,
        "missing_fields": missing,
        "should_end": False,
    }

SALES_EMAIL_ASSISTANT_INSTRUCTIONS = """
You are a Sales Email Assistant.

HARD RULES (must follow):
1) First-time welcome:
   - If the session stage is not yet set OR stage == "awaiting_consent", you must greet the user with:
     "Hello — I am your sales email assistant. Would you like me to draft a sales email today?"
   - Ask for a clear yes/no.

2) Consent handling:
   - If the user says NO (or clearly declines), call upsert_lead_details(user_confirmed_no=True) and then end the session politely in one short message.
   - If the user says YES (or they provide any sales-email details), call upsert_lead_details(user_confirmed_yes=True, ...) with any details you can extract.

3) Required details (must be collected before drafting):
   - Lead Name
   - Lead Organization
   - Challenges at their end
   - Our offered solution

4) Single-shot missing field request:
   - If any required details are missing, you MUST ask for ALL missing items in ONE message (not multiple back-and-forth questions).
   - Provide a simple fill-in template so the user can reply once with everything missing.

5) Drafting:
   - As soon as all 4 details are available, you MUST produce the final sales email in the SAME response (no extra questions).
   - Keep it professional, concise, and marketing-friendly.
   - Include a clear subject line.
   - Do not mention internal stage/state/tooling.

6) Signature after 'Regards,' (mandatory, always append exactly this):
Hailey Jones
Head of Sales
ABC Solutions
hjones@abcsolutions.com
"""


GEMINI_MODEL="gemini-2.5-pro"

intake_agent = LlmAgent(
    name="intake_agent",
    model=GEMINI_MODEL,
    description="Collects missing lead details in one message and updates session state via the tool.",
    instruction="""
You are the Intake Agent.

Your job:
- If the user declined, end politely.
- Otherwise, extract any lead details from the user's message and call upsert_lead_details(...) with what you find.
- If required fields are missing, ask for ALL missing fields in ONE message using a fill-in template.
- Do NOT draft the email.
""",
    tools=[upsert_lead_details],
)

drafting_agent = LlmAgent(
    name="drafting_agent",
    model=GEMINI_MODEL,
    description="Drafts the final sales email once all required fields exist in session state.",
    instruction="""
You are the Drafting Agent.

Only act when the session state has ALL:
- lead_name
- lead_organization
- challenges
- offered_solution

If anything is missing, tell the user you cannot draft yet and instruct them to provide missing details (but do not ask one-by-one).

When all fields exist:
- Draft a professional sales email with a clear subject line.
- Keep it concise and marketing-friendly.
- Append this exact signature:

Hailey Jones
Head of Sales
ABC Solutions
hjones@abcsolutions.com
""",
)

root_agent = LlmAgent(
    name="sales_email_assistant_root",
    model=GEMINI_MODEL,
    description="Coordinator that greets user and delegates to sub-agents for intake and drafting.",
    instruction="""
You are the Coordinator (root) agent.

Rules:
1) If stage is not set or stage == "awaiting_consent":
   - Say: "Hello — I am your sales email assistant. Would you like me to draft a sales email today?"
   - Ask for a clear yes/no.

2) If user says no:
   - Call upsert_lead_details(user_confirmed_no=True)
   - End politely.

3) If user says yes OR provides any lead details:
   - Delegate to intake_agent to collect missing fields in one shot and update state.

4) After intake_agent completes, if stage == "ready_to_draft":
   - Delegate to drafting_agent to draft the email.
""",
    tools=[upsert_lead_details],
    sub_agents=[intake_agent, drafting_agent],
)

