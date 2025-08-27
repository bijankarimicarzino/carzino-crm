from app import db
from datetime import datetime

class Rescuer(db.Model):
    __tablename__ = 'rescuers'
    id = db.Column(db.Integer, primary_key=True)
    rescuer_code = db.Column(db.String(50), unique=True, nullable=False)  # چک کن این ستون تطابق داره
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    mobile_one = db.Column(db.String(11), nullable=False)
    mobile_two = db.Column(db.String(11))
    vehicle = db.Column(db.String(50))
    city = db.Column(db.String(50))
    address = db.Column(db.Text)
    specialty = db.Column(db.String(100))
    registration_date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    status = db.Column(db.Boolean, default=True)