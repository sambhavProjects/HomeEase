from sqlmodel import Session
from database import engine
from models import Conversation

with Session(engine) as session:
    conversation = session.get(Conversation, "test_001")

    print(conversation)