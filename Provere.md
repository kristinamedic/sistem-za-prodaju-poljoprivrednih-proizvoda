# Poljoprivredna online pijaca – evidencija provera

Provere R01–R04 izvode se redom. Za ponavljanje su potrebni probni nalozi poljoprivrednika i kupca iz [uputstva za pokretanje](README.md). Na početku u ponudi nema proizvoda „Probna jabuka“, a kupac ima praznu korpu i jednu sačuvanu adresu.

U nastavku su odvojena zapažanja iz pregledača i dodatne provere na zasebnoj kopiji aplikacije (verzija `19d723d`). Na toj kopiji zahtevi su poslati direktno Flask aplikaciji, a podaci su provereni u SQLite bazi. Tako je proverena i reakcija servera na unose koje pregledač zaustavlja pre slanja.

## R01 – Unos proizvoda sa neispravnom cenom

- **Početno stanje i koraci.** Kao poljoprivrednik otvoriti „Moji proizvodi“. Pokušati da se sačuva „Probna jabuka“ iz kategorije „Voće“, sa količinom 3 kg i cenom 0 RSD po kilogramu.
- **Očekivani rezultat.** Sistem odbija cenu 0. Proizvod se ne upisuje u bazu.
- **Stvarni rezultat u pregledaču.** Pregledač je zaustavio slanje forme i prikazao da je najniža dozvoljena cena 0,01 RSD.
- **Provera na zasebnoj kopiji.** Server je vratio poruku „Cena mora biti veća od nule.“ U tabeli `proizvod` nije bilo zapisa za „Probnu jabuku“.
- **Status.** Prošlo.

## R02 – Pokušaj kupovine veće količine od raspoložive

- **Početno stanje i koraci.** Kao poljoprivrednik sačuvati isti proizvod sa cenom 150 RSD/kg i zalihom 3 kg. Kao kupac u katalogu pokušati da se u praznu korpu doda 4 kg.
- **Očekivani rezultat.** Dodavanje se odbija. Korpa ostaje prazna, a zaliha ostaje 3 kg.
- **Stvarni rezultat u pregledaču.** Pregledač je zaustavio slanje forme i prikazao da je najveća dozvoljena količina 3 kg.
- **Provera na zasebnoj kopiji.** Server je vratio poruku „Tražena količina nije dostupna.“ Korpa je ostala prazna. U tabeli `proizvod` zaliha je ostala 3 kg.
- **Status.** Prošlo.

## R03 – Kupovina tačno raspoložive količine

- **Početno stanje i koraci.** Na zalihama su 3 kg po 150 RSD/kg. Kao kupac dodati sva 3 kg u korpu, izabrati adresu i kliknuti na „Poruči“. Otvoriti „Moje porudžbine“, a zatim kao poljoprivrednik „Primljene porudžbine“.
- **Očekivani rezultat.** Kreira se jedna porudžbina od 450 RSD, vidljiva obema stranama. Korpa se prazni, a zaliha pada na 0 kg.
- **Stvarni rezultat u pregledaču.** Posle kupovine raspoloživa količina iznosila je 0 kg.
- **Provera na zasebnoj kopiji.** Dodavanje u korpu nije promenilo zalihu. Posle poručivanja u bazi je sačuvana jedna porudžbina sa jednom stavkom od 3 kg po 150 RSD/kg. Zaliha je bila 0 kg, korpa je bila prazna, a oba pregleda prikazala su 450 RSD.
- **Status.** Prošlo.

## R04 – Brisanje proizvoda povezanog sa porudžbinom

- **Početno stanje i koraci.** „Probna jabuka“ je stavka porudžbine iz R03. Kao poljoprivrednik u odeljku „Moji proizvodi“ pokušati brisanje tog proizvoda, pa otvoriti primljenu porudžbinu.
- **Očekivani rezultat.** Sistem odbija brisanje. Proizvod i stavka ostaju povezani, a iznos porudžbine ostaje 450 RSD.
- **Stvarni rezultat u pregledaču.** Aplikacija je prikazala poruku „Proizvod koji je deo porudžbine ne može se obrisati.“
- **Provera na zasebnoj kopiji.** Upit nad tabelama `proizvod`, `stavka_porudzbine` i `porudzbina` vratio je iste povezane zapise pre i posle pokušaja brisanja. Iznos porudžbine ostao je 450 RSD.
- **Status.** Prošlo.

## Obim provera

Provere obuhvataju unos proizvoda, kontrolu zaliha, kupovinu i očuvanje podataka o porudžbini.