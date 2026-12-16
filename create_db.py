from app import app
from models import db

with app.app_context():
    db.create_all()

print("Baza podataka i sve tabele su uspesno kreirane.")