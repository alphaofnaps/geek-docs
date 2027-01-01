#!/usr/bin/env python3
"""Membuat file data SQLite untuk pelajaran SQL: KURSUS/data/NN-nama.sqlite.

    python3 tools/data.py

Tanpa library tambahan. Isi tabelnya selalu sama. File tidak ditulis jika isinya
berbeda dari "data" milik pelajarannya di tools/syllabus.json.
"""
import argparse
import random
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

from check import ROOT, Syllabus, data_problems

# --- Rak Keliling, file Dasar: bazar kecil sebelum Babak 1 ------------------

BOOKS = [  # kode_buku, judul, penerbit, kategori, halaman, harga
    ('B01', 'Judul 00001', 'Penerbit 001', 'Anak', 32, 35000),
    ('B02', 'Judul 00002', 'Penerbit 001', 'Anak', 48, 42000),
    ('B03', 'Judul 00003', 'Penerbit 001', 'Novel', 288, 89000),
    ('B04', 'Judul 00004', 'Penerbit 001', 'Pelajaran', 160, 65000),
    ('B05', 'Judul 00005', 'Penerbit 001', 'Komik', 120, 45000),
    ('B06', 'Judul 00006', 'Penerbit 002', 'Novel', 320, 95000),
    ('B07', 'Judul 00007', 'Penerbit 002', 'Novel', None, 78000),
    ('B08', 'Judul 00008', 'Penerbit 002', 'Anak', 24, 30000),
    ('B09', 'Judul 00009', 'Penerbit 002', 'Pelajaran', 210, 72000),
    ('B10', 'Judul 00010', 'Penerbit 002', 'Komik', 128, 48000),
    ('B11', 'Judul 00011', 'Penerbit 003', 'Pelajaran', 144, 58000),
    ('B12', 'Judul 00012', 'Penerbit 003', 'Anak', 40, 39000),
    ('B13', 'Judul 00013', 'Penerbit 003', 'Novel', 416, 125000),
    ('B14', 'Judul 00014', 'Penerbit 003', 'Komik', None, 50000),
    ('B15', 'Judul 00015', 'Penerbit 003', 'Pelajaran', 264, 110000),
    ('B16', 'Judul 00016', 'Penerbit 004', 'Anak', 36, 38000),
    ('B17', 'Judul 00017', 'Penerbit 004', 'Novel', 352, 99000),
    ('B18', 'Judul 00018', 'Penerbit 004', 'Pelajaran', 480, 185000),
    ('B19', 'Judul 00019', 'Penerbit 004', 'Komik', 136, 52000),
    ('B20', 'Judul 00020', 'Penerbit 004', 'Anak', 64, 55000),
]

# Empat "tunai" berhuruf kecil dan tiga None disengaja: hasil hitungannya bisa keliru tanpa pesan error.
SALES = {  # tanggal: [(kode_buku, jumlah, cara_bayar, catatan), ...]
    '2101-03-04': [
        ('B01', 2, 'Tunai', None), ('B05', 1, 'Tunai', None), ('B03', 1, 'QRIS', None), ('B08', 3, 'Tunai', 'Bungkus kado'),
        ('B10', 1, 'Tunai', None), ('B14', 1, 'tunai', None), ('B06', 1, 'QRIS', None), ('B02', 1, 'Tunai', None),
        ('B12', 2, 'Tunai', None), ('B19', 1, None, None), ('B04', 1, 'Tunai', None), ('B17', 1, 'QRIS', None),
        ('B01', 1, 'Tunai', None), ('B05', 2, 'Tunai', None), ('B16', 1, 'tunai', None), ('B09', 1, 'QRIS', 'Minta nota'),
    ],
    '2101-03-05': [
        ('B05', 1, 'Tunai', None), ('B01', 1, 'Tunai', None), ('B13', 1, 'QRIS', None), ('B02', 2, 'Tunai', 'Minta dibungkus'),
        ('B10', 2, 'Tunai', None), ('B08', 1, 'Tunai', None), ('B18', 1, 'QRIS', 'Minta nota'), ('B14', 2, 'Tunai', None),
        ('B03', 1, 'QRIS', None), ('B20', 1, 'Tunai', None), ('B05', 3, 'QRIS', 'Bungkus kado'), ('B11', 1, 'Tunai', None),
        ('B12', 1, 'Tunai', None), ('B07', 1, 'QRIS', None), ('B19', 1, 'tunai', None), ('B01', 1, 'Tunai', None),
        ('B16', 2, 'Tunai', None), ('B06', 1, 'QRIS', None), ('B04', 2, 'QRIS', None), ('B10', 1, None, None),
        ('B08', 2, 'Tunai', None), ('B15', 1, 'QRIS', None), ('B02', 1, 'Tunai', None), ('B17', 1, 'QRIS', None),
        ('B14', 1, 'Tunai', None), ('B05', 1, 'Tunai', None),
    ],
    '2101-03-06': [
        ('B08', 1, 'Tunai', None), ('B03', 1, 'QRIS', None), ('B12', 1, 'Tunai', None), ('B10', 1, 'Tunai', None),
        ('B01', 2, 'Tunai', 'Bungkus kado'), ('B20', 1, 'QRIS', None), ('B09', 1, 'QRIS', None), ('B05', 1, 'Tunai', None),
        ('B16', 1, 'Tunai', None), ('B19', 2, 'QRIS', None), ('B13', 1, 'QRIS', None), ('B02', 1, None, None),
        ('B14', 1, 'Tunai', None), ('B04', 1, 'QRIS', None), ('B11', 1, 'tunai', None), ('B08', 1, 'Tunai', None),
        ('B07', 1, 'QRIS', 'Minta nota'), ('B10', 1, 'Tunai', None),
    ],
}


