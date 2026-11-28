from sqlmodel import Session
from database import engine
from models import Conversation

#conversation_id = "3cf1dd08-0673-4cdf-9aa5-fb22248267d5"
conversation_id = "3cf1dd08-0673-4cdf-9aa5-fb22248267d5"
with Session(engine) as session:
    conversation = session.get(Conversation, conversation_id)

    if conversation:
        print("Conversation found in database!")
        print(conversation)
    else:
        print("Conversation not found!")