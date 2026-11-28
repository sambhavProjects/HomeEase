from sqlmodel import Session, select
from database import engine
from models import Booking

conversation_id = "1a56c04e-6bec-416c-85ae-ff6f5ec182c0"

with Session(engine) as session:
    statement = select(Booking).where(
        Booking.conversation_id == conversation_id
    )

    bookings = session.exec(statement).all()

    if bookings:
        print("Booking records found:")
        for booking in bookings:
            print(booking)
    else:
        print("No booking record found. Rejection worked correctly!")