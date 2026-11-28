from datetime import datetime, timezone
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, JSON

class Provider(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    service: str
    location: str
    rating: float
    price: int

class Conversation(SQLModel, table=True):
    conversation_id: str = Field(primary_key=True)

    customer_request: str
    service_type: str | None = None
    location: str | None = None

    conversation_history: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSON)
    )

    providers: list[dict] = Field(
        default_factory=list,
        sa_column=Column(JSON)
    )
    
class Booking(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    conversation_id: str
    provider_id: int

    service_type: str
    location: str

    booking_date: str | None = None
    booking_time: str | None = None

    price: int
    status: str = "pending"

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))