def build_basic(connection):
    """Dua tabel yang disalin dari catatan Excel: buku dan penjualan."""
    connection.executescript('''
        CREATE TABLE buku (
            kode_buku TEXT PRIMARY KEY,
            judul TEXT,
            penerbit TEXT,
            kategori TEXT,
            halaman INTEGER,
            harga INTEGER
        );
        CREATE TABLE penjualan (
            id INTEGER PRIMARY KEY,
            tanggal TEXT,
            kode_buku TEXT,
            jumlah INTEGER,
            total INTEGER,
            cara_bayar TEXT,
            catatan TEXT
        );''')
    connection.executemany('INSERT INTO buku VALUES (?, ?, ?, ?, ?, ?)', BOOKS)
    prices = {book[0]: book[-1] for book in BOOKS}
    connection.executemany(
        'INSERT INTO penjualan (tanggal, kode_buku, jumlah, total, cara_bayar, catatan) VALUES (?, ?, ?, ?, ?, ?)',
        [(date, code, quantity, quantity * prices[code], payment, note)
         for date, sales in SALES.items() for code, quantity, payment, note in sales])


# --- Rak Keliling, file Babak 2: gedung pameran Yogyakarta, tahun ke-2 -------

STOCK_TABLES = '''
    CREATE TABLE penerbit (
        id INTEGER PRIMARY KEY,
        nama TEXT NOT NULL,
        komisi_persen INTEGER NOT NULL
    );
    CREATE TABLE judul (
        id INTEGER PRIMARY KEY,
        penerbit_id INTEGER NOT NULL REFERENCES penerbit (id),
        isbn TEXT NOT NULL UNIQUE,
        nama TEXT NOT NULL,
        harga_label INTEGER
    );
    CREATE TABLE label (
        id INTEGER PRIMARY KEY,
        judul_id INTEGER NOT NULL REFERENCES judul (id),
        asal_stok TEXT NOT NULL,
        UNIQUE (judul_id, asal_stok)
    );
    CREATE TABLE kiriman (
        id INTEGER PRIMARY KEY,
        penerbit_id INTEGER NOT NULL REFERENCES penerbit (id),
        tanggal TEXT NOT NULL
    );
    CREATE TABLE kiriman_rinci (
        kiriman_id INTEGER NOT NULL REFERENCES kiriman (id),
        label_id INTEGER NOT NULL REFERENCES label (id),
        dikirim INTEGER NOT NULL,
        diterima_baik INTEGER,
        PRIMARY KEY (kiriman_id, label_id)
    );
    CREATE TABLE hitung_fisik (
        label_id INTEGER PRIMARY KEY REFERENCES label (id),
        sisa INTEGER NOT NULL,
        rusak INTEGER NOT NULL,
        contoh_baca INTEGER NOT NULL
    );
    CREATE TABLE transaksi (
        id INTEGER PRIMARY KEY,
        kasir TEXT NOT NULL,
        waktu TEXT NOT NULL,
        cara_bayar TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'selesai',
        waktu_batal TEXT
    );
    CREATE TABLE penjualan (
        id INTEGER PRIMARY KEY,
        transaksi_id INTEGER NOT NULL REFERENCES transaksi (id),
        label_id INTEGER NOT NULL REFERENCES label (id),
        harga_label INTEGER NOT NULL,
        diskon INTEGER NOT NULL DEFAULT 0,
        diskon_disetujui INTEGER,
        komisi_persen INTEGER
    );'''

