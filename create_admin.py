from app import create_app, db
from app.models import User
from flask_bcrypt import Bcrypt

app = create_app()
bcrypt = Bcrypt(app)

with app.app_context():
    user = User(
        username='admin',
        password=bcrypt.generate_password_hash('Admin123!').decode('utf-8'),
        role='admin'
    )
    db.session.add(user)
    db.session.commit()
