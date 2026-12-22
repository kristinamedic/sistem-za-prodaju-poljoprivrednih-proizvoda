from getpass import getpass
from werkzeug.security import generate_password_hash

from app import app
from models import db, Korisnik

pocetni_korisnici = [
    {
        "ime": "Petar",
        "prezime": "Petrovic",
        "imejl": "poljoprivrednik@test.rs",
        "broj_telefona": "0601111111",
        "uloga": "poljoprivrednik"
    },
    {
        "ime": "Marko",
        "prezime": "Markovic",
        "imejl": "dostavljac1@test.rs",
        "broj_telefona": "0602222222",
        "uloga": "dostavljac"
    },
    {
        "ime": "Jovan",
        "prezime": "Jovanovic",
        "imejl": "dostavljac2@test.rs",
        "broj_telefona": "0603333333",
        "uloga": "dostavljac"
    },
    {
        "ime": "Milica",
        "prezime": "Milic",
        "imejl": "kupac@test.rs",
        "broj_telefona": "0604444444",
        "uloga": "kupac"
    }
]

def unesi_pocetne_podatke():
    lozinka = None
    dodati = []

    for podaci in pocetni_korisnici:
        postojeci_korisnik = db.session.execute(
            db.select(Korisnik).where(Korisnik.imejl == podaci["imejl"])
        ).scalar_one_or_none()

        if postojeci_korisnik is not None:
            print(f'Korisnik vec postoji: {podaci["imejl"]}')
            continue

        # Ista probna lozinka koristi se samo za nove naloge.
        if lozinka is None:
            lozinka = getpass("Unesite lozinku za nove probne naloge: ")
            if len(lozinka) < 8 or not lozinka.strip():
                raise SystemExit("Unesite najmanje 8 karaktera, ne samo razmake.")
            if lozinka != getpass("Ponovite lozinku: "):
                raise SystemExit("Lozinke se ne podudaraju. Nalozi nisu dodati.")

        novi_korisnik = Korisnik(
            ime=podaci["ime"],
            prezime=podaci["prezime"],
            imejl=podaci["imejl"],
            lozinka_hash=generate_password_hash(lozinka),
            broj_telefona=podaci["broj_telefona"],
            uloga=podaci["uloga"]
        )
        db.session.add(novi_korisnik)
        dodati.append(novi_korisnik)

    db.session.commit()

    for korisnik in dodati:
        print(f"Dodat korisnik: {korisnik.imejl} ({korisnik.uloga})")
    print(f"Broj novih naloga: {len(dodati)}")


if __name__ == "__main__":
    with app.app_context():
        unesi_pocetne_podatke()
