import secrets
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from werkzeug.security import check_password_hash
from sqlalchemy import event
from sqlalchemy.engine import Engine
from models import db, Korisnik
from flask_wtf.csrf import CSRFProtect
from flask import Flask, render_template, request, redirect, url_for, flash, abort

@event.listens_for(Engine, "connect")
def ukljuci_strane_kljuceve(konekcija, zapis):
    kursor = konekcija.cursor()
    kursor.execute("PRAGMA foreign_keys=ON")
    kursor.close()


app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///baza.db"
app.config["SECRET_KEY"] = secrets.token_hex(32)

db.init_app(app)
csrf = CSRFProtect(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Morate se prijaviti da biste pristupili ovoj stranici."


@login_manager.user_loader
def ucitaj_korisnika(id_korisnika):
    return db.session.get(Korisnik, int(id_korisnika))
def preusmeri_korisnika():
    if current_user.uloga == "poljoprivrednik":
        return redirect(url_for("poljoprivrednik"))

    elif current_user.uloga == "kupac":
        return redirect(url_for("kupac"))

    elif current_user.uloga == "dostavljac":
        return redirect(url_for("dostavljac"))

    abort(403)


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return preusmeri_korisnika()

    if request.method == "POST":
        imejl = request.form.get("imejl", "").strip().lower()
        lozinka = request.form.get("lozinka", "")

        if not imejl or not lozinka:
            flash("Sva polja su obavezna.")
            return render_template("login.html")

        korisnik = db.session.execute(
            db.select(Korisnik).where(Korisnik.imejl == imejl)
        ).scalar_one_or_none()

        if korisnik and check_password_hash(korisnik.lozinka_hash, lozinka):
            login_user(korisnik)
            return preusmeri_korisnika()
        flash("Pogrešan imejl ili lozinka.")

    return render_template("login.html")
@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))
@app.route("/poljoprivrednik")
@login_required
def poljoprivrednik():
    if current_user.uloga != "poljoprivrednik":
        abort(403)

    return render_template("poljoprivrednik.html")


@app.route("/kupac")
@login_required
def kupac():
    if current_user.uloga != "kupac":
        abort(403)

    return render_template("kupac.html")


@app.route("/dostavljac")
@login_required
def dostavljac():
    if current_user.uloga != "dostavljac":
        abort(403)

    return render_template("dostavljac.html")


if __name__ == "__main__":
    app.run(debug=True)