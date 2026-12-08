
from backend.inventory.database import Base, engine
from backend.inventory import models  # Registers the inventory models

Base.metadata.create_all(bind=engine)

print("Inventory tables created successfully.")
