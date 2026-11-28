from langgraph.graph import StateGraph, START, END
from app.state import ServiceState
from app.agents import (
    booking_agent,
    matching_agent,
    check_missing_information,
    ask_missing_information,
    provider_response_agent,
    booking_approval_agent,
)
from langgraph.checkpoint.memory import InMemorySaver
from app.agents import human_approval_agent

builder = StateGraph(ServiceState)

builder.add_node("booking", booking_agent)
builder.add_node("check_missing", check_missing_information)
builder.add_node("matching", matching_agent)
builder.add_node("ask_missing", ask_missing_information)
builder.add_node("provider_response", provider_response_agent)

builder.add_edge(START, "booking")
builder.add_edge("booking", "check_missing")


def route_after_check(state):
    if state["missing_information"]:
        return "ask_missing"
    return "matching"


builder.add_conditional_edges(
    "check_missing",
    route_after_check,
    {
        "ask_missing": "ask_missing",
        "matching": "matching",
    }
)

builder.add_edge("ask_missing", END)

builder.add_edge("matching", "provider_response")
builder.add_edge("provider_response", END)

booking_graph = builder.compile()

# Provider selection graph

from app.agents import select_provider_agent

selection_builder = StateGraph(ServiceState)

selection_builder.add_node(
    "select_provider",
    select_provider_agent
)

selection_builder.add_edge(START, "select_provider")
selection_builder.add_edge("select_provider", END)

provider_selection_graph = selection_builder.compile()

# Booking approval graph

approval_builder = StateGraph(ServiceState)

approval_builder.add_node(
    "booking_approval",
    booking_approval_agent
)

approval_builder.add_edge(START, "booking_approval")
approval_builder.add_edge("booking_approval", END)

booking_approval_graph = approval_builder.compile()

# Human-in-the-loop approval graph

human_approval_builder = StateGraph(ServiceState)

human_approval_builder.add_node(
    "human_approval",
    human_approval_agent
)

human_approval_builder.add_edge(START, "human_approval")
human_approval_builder.add_edge("human_approval", END)

memory = InMemorySaver()

human_approval_graph = human_approval_builder.compile(
    checkpointer=memory
)

# Combined provider selection and human approval graph

combined_builder = StateGraph(ServiceState)

combined_builder.add_node(
    "select_provider",
    select_provider_agent
)

combined_builder.add_node(
    "human_approval",
    human_approval_agent
)

combined_builder.add_edge(START, "select_provider")
combined_builder.add_edge("select_provider", "human_approval")
combined_builder.add_edge("human_approval", END)

combined_memory = InMemorySaver()

combined_booking_graph = combined_builder.compile(
    checkpointer=combined_memory
)