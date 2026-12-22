# Poljoprivredna online pijaca

Studentski projekat iz predmeta Razvoj softvera. Autorka je [@kristinamedic](https://github.com/kristinamedic).

Poljoprivrednik objavljuje proizvode, cene i raspoložive količine. Kupac pretražuje ponudu po nazivu, bira proizvode i adresu i kreira porudžbinu. Obe strane mogu da pregledaju porudžbinu, a sistem pri uspešnom upisu umanjuje zalihe.

## Pokretanje na Windowsu

Potrebni su Git i Python. Aplikacija je proverena sa Pythonom 3.12.16. Komande se izvršavaju u PowerShell terminalu.

### 1. Preuzimanje i priprema okruženja

```powershell
git clone https://github.com/kristinamedic/sistem-za-prodaju-poljoprivrednih-proizvoda.git
cd sistem-za-prodaju-poljoprivrednih-proizvoda
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Baza i probni nalozi

```powershell
python create_db.py
python unesi_pocetne_podatke.py
```

Prva komanda kreira nedostajuće tabele u lokalnoj bazi `instance/baza.db`. Druga kreira probne naloge. Izaberite jednu probnu lozinku od najmanje osam karaktera i unesite je dva puta. Unos se ne vidi u terminalu. Skripta preskače postojeće imejl adrese i ne menja ranije lozinke.

| Uloga | Imejl |
|---|---|
| Poljoprivrednik | poljoprivrednik@test.rs |
| Kupac | kupac@test.rs |
| Dostavljač 1 | dostavljac1@test.rs |
| Dostavljač 2 | dostavljac2@test.rs |

Nakon kreiranja probnih naloga potrebno je uneti proizvode i adresu kupca kako bi se omogućilo kreiranje porudžbine.

### 3. Pokretanje servera

```powershell
python app.py
```

Otvorite [http://127.0.0.1:5000/](http://127.0.0.1:5000/). Server se zaustavlja kombinacijom Ctrl + C. Za naredna pokretanja dovoljno je aktivirati okruženje u folderu projekta i pokrenuti `python app.py`.

## Primer kupovine

1. Prijavite se kao poljoprivrednik. U odeljku **Moji proizvodi** dodajte proizvod „Jabuka“, kategoriju „Voće“, cenu 150 RSD, količinu 3 i jedinicu mere kg. Odjavite se.
2. Prijavite se kao kupac. U odeljku **Moje adrese** dodajte probnu adresu, na primer Probna 1, 11000 Beograd.
3. U **Katalogu proizvoda** pretražite „JAB“. Pokušajte da dodate 4 kg jabuka. Sistem odbija zahtev jer su dostupna samo 3 kg.
4. Dodajte 3 kg. U odeljku **Moja korpa** proverite ukupan iznos od 450 RSD, izaberite adresu i kliknite na **Poruči**.
5. Pregledajte **Moje porudžbine**. Odjavite se i kao poljoprivrednik otvorite **Primljene porudžbine**. Proverite stavku, iznos i adresu. U ponudi poljoprivrednika preostalo je 0 kg jabuka.

## Funkcionalnosti i poslovna pravila

| Deo aplikacije | Pravilo i podaci |
|---|---|
| Registracija i prijava | Samostalno se registruje kupac. Tabela `korisnik` čuva ulogu i heš lozinke. Server proverava prijavu i prava pristupa. |
| Moje adrese | Kupac upravlja sopstvenim zapisima u tabeli `adresa`. Adresa korišćena u porudžbini ne može se menjati ni brisati. |
| Moji proizvodi | Poljoprivrednik unosi, pregleda, menja i briše svoje proizvode. Cena mora biti pozitivna, a zaliha može biti nula. Za komade se prihvataju samo cele količine. |
| Katalog i korpa | Katalog prikazuje proizvode sa pozitivnom zalihom. Korpa se čuva u sesiji i može da sadrži proizvode jednog poljoprivrednika. Dodavanje u korpu ne rezerviše zalihu. |
| Kreiranje porudžbine | Server ponovo proverava podatke o proizvodima, zalihe i vlasništvo nad adresom. Upis u `porudzbina` i `stavka_porudzbine` i umanjenje količine u `proizvod` deo su jedne transakcije. |
| Pregled porudžbina | Kupac vidi svoje porudžbine, a poljoprivrednik primljene porudžbine za svoje proizvode. Stavka čuva cenu u trenutku kupovine. Već poručen proizvod ne može se obrisati niti mu se mogu promeniti naziv i jedinica mere. |

## Tehnologije i ograničenja

Python i Flask obrađuju zahteve u `app.py`. Flask-Login upravlja prijavom, Flask-WTF proverava CSRF tokene, a Werkzeug obrađuje lozinke. Flask-SQLAlchemy povezuje klase iz `models.py` sa SQLite bazom. Za prikaz se koriste Jinja2 i HTML šabloni u folderu `templates` i CSS u `static/style.css`.

Obim projekta je ograničen na upravljanje ponudom, evidentiranje prodaje i kontrolu zaliha. Porudžbina dobija početni status `na_cekanju`. Dostavljač ima nalog i početnu stranicu. Potvrđivanje, odbijanje, otkazivanje, dodela dostavljača i praćenje isporuke planirani su za dalji razvoj.

Aplikacija je namenjena lokalnoj demonstraciji. Pri ponovnom pokretanju servera generiše se novi tajni ključ, pa je potrebna nova prijava. Privremena korpa se gubi, a sačuvane porudžbine ostaju u bazi.

Upotreba AI alata za izradu, objašnjavanje i proveru projekta opisana je u zasebnom dokumentu AI statement.
