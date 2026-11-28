
from sqlmodel import Session
from database import engine
from models import Provider

provider = Provider(
    name="Test Provider",
    service="cleaner",
    location="Ludhiana",
    rating=4.5,
    price=500
)

with Session(engine) as session:
    session.add(provider)
    session.commit()
    session.refresh(provider)

    print("Provider saved successfully!")
    print(provider)
