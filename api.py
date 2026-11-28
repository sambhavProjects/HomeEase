from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi import HTTPException
from uuid import uuid4
from sqlmodel import Session, select
from database import engine
from sqlmodel import SQLModel
from langgraph.types import Command
from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator
from app.graph import booking_graph, combined_booking_graph
from models import Provider, Conversation, Booking
SQLModel.metadata.create_all(engine)
with Session(engine) as session:
    existing_providers = session.exec(select(Provider)).all()

    if not existing_providers:
        providers = [
            Provider(name="Amit Sharma", service="plumber", location="Ludhiana", rating=4.8, price=500),
            Provider(name="Raj Electricals", service="electrician", location="Ludhiana", rating=4.7, price=700),
            Provider(name="Sunil Kumar", service="cleaner", location="Ludhiana", rating=4.6, price=400),
            Provider(name="City Plumbing Services", service="plumber", location="Ludhiana", rating=4.5, price=800),
            Provider(name="Quick Fix Electrician", service="electrician", location="Ludhiana", rating=4.4, price=600),
            Provider(name="Sparkle Cleaning Services", service="cleaner", location="Ludhiana", rating=4.9, price=550),
            Provider(name="Reliable Plumbing", service="plumber", location="Ludhiana", rating=4.7, price=650),
        ]

        session.add_all(providers)
        session.commit()

app = FastAPI()

class BookingRequest(BaseModel):
    customer_request: str = Field(min_length=1, max_length=500)
    location: str | None = None
    conversation_history: list[str] = Field(default_factory=list)
    conversation_id: str | None = None

    @field_validator("customer_request")
    @classmethod
    def validate_customer_request(cls, value):
        if not value.strip():
            raise ValueError("customer_request cannot be empty or whitespace")
        return value
    
    
class ApprovalRequest(BaseModel):
    conversation_id: str = Field(min_length=1)
    approved: bool

    @field_validator("conversation_id")
    @classmethod
    def validate_conversation_id(cls, value):
        if not value.strip():
            raise ValueError("conversation_id cannot be empty or whitespace")
        return value
    
        
@app.get("/")
def home():
    return FileResponse("frontend/index.html")

@app.post("/book")


def create_booking(request: BookingRequest):

    conversation_id = request.conversation_id

    if conversation_id is None:
        conversation_id = str(uuid4())

    with Session(engine) as session:
        saved_conversation = session.get(Conversation, conversation_id)

    if saved_conversation:
        conversation = {
        "customer_request": saved_conversation.customer_request,
        "service_type": saved_conversation.service_type,
        "location": saved_conversation.location,
        "conversation_history": saved_conversation.conversation_history,
        "providers": saved_conversation.providers,
    }
    else:
        conversation = {
        "customer_request": request.customer_request,
        "service_type": None,
        "location": request.location,
        "conversation_history": [],
        "providers": [],
    }
    
    conversation_history = conversation["conversation_history"] + request.conversation_history

    if saved_conversation:
            conversation_history.append(f"Customer: {request.customer_request}")
    
    initial_state = {
        
        "customer_request": conversation["customer_request"],
        "conversation_history": conversation_history,        
        "customer_reply": None,
        "service_type": conversation.get("service_type"),
        "location": request.location or conversation.get("location"),
        "date": None,
        "time": None,
        "budget": None,
        "missing_information": [],
        "providers": conversation.get("providers", []),
        "selected_provider": None,
        "human_approval": None,
        "booking_status": "pending",
        "messages": [],
        "assistant_response": None,
    }

    if saved_conversation and conversation.get("providers"):
        initial_state["customer_reply"] = request.customer_request
        result = combined_booking_graph.invoke(
        initial_state,
        config={"configurable": {"thread_id": conversation_id}}
            )
    else:
        result = booking_graph.invoke(initial_state)
    assistant_message = result.get("assistant_response") or "Your booking is awaiting approval."
    
    with Session(engine) as session:
        saved_conversation = session.get(Conversation, conversation_id)

        if saved_conversation:
            saved_conversation.service_type = (
                result.get("service_type") or conversation.get("service_type")
        )
            saved_conversation.location = (
                result.get("location") or conversation.get("location")
        )
            saved_conversation.conversation_history = (
                conversation_history + [f"Assistant: {assistant_message}"]
        )
            saved_conversation.providers = (
                result.get("providers", conversation.get("providers", []))
        )

        else:
            new_conversation = Conversation(
                conversation_id=conversation_id,
                customer_request=conversation["customer_request"],
                service_type=result.get("service_type") or conversation.get("service_type"),
                location=result.get("location") or conversation.get("location"),
                conversation_history=conversation_history + [f"Assistant: {assistant_message}"],
                providers=result.get("providers", conversation.get("providers", [])),
        )
            session.add(new_conversation)

        session.commit()
    
    interrupts = result.get("__interrupt__", [])
    approval_request = interrupts[0].value if interrupts else None
    
    
    
    return {
        "conversation_id": conversation_id,
        "assistant_response": result.get("assistant_response", initial_state.get("assistant_response")),
        "approval_request": approval_request,
        "service_type": result.get("service_type") or conversation.get("service_type"),
        "location": result.get("location") or conversation.get("location"),
        "providers": result.get("providers", initial_state.get("providers", [])),
        "selected_provider": result.get("selected_provider", initial_state.get("selected_provider")),
        "missing_information": result.get("missing_information", initial_state.get("missing_information", [])),
        "booking_status": result.get("booking_status", initial_state.get("booking_status")),
}

