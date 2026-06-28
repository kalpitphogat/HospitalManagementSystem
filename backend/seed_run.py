from app import create_app
from models import seed_db

app = create_app()
with app.app_context():
    print(seed_db(n_doctors=6, n_patients=30))
