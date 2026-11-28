from typing import TypedDict, Optional, List, Dict, Any


class ServiceState(TypedDict):
    # Customer request
    customer_request: str
    customer_reply: Optional[str]
    # Extracted booking details
    service_type: Optional[str]
    location: Optional[str]
    date: Optional[str]
    time: Optional[str]
    budget: Optional[str]
    assistant_response: Optional[str]
    conversation_history: List[str]
    
    # Workflow information
    missing_information: List[str]
    providers: List[Dict[str, Any]]
    selected_provider: Optional[Dict[str, Any]]

    # Approval and booking
    human_approval: Optional[bool]
    booking_status: str

    # Agent response
    messages: List[str]