@app.post("/approve")
def approve_booking(request: ApprovalRequest):
    with Session(engine) as session:
        conversation = session.get(Conversation, request.conversation_id)

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
        )
        existing_booking = session.exec(
            select(Booking).where(
                Booking.conversation_id == request.conversation_id
            )
        ).first()

        if existing_booking and existing_booking.status == "confirmed":
            raise HTTPException(
                status_code=409,
                detail="This booking has already been confirmed."
            )
    
    with Session(engine) as session:
        saved_conversation = session.get(Conversation, request.conversation_id)

        if not saved_conversation or not saved_conversation.providers:
            raise HTTPException(
                status_code=400,
                detail="No providers found for this conversation."
        )
    
    result = combined_booking_graph.invoke(
        Command(resume=request.approved),
        config={"configurable": {"thread_id": request.conversation_id}}
    )

    if request.approved and result.get("selected_provider"):
        provider = result["selected_provider"]

        with Session(engine) as session:
            existing_booking = session.exec(
                select(Booking).where(
                    Booking.conversation_id == request.conversation_id
            )
            ).first()

            if not existing_booking:
                booking = Booking(
                    conversation_id=request.conversation_id,
                    provider_id=provider["id"],
                    service_type=provider["service"],
                    location=provider["location"],
                    price=provider["price"],
                    status="confirmed",
            )

                session.add(booking)
                session.commit()

    return {
        "conversation_id": request.conversation_id,
        "assistant_response": result.get("assistant_response"),
        "booking_status": result.get("booking_status"),
        "human_approval": result.get("human_approval"),
        "selected_provider": result.get("selected_provider"),
    }

app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "frontend")), name="static")

@app.get("/bookings")
def get_bookings():
    with Session(engine) as session:
        bookings = session.exec(
            select(Booking, Provider).join(
                Provider, Booking.provider_id == Provider.id
            )
        ).all()

        return [
            {
                "id": booking.id,
                "service_type": booking.service_type,
                "location": booking.location,
                "provider_name": provider.name,
                "price": booking.price,
                "status": booking.status,
                "booking_date": booking.booking_date,
                "booking_time": booking.booking_time,
                "created_at": booking.created_at,
            }
            for booking, provider in bookings
        ]
@app.post("/cancel-booking/{booking_id}")
def cancel_booking(booking_id: int):
    with Session(engine) as session:
        booking = session.get(Booking, booking_id)

        if not booking:
            raise HTTPException(status_code=404, detail="Booking not found")

        if booking.status == "cancelled":
            return {"message": "Booking is already cancelled"}

        if booking.status == "completed":
            raise HTTPException(
                status_code=400,
                detail="Completed bookings cannot be cancelled"
            )

        booking.status = "cancelled"
        session.add(booking)
        session.commit()
        session.refresh(booking)

        return {
            "message": "Booking cancelled successfully",
            "booking_id": booking.id,
            "status": booking.status
        }