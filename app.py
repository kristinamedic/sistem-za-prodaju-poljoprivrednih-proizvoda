import secrets
import re
from decimal import Decimal
from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from models import db, Korisnik, Adresa, Porudzbina, Proizvod, StavkaPorudzbine


# AKTIVIRANJE STRANIH KLJUCEVA

@event.listens_for(Engine, "connect")
def ukljuci_strane_kljuceve(konekcija, zapis):
    kursor = konekcija.cursor()
    kursor.execute("PRAGMA foreign_keys=ON")
    kursor.close()


# KONFIGURACIJA APLIKACIJE

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///baza.db"
app.config["SECRET_KEY"] = secrets.token_hex(32)

db.init_app(app)

csrf = CSRFProtect(app)


# KATEGORIJE PROIZVODA I JEDINICE MERE

KATEGORIJE = [
    "Voće",
    "Povrće",
    "Mlečni proizvodi",
    "Meso i mesne prerađevine",
    "Jaja",
    "Med i pčelinji proizvodi",
    "Žitarice",
    "Ostalo"
]

JEDINICE_MERE = ["kg", "l", "kom"]


# KONFIGURACIJA FLASK-LOGIN BIBLIOTEKE

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Morate se prijaviti da biste pristupili ovoj stranici."


@login_manager.user_loader
def ucitaj_korisnika(id_korisnika):
    return db.session.get(Korisnik, int(id_korisnika))


# PREUSMERAVANJE KORISNIKA PREMA ULOZI

def preusmeri_korisnika():
    if current_user.uloga == "poljoprivrednik":
        return redirect(url_for("poljoprivrednik"))

    elif current_user.uloga == "kupac":
        return redirect(url_for("kupac"))

    elif current_user.uloga == "dostavljac":
        return redirect(url_for("dostavljac"))

    abort(403)


# POCETNA STRANICA

@app.route("/")
def index():
    return render_template("index.html")


# PRIJAVLJIVANJE KORISNIKA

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
            db.select(Korisnik).where(
                Korisnik.imejl == imejl
            )
        ).scalar_one_or_none()

        if korisnik and check_password_hash(korisnik.lozinka_hash, lozinka):
            login_user(korisnik)
            return preusmeri_korisnika()

        flash("Pogrešan imejl ili lozinka.")

    return render_template("login.html")


# REGISTRACIJA KUPCA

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
                db.select(Korisnik).where(
                    Korisnik.imejl == imejl
                )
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


# ODJAVLJIVANJE KORISNIKA

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


# POLJOPRIVREDNIK

@app.route("/poljoprivrednik")
@login_required
def poljoprivrednik():
    if current_user.uloga != "poljoprivrednik":
        abort(403)

    return render_template("poljoprivrednik.html")


# PREGLED PROIZVODA

@app.route("/poljoprivrednik/proizvodi")
@login_required
def proizvodi():
    if current_user.uloga != "poljoprivrednik":
        abort(403)

    moji_proizvodi = db.session.execute(
        db.select(Proizvod).where(
            Proizvod.id_poljoprivrednika == current_user.id_korisnika
        ).order_by(Proizvod.naziv)
    ).scalars().all()

    return render_template(
        "proizvodi.html",
        proizvodi=moji_proizvodi
    )


# PROVERA VLASNISTVA NAD PROIZVODOM

def pronadji_proizvod(id_proizvoda):
    proizvod = db.get_or_404(Proizvod, id_proizvoda)

    if proizvod.id_poljoprivrednika != current_user.id_korisnika:
        abort(403)

    return proizvod


# DODAVANJE I IZMENA PROIZVODA

@app.route("/poljoprivrednik/proizvodi/dodavanje",
           methods=["GET", "POST"])
@app.route("/poljoprivrednik/proizvodi/<int:id_proizvoda>/izmena",
           methods=["GET", "POST"])
