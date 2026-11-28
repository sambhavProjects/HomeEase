from app.graph import combined_booking_graph
from langgraph.types import Command
from app.graph import human_approval_graph
from app.graph import booking_approval_graph
from app.agents import booking_approval_agent
from app.graph import provider_selection_graph
from app.agents import select_provider_agent
from app.graph import booking_graph

# First customer message
initial_state = {
    "customer_request": "I need a plumber tomorrow.",
    "conversation_history": [],
    "service_type": None,
    "location": None,
    "date": None,
    "time": None,
    "budget": None,
    "missing_information": [],
    "providers": [],
    "selected_provider": None,
    "human_approval": None,
    "booking_status": "pending",
    "messages": [],
    "assistant_response": None,
}

# First run: process the customer's initial request
result = booking_graph.invoke(initial_state)

print("\n--- FIRST RESPONSE ---")
print(result["assistant_response"])

# Simulate the customer replying to the missing question
result["conversation_history"] = [
    "Customer: I need a plumber tomorrow.",
    f"Assistant: {result['assistant_response']}",
    "Customer: Ludhiana.",
]

# Second run: process the conversation with the new reply
result = booking_graph.invoke(result)

print("\n--- UPDATED BOOKING DETAILS ---")
print("Service:", result["service_type"])
print("Location:", result["location"])
print("Date:", result["date"])
print("Time:", result["time"])
print("Budget:", result["budget"])

print("\n--- MISSING INFORMATION ---")
print(result["missing_information"])

print("\n--- MATCHING PROVIDERS ---")
print(result["providers"])

print("\n--- ASSISTANT RESPONSE ---")
print(result["assistant_response"])

# Test provider selection

selection_state = {
    "customer_reply": "I choose Amit Sharma",
    "providers": result["providers"],
    "selected_provider": None,
    "booking_status": "pending",
    "assistant_response": None,
}

selection_result = select_provider_agent(selection_state)

print("\n--- PROVIDER SELECTION TEST ---")
print("Selected provider:", selection_result["selected_provider"])
print("Booking status:", selection_result["booking_status"])
print("Assistant response:", selection_result["assistant_response"])

# Test provider selection graph

selection_state = {
    "customer_reply": "I choose Amit Sharma",
    "providers": result["providers"],
    "selected_provider": None,
    "booking_status": "pending",
    "assistant_response": None,
}

selection_result = provider_selection_graph.invoke(selection_state)

print("\n--- PROVIDER SELECTION GRAPH TEST ---")
print("Selected provider:", selection_result["selected_provider"])
print("Booking status:", selection_result["booking_status"])
print("Assistant response:", selection_result["assistant_response"])

# Test booking approval graph

approval_state = {
    "human_approval": True,
    "booking_status": "selected",
    "selected_provider": result["providers"][0],
    "assistant_response": None,
}

approval_result = booking_approval_graph.invoke(approval_state)

print("\n--- BOOKING APPROVAL GRAPH TEST ---")
print("Booking status:", approval_result["booking_status"])
print("Assistant response:", approval_result["assistant_response"])

# Test human-in-the-loop pause

approval_config = {
    "configurable": {
        "thread_id": "booking_001"
    }
}

approval_state = {
    "human_approval": None,
    "booking_status": "selected",
    "selected_provider": result["providers"][0],
    "service_type": result["service_type"],
    "location": result["location"],
    "assistant_response": None,
}

paused_result = human_approval_graph.invoke(
    approval_state,
    config=approval_config
)

print("\n--- HUMAN APPROVAL INTERRUPT TEST ---")
print("Interrupt:", paused_result["__interrupt__"])

# Resume graph with human approval

resumed_result = human_approval_graph.invoke(
    Command(resume=True),
    config=approval_config
)

print("\n--- RESUMED APPROVAL TEST ---")
print("Human approval:", resumed_result["human_approval"])
print("Booking status:", resumed_result["booking_status"])
print("Assistant response:", resumed_result["assistant_response"])

# Test combined provider selection and approval graph

combined_config = {
    "configurable": {
        "thread_id": "combined_booking_001"
    }
}

combined_state = {
    "customer_request": "I need a plumber tomorrow.",
    "customer_reply": "I choose Amit Sharma",
    "conversation_history": [],
    "service_type": result["service_type"],
    "location": result["location"],
    "date": result["date"],
    "time": result["time"],
    "budget": result["budget"],
    "missing_information": [],
    "providers": result["providers"],
    "selected_provider": None,
    "human_approval": None,
    "booking_status": "pending",
    "messages": [],
    "assistant_response": None,
}

combined_result = combined_booking_graph.invoke(
    combined_state,
    config=combined_config
)

print("\n--- COMBINED BOOKING GRAPH TEST ---")
print("Interrupt:", combined_result["__interrupt__"])

# Resume combined graph with approval

combined_resumed = combined_booking_graph.invoke(
    Command(resume=True),
    config=combined_config
)

print("\n--- COMBINED GRAPH RESUME TEST ---")
print("Selected provider:", combined_resumed["selected_provider"])
print("Human approval:", combined_resumed["human_approval"])
print("Booking status:", combined_resumed["booking_status"])
print("Assistant response:", combined_resumed["assistant_response"])