PAID = 856_800_000  # uang dari pembeli; diskon 20%, jadi harga labelnya 5/4 dari ini
COMMISSION = 30
LUMBUNG = 6  # id penerbit Lumbung Huruf; penerbit lain bernama "Penerbit 001" dan seterusnya menurut id
TITLES = [80] * 5 + [92] + [79] * 10 + [78] * 2 + [88] * 6 + [89] * 6  # jumlah judul setiap penerbit, urut id
BOUGHT = {1: 23, LUMBUNG: 23, 9: 23, 12: 23, 15: 23, 20: 23, 22: 23, 24: 23, 26: 22, 28: 22, 30: 22}  # judul yang juga Stok Internal
LABEL_ORDER = [*range(7, 19), LUMBUNG, *range(1, 6), *range(19, 31)]  # urutan daftar judul diberi label, sehingga judul 421 mendapat 1041

# Yang sudah tampil di pelajaran 14 dan 15. Harga 48.500 bukan kelipatan Rp2.500, jadi judul 428 sengaja tidak terjual.
NAMED = {421: ('Statistik untuk Pemula', 85000), 428: ('Kopi di Lereng Merapi', 48500)}
FIRST_TRUCK = {1041: (20, 20), 1050: (15, 15), 1063: (25, 21), 1071: (20, 18), 1088: (30, 28)}  # kiriman 12: dikirim, diterima baik
SHOWN = {*FIRST_TRUCK, 1042}

LOST_LUMBUNG = {1060: 2, 1095: 1}  # label: eksemplar hilang
LOST_CONSIGNED = [1, 1, 1, 1, 1, 1, 1, 2, 2, 3, 3, 4]  # yang pertama di label tanpa penjualan
LOST_OWNED = [1, 2]
SWAPPED = [1, 1, -1]  # lebihnya label internal, selain judul 421 yang juga lebih 1


def share(total, weights, limits=None):
    """Membagi total menjadi bilangan bulat menurut bobotnya, tanpa melewati batas tiap bagian."""
    parts = [int(total * weight / sum(weights)) for weight in weights]
    if limits:
        parts = [min(pair) for pair in zip(parts, limits)]
    while sum(parts) < total:
        for index, weight in enumerate(weights):
            if sum(parts) < total and weight and not (limits and parts[index] >= limits[index]):
                parts[index] += 1
    return parts


