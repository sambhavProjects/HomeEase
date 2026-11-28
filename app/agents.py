import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from app.tools import search_providers
from pydantic import BaseModel
from langgraph.types import interrupt
load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)

class BookingDetails(BaseModel):
    service_type: str | None = None
    location: str | None = None
    date: str | None = None
    time: str | None = None
    budget: str | None = None

def booking_agent(state):
    conversation = "\n".join(state.get("conversation_history", []))

    prompt = f"""
    Extract household service booking details from the conversation.

    Return the latest combined booking details.
    Use null for information that has not been provided.
    Do not discard information provided in earlier messages.

    Original customer request:
    {state['customer_request']}

    Conversation history:
    {conversation}
    """

    structured_llm = llm.with_structured_output(
        BookingDetails,
        method="function_calling"
    )

    details = structured_llm.invoke(prompt)

    return {
        "service_type": details.service_type,
        "location": details.location or state.get("location"),
        "date": details.date,
        "time": details.time,
        "budget": details.budget,
    }

def matching_agent(state):
    """Find providers matching the customer's service and location."""

    providers = search_providers.invoke({
        "service_type": state["service_type"],
        "location": state["location"]
    })

    return {
        "providers": providers,
        "assistant_response": None
    }
        
def check_missing_information(state):
    """Check whether essential booking details are missing."""

    required_fields = ["service_type", "location"]

    missing = [
        field
        for field in required_fields
        if not state.get(field)
    ]

    return {
        "missing_information": missing
    }

def ask_missing_information(state):
    """Ask the customer for the missing booking details."""

    questions = {
        "service_type": "What household service do you need (plumber, electrician, cleaner, etc.)?",
        "location": "Which city or location should I look in?",
        "date": "What date would you prefer?",
        "time": "What time would you prefer?",
        "budget": "What is your approximate budget?",
    }

    missing = state["missing_information"]

    question_list = [
        questions[field]
        for field in missing
        if field in questions
    ]

    response = "I need a little more information:\n" + "\n".join(question_list)

    return {"assistant_response": response}

def provider_response_agent(state):
    """Generate a customer-friendly message listing matching providers."""

    providers = state.get("providers", [])

    if not providers:
        return {
            "assistant_response": "Sorry, I couldn't find any matching providers. Would you like to try another location or service?"
        }

    lines = [
        f"I found {len(providers)} matching provider(s) in {state['location']}:\n"
    ]

    for provider in providers:
        lines.append(
            f"{provider['id']}. {provider['name']} "
            f"- Rating: {provider['rating']}/5 "
            f"- Price: ₹{provider['price']}"
        )

    lines.append("\nWhich provider would you like to choose?")

    return {"assistant_response": "\n".join(lines)}

def select_provider_agent(state):
    """Select a provider based on the customer's reply."""

    selection = state.get("customer_reply", "").strip().lower()
    providers = state.get("providers", [])

    chosen = None

    # Match by provider name
    for provider in providers:
        if provider["name"].lower() in selection:
            chosen = provider
            break

    # Match by provider ID or list position
    if chosen is None:
        if selection in ["1", "first"]:
            chosen = providers[0] if providers else None
        elif selection in ["2", "second"]:
            chosen = providers[1] if len(providers) > 1 else None

    # If no provider was identified
    if chosen is None:
        return {
            "selected_provider": None,
            "booking_status": "pending",
            "assistant_response": (
                "I couldn't identify your chosen provider. "
                "Please choose by name or number."
            )
        }

    # Save the selected provider
    return {
        "selected_provider": chosen,
        "booking_status": "selected",
        "assistant_response": (
            f"You selected {chosen['name']} for ₹{chosen['price']}. "
            "Your booking is not yet confirmed. "
            "We'll request approval before confirming the booking."
        )
    }
    
def booking_approval_agent(state):
    """Process human approval for a booking."""

    approval = state.get("human_approval")

    if approval is True:
        return {
            "booking_status": "confirmed",
            "assistant_response": (
                "Your booking has been approved and confirmed!"
            )
        }

    elif approval is False:
        return {
            "booking_status": "rejected",
            "assistant_response": (
                "Your booking request was not approved."
            )
        }

    else:
        return {
            "booking_status": "pending_approval",
            "assistant_response": (
                "Your booking is waiting for human approval."
            )
        }
        
def human_approval_agent(state):
    """Pause the workflow and wait for human approval."""

    provider = state.get("selected_provider")

    # Prevent approval if no provider was selected
    if not provider:
        return {
            "human_approval": None,
            "booking_status": "pending",
            "assistant_response": (
                "No provider has been selected yet. "
                "Please choose a provider before requesting approval."
            )
        }

    decision = interrupt(
        {
            "message": "Please review this booking.",
            "provider": provider,
            "service": state.get("service_type"),
            "location": state.get("location"),
        }
    )

    if decision is True:
        return {
            "human_approval": True,
            "booking_status": "confirmed",
            "assistant_response": "Your booking has been approved and confirmed!"
        }

    return {
        "human_approval": False,
        "booking_status": "rejected",
        "assistant_response": "Your booking request was rejected."
    }