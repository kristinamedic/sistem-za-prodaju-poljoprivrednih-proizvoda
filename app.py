import secrets
import re
from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from models import db, Korisnik, Adresa, Porudzbina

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

@app.route("/registracija", methods=["GET", "POST"])
def registracija():
    if current_user.is_authenticated:
        return preusmeri_korisnika()

    if request.method == "POST":
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        imejl = request.form.get("imejl", "").strip().lower()
        broj_telefona = request.form.get("broj_telefona", "").strip()
        lozinka = request.form.get("lozinka", "")
        potvrda_lozinke = request.form.get("potvrda_lozinke", "")

        if not all([ime, prezime, imejl, broj_telefona,
                    lozinka, potvrda_lozinke]):
            flash("Sva polja su obavezna.")

        elif len(ime) > 50 or len(prezime) > 50:
            flash("Ime i prezime mogu imati najviše 50 karaktera.")

        elif len(imejl) > 120 or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", imejl
        ):
            flash("Neispravan format imejla.")

        elif not re.fullmatch(r"\+?[0-9]{8,15}", broj_telefona):
            flash("Broj telefona mora sadržati između 8 i 15 cifara.")

        elif len(lozinka) < 8 or not lozinka.strip():
            flash("Lozinka mora imati najmanje 8 karaktera i ne sme biti prazna.")

        elif lozinka != potvrda_lozinke:
            flash("Lozinke se ne podudaraju.")

        else:
            postojeci_korisnik = db.session.execute(
                db.select(Korisnik).where(Korisnik.imejl == imejl)
            ).scalar_one_or_none()

            if postojeci_korisnik:
                flash("Korisnik sa ovim imejlom već postoji.")

            else:
                novi_korisnik = Korisnik(
                    ime=ime,
                    prezime=prezime,
                    imejl=imejl,
                    broj_telefona=broj_telefona,
                    lozinka_hash=generate_password_hash(lozinka),
                    uloga="kupac"
                )

                try:
                    db.session.add(novi_korisnik)
                    db.session.commit()

                    flash("Registracija je uspešna. Prijavite se.", "uspeh")
                    return redirect(url_for("login"))

                except IntegrityError:
                    db.session.rollback()
                    flash("Registracija nije uspela. Proverite podatke.")

    return render_template("registracija.html")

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
def pronadji_adresu(id_adrese):
    adresa = db.get_or_404(Adresa, id_adrese)

    if adresa.id_korisnika != current_user.id_korisnika:
        abort(403)

    return adresa
def adresa_u_upotrebi(id_adrese):
    porudzbina = db.session.execute(
        db.select(Porudzbina).where(
            Porudzbina.id_adrese == id_adrese
        )
    ).scalars().first()

    return porudzbina is not None
@app.route("/kupac/adrese", methods=["GET", "POST"])
@app.route("/kupac/adrese/<int:id_adrese>/izmena",
           methods=["GET", "POST"])
@login_required
def adrese(id_adrese=None):
    if current_user.uloga != "kupac":
        abort(403)

    adresa = None

    if id_adrese is not None:
        adresa = pronadji_adresu(id_adrese)

        if adresa_u_upotrebi(id_adrese):
            flash("Adresa korišćena u porudžbini ne može se menjati.")
            return redirect(url_for("adrese"))

    if request.method == "POST":
        ulica = request.form.get("ulica", "").strip()
        broj = request.form.get("broj", "").strip()
        grad = request.form.get("grad", "").strip()
        postanski_broj = request.form.get("postanski_broj", "").strip()

        if not all([ulica, broj, grad, postanski_broj]):
            flash("Sva polja su obavezna.")

        elif len(ulica) > 100 or len(broj) > 10 or len(grad) > 50:
            flash("Prekoračena je dozvoljena dužina podataka.")

        elif not re.fullmatch(r"[0-9]{5}", postanski_broj):
            flash("Poštanski broj mora sadržati tačno 5 cifara.")

        else:
            if adresa is None:
                adresa = Adresa(
                    id_korisnika=current_user.id_korisnika
                )

                db.session.add(adresa)
                poruka = "Adresa je uspešno dodata."

            else:
                poruka = "Adresa je uspešno izmenjena."

            adresa.ulica = ulica
            adresa.broj = broj
            adresa.grad = grad
            adresa.postanski_broj = postanski_broj

            try:
                db.session.commit()
                flash(poruka, "uspeh")
                return redirect(url_for("adrese"))

            except IntegrityError:
                db.session.rollback()
                flash("Čuvanje adrese nije uspelo.")
                return redirect(url_for("adrese"))

    sve_adrese = db.session.execute(
        db.select(Adresa).where(
            Adresa.id_korisnika == current_user.id_korisnika
        ).order_by(Adresa.id_adrese)
    ).scalars().all()

    return render_template(
        "adrese.html",
        sve_adrese=sve_adrese,
        adresa=adresa
    )
@app.route("/kupac/adrese/<int:id_adrese>/brisanje",
           methods=["POST"])
@login_required
def obrisi_adresu(id_adrese):
    if current_user.uloga != "kupac":
        abort(403)

    adresa = pronadji_adresu(id_adrese)

    if adresa_u_upotrebi(id_adrese):
        flash("Adresa korišćena u porudžbini ne može se obrisati.")
        return redirect(url_for("adrese"))

    try:
        db.session.delete(adresa)
        db.session.commit()
        flash("Adresa je uspešno obrisana.", "uspeh")

    except IntegrityError:
        db.session.rollback()
        flash("Brisanje adrese nije moguće.")

    return redirect(url_for("adrese"))


@app.route("/dostavljac")
@login_required
def dostavljac():
    if current_user.uloga != "dostavljac":
        abort(403)

    return render_template("dostavljac.html")


if __name__ == "__main__":
    app.run(debug=True)