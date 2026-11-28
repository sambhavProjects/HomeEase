from sqlmodel import Session
from database import engine
from models import Conversation

conversation = Conversation(
    conversation_id="test_001",
    customer_request="I need a cleaner in Ludhiana",
    service_type="cleaner",
    location="Ludhiana",
    conversation_history=[
        "Customer: I need a cleaner in Ludhiana",
        "Assistant: I found some cleaners."
    ],
    providers=[
        {
            "name": "Test Provider",
            "service": "cleaner",
            "location": "Ludhiana",
            "rating": 4.5,
            "price": 500
        }
    ]
)

with Session(engine) as session:
    session.add(conversation)
    session.commit()

print("Conversation saved successfully!")