@login_required
def forma_proizvoda(id_proizvoda=None):
    if current_user.uloga != "poljoprivrednik":
        abort(403)

    proizvod = None

    if id_proizvoda is not None:
        proizvod = pronadji_proizvod(id_proizvoda)

    if request.method == "POST":
        naziv = request.form.get("naziv", "").strip()
        opis = request.form.get("opis", "").strip()
        kategorija = request.form.get("kategorija", "")
        cena = request.form.get("cena", "").strip().replace(",", ".")
        kolicina = request.form.get("kolicina", "").strip().replace(",", ".")
        jedinica_mere = request.form.get("jedinica_mere", "")

        if not all([naziv, kategorija, cena, kolicina, jedinica_mere]):
            flash("Popunite sva obavezna polja.")

        elif len(naziv) > 100:
            flash("Naziv može imati najviše 100 karaktera.")

        elif len(opis) > 500:
            flash("Opis može imati najviše 500 karaktera.")

        elif kategorija not in KATEGORIJE:
            flash("Neispravna kategorija.")

        elif jedinica_mere not in JEDINICE_MERE:
            flash("Neispravna jedinica mere.")

        elif not re.fullmatch(r"[0-9]{1,8}(\.[0-9]{1,2})?", cena):
            flash("Unesite ispravnu cenu sa najviše dve decimale.")

        elif not re.fullmatch(r"[0-9]{1,8}(\.[0-9]{1,2})?", kolicina):
            flash("Unesite ispravnu količinu sa najviše dve decimale.")

        elif Decimal(cena) <= 0:
            flash("Cena mora biti veća od nule.")

        elif jedinica_mere == "kom" and Decimal(kolicina) % 1 != 0:
            flash("Količina za komade mora biti ceo broj.")

        else:
            if proizvod is None:
                proizvod = Proizvod(
                    id_poljoprivrednika=current_user.id_korisnika
                )

                db.session.add(proizvod)
                poruka = "Proizvod je uspešno dodat."

            else:
                poruka = "Proizvod je uspešno izmenjen."

            proizvod.naziv = naziv
            proizvod.opis = opis
            proizvod.kategorija = kategorija
            proizvod.cena = Decimal(cena)
            proizvod.raspoloziva_kolicina = Decimal(kolicina)
            proizvod.jedinica_mere = jedinica_mere

            try:
                db.session.commit()

                flash(poruka, "uspeh")
                return redirect(url_for("proizvodi"))

            except IntegrityError:
                db.session.rollback()
                flash("Čuvanje proizvoda nije uspelo.")
                return redirect(url_for("proizvodi"))

    return render_template(
        "dodaj_proizvod.html",
        proizvod=proizvod,
        kategorije=KATEGORIJE,
        jedinice_mere=JEDINICE_MERE
    )


# PROVERA POVEZANOSTI PROIZVODA SA PORUDZBINOM

def proizvod_u_upotrebi(id_proizvoda):
    stavka = db.session.execute(
        db.select(StavkaPorudzbine).where(
            StavkaPorudzbine.id_proizvoda == id_proizvoda
        ).limit(1)
    ).scalar_one_or_none()

    return stavka is not None


# BRISANJE PROIZVODA

@app.route("/poljoprivrednik/proizvodi/<int:id_proizvoda>/brisanje",
           methods=["POST"])
@login_required
def obrisi_proizvod(id_proizvoda):
    if current_user.uloga != "poljoprivrednik":
        abort(403)

    proizvod = pronadji_proizvod(id_proizvoda)

    if proizvod_u_upotrebi(id_proizvoda):
        flash("Proizvod koji je deo porudžbine ne može se obrisati.")
        return redirect(url_for("proizvodi"))

    try:
        db.session.delete(proizvod)
        db.session.commit()

        flash("Proizvod je uspešno obrisan.", "uspeh")

    except IntegrityError:
        db.session.rollback()
        flash("Brisanje proizvoda nije moguće.")

    return redirect(url_for("proizvodi"))


# KUPAC

@app.route("/kupac")
@login_required
def kupac():
    if current_user.uloga != "kupac":
        abort(403)

    return render_template("kupac.html")


# KATALOG I PRETRAGA PROIZVODA

@app.route("/kupac/katalog")
@login_required
def katalog():
    if current_user.uloga != "kupac":
        abort(403)

    pretraga = request.args.get("pretraga", "").strip()

    proizvodi = db.session.execute(
        db.select(Proizvod, Korisnik)
        .join(
            Korisnik,
            Proizvod.id_poljoprivrednika == Korisnik.id_korisnika
        )
        .where(Proizvod.raspoloziva_kolicina > 0)
        .order_by(Proizvod.naziv)
    ).all()

    if pretraga:
        proizvodi = [
            (proizvod, poljoprivrednik)
            for proizvod, poljoprivrednik in proizvodi
            if pretraga.casefold() in proizvod.naziv.casefold()
        ]

    return render_template(
        "katalog.html",
        proizvodi=proizvodi,
        pretraga=pretraga
    )


# PROVERA VLASNISTVA NAD ADRESOM

def pronadji_adresu(id_adrese):
    adresa = db.get_or_404(Adresa, id_adrese)

    if adresa.id_korisnika != current_user.id_korisnika:
        abort(403)

    return adresa


# PROVERA POVEZANOSTI ADRESE SA PORUDZBINOM

def adresa_u_upotrebi(id_adrese):
    porudzbina = db.session.execute(
        db.select(Porudzbina).where(
            Porudzbina.id_adrese == id_adrese
        ).limit(1)
    ).scalar_one_or_none()

    return porudzbina is not None


# PREGLED, DODAVANJE I IZMENA ADRESA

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


# BRISANJE ADRESE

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


# DOSTAVLJAC

@app.route("/dostavljac")
@login_required
def dostavljac():
    if current_user.uloga != "dostavljac":
        abort(403)

    return render_template("dostavljac.html")


# POKRETANJE APLIKACIJE

if __name__ == "__main__":
    app.run(debug=True)