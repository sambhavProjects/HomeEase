from app.tools import search_providers

results = search_providers.invoke({
    "service_type": "cleaner",
    "location": "Ludhiana"
})

print(results)