from app import db, create_app
from app.models.customer import Customer
from app.models.service import Service

app = create_app()

with app.app_context():
    db.create_all()