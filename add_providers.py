from sqlmodel import Session
from database import engine
from models import Provider

providers = [
    Provider(name="Amit Sharma", service="plumber", location="Ludhiana", rating=4.8, price=500),
    Provider(name="Raj Electricals", service="electrician", location="Ludhiana", rating=4.7, price=700),
    Provider(name="Sunil Kumar", service="cleaner", location="Ludhiana", rating=4.6, price=400),
    Provider(name="City Plumbing Services", service="plumber", location="Ludhiana", rating=4.5, price=800),
    Provider(name="Quick Fix Electrician", service="electrician", location="Ludhiana", rating=4.4, price=600),
    Provider(name="Sparkle Cleaning Services", service="cleaner", location="Ludhiana", rating=4.9, price=550),
    Provider(name="Reliable Plumbing", service="plumber", location="Ludhiana", rating=4.7, price=650),
]

with Session(engine) as session:
    session.add_all(providers)
    session.commit()

print("Providers added successfully!")