def build_stock(connection):
    """Delapan tabel MD-01 untuk satu pameran, dari kiriman pertama sampai hitung fisik."""
    # Hanya random() yang dipakai, karena urutan angkanya dijamin sama di semua versi Python.
    chance = random.Random(2102).random

    def scramble(items):
        return sorted(items, key=lambda _: chance())

    # Judul dan label
    titles, labels, of_publisher = {}, {}, {}  # judul: penerbit; label: (judul, asal); penerbit: judulnya
    for publisher, count in enumerate(TITLES, 1):
        of_publisher[publisher] = range(len(titles) + 1, len(titles) + 1 + count)
        titles.update(dict.fromkeys(of_publisher[publisher], publisher))
    for publisher in LABEL_ORDER:
        mine, bought = of_publisher[publisher], BOUGHT.get(publisher, 0)
        both = {mine[index * (len(mine) // bought)] for index in range(bought)}
        for title in mine:
            for origin in ('titipan', 'internal')[:1 + (title in both)]:
                labels[len(labels) + 1] = (title, origin)
    consigned = [label for label, (_, origin) in labels.items() if origin == 'titipan']
    owned = [label for label, (_, origin) in labels.items() if origin == 'internal']
    label_of = {pair: label for label, pair in labels.items()}

    def labels_from(publisher, source):
        return [label for label in source if titles[labels[label][0]] == publisher]

    # Kiriman: 1-11 Stok Internal, 12-60 Stok Titipan. Lumbung Huruf memakai kiriman 12 dan 31.
    lumbung = labels_from(LUMBUNG, consigned)
    truck = [label for label in lumbung if label_of[421, 'titipan'] <= label <= 1090][:40]
    accepted = {1041: 30, 1042: 10, **{label: good for label, (_, good) in FIRST_TRUCK.items() if label != 1041}}
    for group, total in (([label for label in truck if label not in SHOWN], 490),
                         ([label for label in consigned if label not in truck], 36000 - 490 - 30 - 15 - 21 - 18 - 28),
                         ([label for label in owned if label != 1042], 3990)):
        accepted.update(zip(group, share(total, [6 + 18 * chance() for _ in group])))
    workdays = [day for day in (date(2102, 5, 1) + timedelta(days=offset) for offset in range(68)) if day.weekday() < 5]  # Senin 1 Mei - Jumat 7 Juli
    deliveries, details = [], []  # (id, penerbit, tanggal); [kiriman, label, dikirim, diterima baik]
    for number, publisher in enumerate(BOUGHT, 1):
        deliveries.append((number, publisher, workdays[number * 3 // 2]))
        details += [[number, label, accepted[label], accepted[label]] for label in labels_from(publisher, owned)]
    deliveries += [(12, LUMBUNG, date(2102, 6, 5)), (31, LUMBUNG, None)]
    details += [[12, label, *FIRST_TRUCK.get(label, (accepted[label],) * 2)] for label in truck]
    details += [[31, label, accepted[label], accepted[label]] for label in lumbung if label not in truck] + [[31, 1041, 10, 10]]
    others = scramble(publisher for publisher in of_publisher if publisher != LUMBUNG)
    numbers = [number for number in range(13, 61) if number != 31]
    for index, publisher in enumerate(others):
        mine = labels_from(publisher, consigned)
        first = len(mine) * (18 if index == 0 else 50 if index == 1 else 80 if index < 18 else 100) // 100
        again = set([label for label in mine[:first] if accepted[label] >= 6][:5 if index == 0 else 9 if index < 9 else 8]) if index < 18 else set()
        for label in mine:
            number = numbers[index if label in mine[:first] else 29 + index]
            later = accepted[label] // 3 if label in again else 0
            details.append([number, label, accepted[label] - later, accepted[label] - later])
            if later:
                details.append([numbers[29 + index], label, later, later])
        deliveries += [(number, publisher, None) for number in numbers[index::29]]
    for index, delivery in enumerate(sorted(deliveries)):
        if delivery[2] is None:
            day = workdays[delivery[0] + 13 if delivery[0] < 15 else 28 + (delivery[0] - 15) * 22 // 46]
            deliveries[deliveries.index(delivery)] = (*delivery[:2], day)
    short = scramble(detail for detail in details if detail[0] > 12 and detail[1] not in SHOWN)[:12]
    for detail, missing in zip(short, [1, 2, 1, 3, 1, 2, 1, 4, 1, 2, 1, 3]):
        detail[2] += missing

    # Yang hilang, tertukar, rusak, dan menjadi contoh baca
    plain = [label for label in scramble(consigned) if label not in lumbung and (labels[label][0], 'internal') not in label_of]
    lost = {**LOST_LUMBUNG, **dict(zip(plain, LOST_CONSIGNED))}
    both = [label for label in scramble(owned) if label != 1042]
    lost.update(zip(both, LOST_OWNED))
    swapped = {1042: 1, **dict(zip(both[len(LOST_OWNED):], SWAPPED))}
    found = {label: -count for label, count in lost.items()}  # ditemukan dikurangi tercatat
    for label, extra in swapped.items():
        found[label], found[label_of[labels[label][0], 'titipan']] = extra, -extra
    shelf = [label for label in plain[len(LOST_CONSIGNED):] if accepted[label] >= 10]
    samples = dict.fromkeys([1041] + shelf[:99], 1)
    damaged = dict(zip(shelf[90:], [1, 2, 1, 1, 1] * 6 + [1] * 4))

    # Penjualan per label
    unsold = {1050, plain[0], *shelf[200:390], *scramble(label for label in owned if label not in found)[:18]}
    fixed = {1041: 13, 1042: 4}
    sold = dict(fixed)
    for group, total in ((consigned, 12600 - 1260 - 13), (owned, 1260 - 4)):
        free = [label for label in group if label not in fixed]
        weights = [0 if label in unsold else accepted[label] * (0.05 + chance() ** 1.5) for label in free]
        sold.update(zip(free, share(total, weights, [accepted[label] - (6 if label in found or label in samples or label in damaged else 0)
                                                     for label in free])))

    # Harga label kelipatan Rp2.500, digeser sampai jumlah uangnya tepat
    copies = dict.fromkeys(titles, 0)
    for label, count in sold.items():
        copies[labels[label][0]] += count
    prices = {title: 30000 + 2500 * int(68 * min(chance(), chance())) for title in titles}
    prices.update({title: price for title, (_, price) in NAMED.items()})
    gap = (PAID * 5 // 4 - sum(prices[title] * count for title, count in copies.items())) // 2500
    adjustable = sorted(scramble(title for title, count in copies.items() if count and title not in NAMED), key=lambda title: -copies[title])
    while gap:
        for title in adjustable:
            step = 1 if gap > 0 else -1
            if copies[title] <= abs(gap) and 30000 <= prices[title] + 2500 * step <= 200000:
                prices[title] += 2500 * step
                gap -= copies[title] * step

    # Transaksi: 6.300 selesai dan 40 batal, tujuh hari, sepuluh kasir
    basket = scramble(label for label, count in sold.items() for _ in range(count))
    dropped = [1041, *shelf[200:205], *shelf[400:474]]  # eksemplar di transaksi batal; lima di antaranya label yang tidak pernah terjual
    payments = [(size, 'selesai') for size in [1, 1, 2, 3, 3, 2, 1, 4, 2, 1] * 630] + [(size, 'batal') for size in [1, 2, 3, 2] * 10]
    days = [day for day, count in enumerate([790, 800, 810, 830, 900, 1120, 1090]) for _ in range(count)]
    opening = datetime(2102, 7, 10, 10)
    moments = sorted(opening + timedelta(days=day, seconds=int(39600 * chance())) for day in days)
    payment_rows, sale_rows = [], []
    for number, (moment, (size, status)) in enumerate(zip(moments, scramble(payments)), 1):
        cancelled = moment + timedelta(seconds=120 + int(1200 * chance())) if status == 'batal' else None
        payment_rows.append((number, f'K{1 + int(10 * chance()):02}', str(moment), 'Tunai' if chance() < 0.45 else 'QRIS', status,
                             cancelled and str(cancelled)))
        for _ in range(size):
            label = (dropped if status == 'batal' else basket).pop()
            title, origin = labels[label]
            discount = prices[title] // 5
            approved = (discount, COMMISSION) if origin == 'titipan' else (None, None)
            sale_rows.append((len(sale_rows) + 1, number, label, prices[title], discount, *approved))

    connection.executescript(STOCK_TABLES)
    for table, rows in {
        'penerbit': [(number, 'Lumbung Huruf' if number == LUMBUNG else f'Penerbit {number:03}', COMMISSION) for number in of_publisher],
        'judul': [(title, publisher, f'99900000{title:05}', NAMED.get(title, (f'Judul {title:05}',))[0], prices[title])  # awalan 999 bukan ISBN asli
                  for title, publisher in titles.items()],
        'label': [(label, *pair) for label, pair in labels.items()],
        'kiriman': [(number, publisher, str(day)) for number, publisher, day in sorted(deliveries)],
        'kiriman_rinci': sorted(details),
        'hitung_fisik': [(label, accepted[label] - sold[label] + found.get(label, 0) - damaged.get(label, 0) - samples.get(label, 0),
                          damaged.get(label, 0), samples.get(label, 0)) for label in labels],
        'transaksi': payment_rows,
        'penjualan': sale_rows,
    }.items():
        connection.executemany(f'INSERT INTO {table} VALUES ({", ".join("?" * len(rows[0]))})', rows)


# --- Menulis file -----------------------------------------------------------

BUILDERS = {  # file data: pembuat tabelnya
    'rak-keliling/data/03-tabel-dan-sql-dasar.sqlite': build_basic,
    'rak-keliling/data/16-sql-untuk-mencocokkan-stok.sqlite': build_stock,
}


def contents(path):
    """Susunan tabel dan semua barisnya. Byte file bisa berbeda antarversi SQLite, jadi tidak dibandingkan."""
    try:
        with closing(sqlite3.connect(path)) as connection:
            return list(connection.iterdump())
    except sqlite3.DatabaseError:
        return None


def main():
    parser = argparse.ArgumentParser(description='Membuat file data SQLite untuk pelajaran SQL.')
    parser.add_argument('site', metavar='situs', nargs='?', type=Path, default=ROOT / 'docs')
    parser.add_argument('--silabus', dest='syllabus', type=Path, default=ROOT / 'tools/syllabus.json')
    arguments = parser.parse_args()
    failed = False
    for item in (item for course in Syllabus(arguments.syllabus).courses for item in course.lessons.values()):
        if item.data_file not in BUILDERS:
            continue
        path = arguments.site / item.data_file
        with tempfile.TemporaryDirectory() as folder:
            draft = Path(folder) / path.name
            with closing(sqlite3.connect(draft)) as connection:
                BUILDERS[item.data_file](connection)
                connection.commit()
            problems = data_problems(draft, item.data) if item.data else ['isinya belum dijanjikan di "data" milik pelajarannya di silabus']
            for problem in problems:
                print(f'{item.data_file}: {problem}', file=sys.stderr)
            if problems:
                failed = True
                print(f'{item.data_file}: tidak ditulis', file=sys.stderr)
                continue
            current = path.exists() and contents(path) == contents(draft)
            if not current:
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(draft, path)
            print(f'{item.data_file}: {path.stat().st_size} byte, {"sudah sesuai" if current else "ditulis ulang"}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
