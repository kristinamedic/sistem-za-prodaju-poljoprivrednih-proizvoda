from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class Korisnik(UserMixin, db.Model):
    __tablename__ = "korisnik"

    id_korisnika = db.Column(db.Integer, primary_key=True)
    ime = db.Column(db.String(50), nullable=False)
    prezime = db.Column(db.String(50), nullable=False)
    imejl = db.Column(db.String(120), unique=True, nullable=False)
    lozinka_hash = db.Column(db.String(256), nullable=False)
    broj_telefona = db.Column(db.String(20), nullable=False)
    uloga = db.Column(db.String(20), nullable=False)

    __table_args__ = (
        db.CheckConstraint(
            "uloga IN ('poljoprivrednik', 'kupac', 'dostavljac')",
            name="dozvoljena_uloga"
        ),
    )

    def get_id(self):
        return str(self.id_korisnika)


class Adresa(db.Model):
    __tablename__ = "adresa"

    id_adrese = db.Column(db.Integer, primary_key=True)
    id_korisnika = db.Column(
        db.Integer,
        db.ForeignKey("korisnik.id_korisnika"),
        nullable=False
    )
    ulica = db.Column(db.String(100), nullable=False)
    broj = db.Column(db.String(10), nullable=False)
    grad = db.Column(db.String(50), nullable=False)
    postanski_broj = db.Column(db.String(10), nullable=False)


class Proizvod(db.Model):
    __tablename__ = "proizvod"

    id_proizvoda = db.Column(db.Integer, primary_key=True)
    id_poljoprivrednika = db.Column(
        db.Integer,
        db.ForeignKey("korisnik.id_korisnika"),
        nullable=False
    )
    naziv = db.Column(db.String(100), nullable=False)
    opis = db.Column(db.String(500))
    kategorija = db.Column(db.String(50), nullable=False)
    cena = db.Column(db.Numeric(10, 2), nullable=False)
    raspoloziva_kolicina = db.Column(db.Numeric(10, 2), nullable=False)
    jedinica_mere = db.Column(db.String(20), nullable=False)

    __table_args__ = (
        db.CheckConstraint(
            "cena > 0",
            name="pozitivna_cena"
        ),
        db.CheckConstraint(
            "raspoloziva_kolicina >= 0",
            name="nenegativna_kolicina"
        ),
    )


class Porudzbina(db.Model):
    __tablename__ = "porudzbina"

    id_porudzbine = db.Column(db.Integer, primary_key=True)
    id_kupca = db.Column(
        db.Integer,
        db.ForeignKey("korisnik.id_korisnika"),
        nullable=False
    )
    id_dostavljaca = db.Column(
        db.Integer,
        db.ForeignKey("korisnik.id_korisnika"),
        nullable=True
    )
    id_adrese = db.Column(
        db.Integer,
        db.ForeignKey("adresa.id_adrese"),
        nullable=False
    )
    datum_kreiranja = db.Column(
        db.DateTime,
        default=datetime.now,
        nullable=False
    )
    status = db.Column(
        db.String(30),
        default="na_cekanju",
        nullable=False
    )
    napomena = db.Column(db.String(500))

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('na_cekanju', 'potvrdjena', "
            "'odbijena', 'spremna_za_preuzimanje', "
            "'u_transportu', 'isporucena', "
            "'otkazana', 'neuspela_dostava')",
            name="dozvoljen_status"
        ),
    )


class StavkaPorudzbine(db.Model):
    __tablename__ = "stavka_porudzbine"

    id_stavke = db.Column(db.Integer, primary_key=True)
    id_porudzbine = db.Column(
        db.Integer,
        db.ForeignKey("porudzbina.id_porudzbine"),
        nullable=False
    )
    id_proizvoda = db.Column(
        db.Integer,
        db.ForeignKey("proizvod.id_proizvoda"),
        nullable=False
    )
    kolicina = db.Column(db.Numeric(10, 2), nullable=False)
    jedinicna_cena = db.Column(db.Numeric(10, 2), nullable=False)

    __table_args__ = (
        db.UniqueConstraint(
            "id_porudzbine",
            "id_proizvoda",
            name="jedinstven_proizvod_u_porudzbini"
        ),
        db.CheckConstraint(
            "kolicina > 0",
            name="pozitivna_kolicina"
        ),
        db.CheckConstraint(
            "jedinicna_cena > 0",
            name="pozitivna_jedinicna_cena"
        ),
    )