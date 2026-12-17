import secrets
from flask import Flask, render_template
from flask_login import LoginManager
from sqlalchemy import event
from sqlalchemy.engine import Engine
from models import db, Korisnik


@event.listens_for(Engine, "connect")
def ukljuci_strane_kljuceve(konekcija, zapis):
    kursor = konekcija.cursor()
    kursor.execute("PRAGMA foreign_keys=ON")
    kursor.close()


app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///baza.db"
app.config["SECRET_KEY"] = secrets.token_hex(32)

db.init_app(app)


login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Morate se prijaviti da biste pristupili ovoj stranici."


@login_manager.user_loader
def ucitaj_korisnika(id_korisnika):
    return db.session.get(Korisnik, int(id_korisnika))


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)