from app import db
from datetime import datetime

class Service(db.Model):
    __tablename__ = 'services'
    ServiceID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    TrackingCode = db.Column(db.String(20), unique=True, nullable=False, default=lambda: f"TRK-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}")
    SubscriptionCode = db.Column(db.String(50), nullable=False)
    FirstName = db.Column(db.String(50), nullable=False)
    LastName = db.Column(db.String(50), nullable=False)
    CarType = db.Column(db.String(50), nullable=False)
    Mobile1 = db.Column(db.String(20), nullable=False)
    ServiceType = db.Column(db.String(100), nullable=True)
    RescueLocation = db.Column(db.String(200), nullable=True)
    RequestDateTime = db.Column(db.DateTime, nullable=True)
    EndDateTime = db.Column(db.DateTime, nullable=True)
    Satisfaction = db.Column(db.String(50), nullable=True)
    RescuerName = db.Column(db.String(50), nullable=True)
    CompanyPayment = db.Column(db.Float, nullable=True)
    Description = db.Column(db.Text, nullable=True)
    OperatorName = db.Column(db.String(50), nullable=True)
    UserPayment = db.Column(db.Float, nullable=True)
    rescuer_code = db.Column(db.String(50), nullable=True)  # اضافه کردن این خط
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    UpdatedAt = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)