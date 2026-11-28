from langchain_core.tools import tool
from sqlmodel import Session, select
from sqlalchemy import func

from database import engine
from models import Provider


@tool
def search_providers(service_type: str, location: str) -> list:
    """Search available household service providers by service type and location."""
    service_mapping = {
        "plumbing": "plumber",
        "plumber": "plumber",
        "electrical": "electrician",
        "electrician": "electrician",
        "cleaning": "cleaner",
        "cleaner": "cleaner",
    }

    service_type = service_mapping.get(service_type.lower(), service_type.lower())

    
    with Session(engine) as session:
        statement = select(Provider).where(
            func.lower(Provider.service) == service_type.lower(),
            func.lower(Provider.location) == location.lower()
        )

        results = session.exec(statement).all()

        return [
            {
                "id": provider.id,
                "name": provider.name,
                "service": provider.service,
                "location": provider.location,
                "rating": provider.rating,
                "price": provider.price,
            }
            for provider in results
        ]