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
from itertools import cycle
from pathlib import Path
from typing import NamedTuple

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
        [(day, code, quantity, quantity * prices[code], payment, note)
         for day, sales in SALES.items() for code, quantity, payment, note in sales])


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
    whole = sum(weights)
    parts = [int(total * weight / whole) for weight in weights]
    if limits:
        parts = [min(pair) for pair in zip(parts, limits)]
    rest = total - sum(parts)
    while rest > 0:
        for index, weight in enumerate(weights):
            if rest > 0 and weight and not (limits and parts[index] >= limits[index]):
                parts[index] += 1
                rest -= 1
    return parts


def settle(prices, copies, titles, total, step=2500):
    """Menggeser harga judul sebesar step, mulai dari yang paling laku, sampai jumlah uangnya tepat total."""
    titles = sorted(titles, key=lambda title: -copies[title])
    gap = (total - sum(prices[title] * copies[title] for title in titles)) // step
    while gap:
        for title in titles:
            direction = 1 if gap > 0 else -1
            if copies[title] <= abs(gap) and 30000 <= prices[title] + step * direction <= 200000:
                prices[title] += step * direction
                gap -= copies[title] * direction


def scramble(items, chance):
    """Mengacak urutan dengan satu angka acak per isi."""
    return sorted(items, key=lambda _: chance())


def workdays(start, end):
    """Senin sampai Jumat, dari start sampai end."""
    return [day for day in (start + timedelta(days=offset) for offset in range((end - start).days + 1)) if day.weekday() < 5]


def number_titles(counts):
    """Menomori judul menurut urutan penerbit. Hasilnya {judul: penerbit} dan {penerbit: judulnya}."""
    titles, of_publisher = {}, {}
    for publisher, count in enumerate(counts, 1):
        of_publisher[publisher] = range(len(titles) + 1, len(titles) + 1 + count)
        titles.update(dict.fromkeys(of_publisher[publisher], publisher))
    return titles, of_publisher


def number_labels(titles, both):
    """Menomori label menurut urutan judul: {label: (judul, asal)}. Judul di both juga mendapat label internal."""
    pairs = ((title, origin) for title in titles for origin in ('titipan', 'internal')[:1 + (title in both)])
    return dict(enumerate(pairs, 1))


def copies_per_title(titles, labels, sold):
    """Jumlah eksemplar terjual setiap judul, dari semua labelnya."""
    copies = dict.fromkeys(titles, 0)
    for label, count in sold.items():
        copies[labels[label][0]] += count
    return copies


def starting_prices(titles, chance):
    """Harga label kelipatan Rp2.500 sebelum digeser settle, kecuali judul di NAMED yang harganya tetap."""
    prices = {title: 30000 + 2500 * int(68 * min(chance(), chance())) for title in titles}
    prices.update({title: price for title, (_, price) in NAMED.items()})
    return prices


def publisher_rows(of_publisher):
    """Baris tabel penerbit."""
    return [(publisher, 'Lumbung Huruf' if publisher == LUMBUNG else f'Penerbit {publisher:03}', COMMISSION) for publisher in of_publisher]


def title_rows(titles, prices):
    """Baris tabel judul. Awalan 999 bukan ISBN asli."""
    return [(title, publisher, f'99900000{title:05}', NAMED.get(title, (f'Judul {title:05}',))[0], prices[title])
            for title, publisher in titles.items()]


def insert_rows(connection, tables):
    """Mengisi setiap tabel di {tabel: barisnya}."""
    for table, rows in tables.items():
        connection.executemany(f'INSERT INTO {table} VALUES ({", ".join("?" * len(rows[0]))})', rows)


def build_stock(connection):
    """Delapan tabel MD-01 untuk satu pameran, dari kiriman pertama sampai hitung fisik."""
    # Hanya random() yang dipakai, karena urutan angkanya dijamin sama di semua versi Python.
    chance = random.Random(2102).random

    # Judul dan label
    titles, of_publisher = number_titles(TITLES)
    both_origins = set()
    for publisher, bought in BOUGHT.items():
        mine = of_publisher[publisher]
        both_origins.update(mine[index * (len(mine) // bought)] for index in range(bought))
    labels = number_labels([title for publisher in LABEL_ORDER for title in of_publisher[publisher]], both_origins)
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
    open_days = workdays(date(2102, 5, 1), date(2102, 7, 7))  # Senin sampai Jumat
    deliveries, details = [], []  # (id, penerbit, tanggal); [kiriman, label, dikirim, diterima baik]
    for number, publisher in enumerate(BOUGHT, 1):
        deliveries.append((number, publisher, open_days[number * 3 // 2]))
        details += [[number, label, accepted[label], accepted[label]] for label in labels_from(publisher, owned)]
    deliveries += [(12, LUMBUNG, date(2102, 6, 5)), (31, LUMBUNG, None)]
    details += [[12, label, *FIRST_TRUCK.get(label, (accepted[label],) * 2)] for label in truck]
    details += [[31, label, accepted[label], accepted[label]] for label in lumbung if label not in truck] + [[31, 1041, 10, 10]]
    others = scramble((publisher for publisher in of_publisher if publisher != LUMBUNG), chance)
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
            day = open_days[delivery[0] + 13 if delivery[0] < 15 else 28 + (delivery[0] - 15) * 22 // 46]
            deliveries[deliveries.index(delivery)] = (*delivery[:2], day)
    short = scramble((detail for detail in details if detail[0] > 12 and detail[1] not in SHOWN), chance)[:12]
    for detail, missing in zip(short, [1, 2, 1, 3, 1, 2, 1, 4, 1, 2, 1, 3]):
        detail[2] += missing

    # Yang hilang, tertukar, rusak, dan menjadi contoh baca
    plain = [label for label in scramble(consigned, chance) if label not in lumbung and (labels[label][0], 'internal') not in label_of]
    lost = {**LOST_LUMBUNG, **dict(zip(plain, LOST_CONSIGNED))}
    both = [label for label in scramble(owned, chance) if label != 1042]
    lost.update(zip(both, LOST_OWNED))
    swapped = {1042: 1, **dict(zip(both[len(LOST_OWNED):], SWAPPED))}
    found = {label: -count for label, count in lost.items()}  # ditemukan dikurangi tercatat
    for label, extra in swapped.items():
        found[label], found[label_of[labels[label][0], 'titipan']] = extra, -extra
    shelf = [label for label in plain[len(LOST_CONSIGNED):] if accepted[label] >= 10]
    samples = dict.fromkeys([1041] + shelf[:99], 1)
    damaged = dict(zip(shelf[90:], [1, 2, 1, 1, 1] * 6 + [1] * 4))

    # Penjualan per label
    unsold = {1050, plain[0], *shelf[200:390], *scramble((label for label in owned if label not in found), chance)[:18]}
    fixed = {1041: 13, 1042: 4}
    sold = dict(fixed)
    for group, total in ((consigned, 12600 - 1260 - 13), (owned, 1260 - 4)):
        free = [label for label in group if label not in fixed]
        weights = [0 if label in unsold else accepted[label] * (0.05 + chance() ** 1.5) for label in free]
        sold.update(zip(free, share(total, weights, [accepted[label] - (6 if label in found or label in samples or label in damaged else 0)
                                                     for label in free])))

    # Harga label digeser sampai jumlah uangnya tepat
    copies = copies_per_title(titles, labels, sold)
    prices = starting_prices(titles, chance)
    settle(prices, copies, scramble((title for title, count in copies.items() if count and title not in NAMED), chance),
           PAID * 5 // 4 - sum(prices[title] * copies[title] for title in NAMED))

    # Transaksi: 6.300 selesai dan 40 batal, tujuh hari, sepuluh kasir
    basket = scramble((label for label, count in sold.items() for _ in range(count)), chance)
    dropped = [1041, *shelf[200:205], *shelf[400:474]]  # eksemplar di transaksi batal; lima di antaranya label yang tidak pernah terjual
    payments = [(size, 'selesai') for size in [1, 1, 2, 3, 3, 2, 1, 4, 2, 1] * 630] + [(size, 'batal') for size in [1, 2, 3, 2] * 10]
    days = [day for day, count in enumerate([790, 800, 810, 830, 900, 1120, 1090]) for _ in range(count)]
    opening = datetime(2102, 7, 10, 10)
    moments = sorted(opening + timedelta(days=day, seconds=int(39600 * chance())) for day in days)
    payment_rows, sale_rows = [], []
    for number, (moment, (size, status)) in enumerate(zip(moments, scramble(payments, chance)), 1):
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
    insert_rows(connection, {
        'penerbit': publisher_rows(of_publisher),
        'judul': title_rows(titles, prices),
        'label': [(label, *pair) for label, pair in labels.items()],
        'kiriman': [(number, publisher, str(day)) for number, publisher, day in sorted(deliveries)],
        'kiriman_rinci': sorted(details),
        'hitung_fisik': [(label, accepted[label] - sold[label] + found.get(label, 0) - damaged.get(label, 0) - samples.get(label, 0),
                          damaged.get(label, 0), samples.get(label, 0)) for label in labels],
        'transaksi': payment_rows,
        'penjualan': sale_rows,
    })


# --- Rak Keliling, file Krisis: pameran nasional di Jakarta, tahun ke-5 -------

CRISIS_TABLES = STOCK_TABLES.replace('waktu TEXT NOT NULL,', 'waktu TEXT NOT NULL,\n        waktu_diterima TEXT NOT NULL,') + '''
    CREATE TABLE laporan (
        id INTEGER PRIMARY KEY,
        penerbit_id INTEGER NOT NULL UNIQUE REFERENCES penerbit (id),
        versi INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'draf',
        waktu_dibuat TEXT NOT NULL,
        tanggal_diterima TEXT,
        tanggal_disetujui TEXT,
        tanggal_dibayar TEXT
    );
    CREATE TABLE laporan_rinci (
        laporan_id INTEGER NOT NULL REFERENCES laporan (id),
        label_id INTEGER NOT NULL REFERENCES label (id),
        terjual INTEGER NOT NULL,
        rusak INTEGER NOT NULL,
        contoh_baca INTEGER NOT NULL,
        sisa INTEGER NOT NULL,
        belum_terjelaskan INTEGER NOT NULL,
        hak_penerbit INTEGER NOT NULL,
        PRIMARY KEY (laporan_id, label_id)
    );
    CREATE TABLE laporan_riwayat (
        laporan_id INTEGER NOT NULL REFERENCES laporan (id),
        waktu TEXT NOT NULL,
        dari TEXT,
        ke TEXT NOT NULL,
        oleh TEXT NOT NULL,
        keterangan TEXT,
        PRIMARY KEY (laporan_id, waktu)
    );
    CREATE TABLE persetujuan_diskon (
        id INTEGER PRIMARY KEY,
        penerbit_id INTEGER NOT NULL REFERENCES penerbit (id),
        persen INTEGER NOT NULL,
        mulai TEXT NOT NULL,
        sampai TEXT NOT NULL,
        tanggal_disetujui TEXT NOT NULL
    );
    CREATE TABLE catatan_penerbit (
        judul_id INTEGER PRIMARY KEY REFERENCES judul (id),
        dikirim INTEGER NOT NULL,
        kembali INTEGER NOT NULL
    );
    CREATE TABLE tutup_kas (
        kasir TEXT NOT NULL,
        tanggal TEXT NOT NULL,
        tunai INTEGER NOT NULL,
        qris INTEGER NOT NULL,
        catatan TEXT,
        PRIMARY KEY (kasir, tanggal)
    );'''

CRISIS_PAID = 7_650_000_000
AVERAGE = 85_000  # rata-rata harga label di setiap kelompok buku cerita, sehingga hak penerbitnya Rp47.600
OPENING = datetime(2105, 7, 10, 10)  # Jumat; tutup Minggu 19 Juli
DAILY = [4100, 5300, 5200, 3700, 3700, 3800, 3900, 4200, 5500, 5600]  # transaksi selesai setiap hari
EXTRA_DAYS = 8  # potongan tambahan 10% mulai hari dengan indeks ini, yaitu dua hari terakhir
FIRST_EXTRA = OPENING + timedelta(days=EXTRA_DAYS, hours=-1)
OFFLINE = {12: datetime(2105, 7, 28, 9, 12), 27: datetime(2105, 7, 28, 9, 20), 41: datetime(2105, 7, 28, 9, 31)}  # laptop: waktu dinyalakan
OFFLINE_FROM = datetime(2105, 7, 19, 17)
REPORTED = datetime(2105, 7, 26, 8)
OTHER_CAUSES = {  # penyebab: eksemplar, letak penerbitnya di antara 37 yang terdampak
    'late': (160, range(14)),
    'lost': (130, range(9, 27)),
    'extra': (900, range(19, 31)),
    'short': (120, (2, 11, 16, 24, 29, *range(31, 37))),
}
LUMBUNG_CAUSES = {'late': 90, 'lost': 45, 'extra': 600, 'short': 45}
PIECES = {'late': [1, 2, 1, 1, 2], 'lost': [1, 1, 2, 1, 3], 'extra': [1, 3, 5, 8, 4, 2, 6], 'short': [1, 2, 4, 1, 3]}  # eksemplar per label


class CrisisStock(NamedTuple):
    """Judul, label, dan jumlah diterima baik, yang dipakai semua langkah build_crisis."""
    titles: dict  # judul: penerbit
    of_publisher: dict  # penerbit: judulnya
    both: set  # judul yang juga Stok Internal
    labels: dict  # label: (judul, asal)
    publisher_of: dict  # label: penerbit
    lumbung: list  # label titipan Lumbung Huruf
    others: list  # label titipan penerbit lain
    owned: list  # label internal
    accepted: dict  # label: eksemplar


def crisis_stock(chance):
    """Judul dan label. Lumbung Huruf mendapat judul 401-1000."""
    titles, of_publisher = number_titles([80] * 5 + [600] + share(14000, [0.7 + 0.6 * chance() for _ in range(144)]))
    bought = {LUMBUNG, *scramble((publisher for publisher in of_publisher if publisher != LUMBUNG), chance)[:29]}
    both = {421}
    for publisher in sorted(bought):
        both.update(scramble((title for title in of_publisher[publisher] if title != 421), chance)[:49 if publisher == LUMBUNG else 50])
    labels = number_labels(titles, both)
    publisher_of = {label: titles[title] for label, (title, _) in labels.items()}
    lumbung = [label for label, (_, origin) in labels.items() if origin == 'titipan' and publisher_of[label] == LUMBUNG]
    others = [label for label, (_, origin) in labels.items() if origin == 'titipan' and publisher_of[label] != LUMBUNG]
    owned = [label for label, (_, origin) in labels.items() if origin == 'internal']
    accepted = {}
    for group, total in ((lumbung, 41955), (others, 273045), (owned, 35000)):
        accepted.update(zip(group, share(total, [6 + 18 * chance() for _ in group])))
    return CrisisStock(titles, of_publisher, both, labels, publisher_of, lumbung, others, owned, accepted)


def crisis_causes(stock, chance):
    """Keempat penyebab: {penyebab: {label: eksemplar}}.

    Setiap judul paling banyak terkena satu, sehingga uang setiap penyebab bisa dihitung terpisah.
    """
    causes = {cause: {} for cause in OTHER_CAUSES}
    free = {}
    for label in scramble([*stock.lumbung, *stock.others], chance):
        title = stock.labels[label][0]
        if title not in stock.both and title not in NAMED and stock.accepted[label] >= 16:
            free.setdefault(stock.publisher_of[label], []).append(label)

    def spread(cause, copies, pool):
        sizes = cycle(PIECES[cause])
        while copies:
            piece = min(copies, next(sizes))
            causes[cause][pool.pop()] = piece
            copies -= piece

    affected = scramble((publisher for publisher in stock.of_publisher if publisher != LUMBUNG), chance)[:37]
    for cause, (copies, places) in OTHER_CAUSES.items():
        spread(cause, LUMBUNG_CAUSES[cause], free[LUMBUNG])
        for place, part in zip(places, share(copies, [0.6 + 0.8 * chance() for _ in places])):
            spread(cause, part, free[affected[place]])
    spread('late', 20, scramble((label for label in stock.owned if stock.labels[label][0] != 421 and stock.accepted[label] >= 16), chance))
    return causes


def crisis_sales(stock, causes, kopi, chance):
    """Eksemplar rusak, contoh baca, dan terjual setiap label."""
    involved = {label for found in causes.values() for label in found}
    # Lumbung Huruf tidak punya buku rusak, karena laporannya hanya membayar yang terjual
    shelf = [label for label in scramble(stock.others, chance) if label not in involved and stock.accepted[label] >= 12]
    damaged = dict(zip(shelf, [1, 2, 1, 1, 2] * 50))
    samples = dict.fromkeys(shelf[200:1040] + [label for label in stock.lumbung if label not in involved][20:80], 1)

    unsold = {kopi, *shelf[1100:2600], *[label for label in scramble(stock.owned, chance) if label not in involved][:150]}
    sold = {label: causes['late'].get(label, 0) + causes['extra'].get(label, 0) for label in stock.labels}
    for group, total in ((stock.lumbung, 13500), (stock.others, 87750), (stock.owned, 11250)):
        weights = [0 if label in unsold else stock.accepted[label] * (0.05 + chance() ** 1.5) for label in group]
        more = share(total - sum(sold[label] for label in group), weights, [max(0, stock.accepted[label] - sold[label] - 7) for label in group])
        for label, count in zip(group, more):
            sold[label] += count
    return damaged, samples, sold


def crisis_prices(stock, causes, sold, chance):
    """Harga label: dulu kelompok setiap penyebab, lalu sisa Lumbung Huruf, lalu sisanya."""
    labels = stock.labels
    prices = starting_prices(stock.titles, chance)
    copies = copies_per_title(stock.titles, labels, sold)
    settled = set(NAMED)
    for cause in ('late', 'lost', 'extra', 'short'):
        found = causes[cause]
        for group in (stock.lumbung, stock.others, stock.owned):
            count = {labels[label][0]: found[label] for label in group if label in found}
            if cause == 'extra':  # diskon 30% baru habis dibagi Rp500 jika harganya kelipatan Rp5.000
                prices.update({title: prices[title] // 5000 * 5000 for title in count})
            settle(prices, count, count, AVERAGE * sum(count.values()), 5000 if cause == 'extra' else 2500)
            settled.update(count)
    mine = {labels[label][0]: sold[label] for label in stock.lumbung}  # tanpa yang internal
    settle(prices, mine, [title for title in mine if mine[title] and title not in settled],
           AVERAGE * 13500 - sum(prices[title] * mine[title] for title in mine if title in settled))
    settled.update(mine)
    extra_money = sum(prices[labels[label][0]] // 10 * count for label, count in causes['extra'].items())
    settle(prices, copies, scramble((title for title in stock.titles if copies[title] and title not in settled), chance),
           (CRISIS_PAID + extra_money) * 5 // 4 - sum(prices[title] * copies[title] for title in settled))
    return prices


def crisis_deliveries(stock, short, chance):
    """Kiriman, urut tanggal: (tanggal, penerbit, {label: [dikirim, diterima baik]}).

    Satu untuk Stok Internal setiap penerbitnya, lalu dua titipan per penerbit dan enam dari Lumbung Huruf.
    """
    deliveries = []
    accepted, publisher_of = stock.accepted, stock.publisher_of
    internal_days, consigned_days = workdays(date(2105, 5, 4), date(2105, 5, 22)), workdays(date(2105, 5, 25), date(2105, 7, 8))
    for publisher in sorted({publisher_of[label] for label in stock.owned}):
        deliveries.append((internal_days[int(len(internal_days) * chance())], publisher,
                           {label: [accepted[label]] * 2 for label in stock.owned if publisher_of[label] == publisher}))
    twice = set([label for label in scramble([*stock.lumbung, *stock.others], chance) if label not in short and accepted[label] >= 6][:1500])
    consigned = {publisher: [] for publisher in stock.of_publisher}
    for label in scramble([*stock.lumbung, *stock.others], chance):
        consigned[publisher_of[label]].append(label)
    for publisher, pool in consigned.items():
        trips = 6 if publisher == LUMBUNG else 2
        loads = [{} for _ in range(trips)]
        for index, label in enumerate(pool):
            later = accepted[label] // 3 if label in twice else 0
            good = accepted[label] - later
            loads[index % trips][label] = [good + short.get(label, 0), good]
            if later:
                loads[(index + 1) % trips][label] = [later, later]
        deliveries += [(consigned_days[int((trip + chance()) / trips * len(consigned_days))], publisher, load) for trip, load in enumerate(loads)]
    return sorted(deliveries, key=lambda delivery: delivery[:2])


def crisis_payments(chance):
    """Transaksi, urut waktu: (waktu, laptop, jumlah eksemplar, status, offline).

    Yang offline: 36 dari setiap laptop, 108 transaksi dengan 270 eksemplar.
    """
    sizes = [1, 1, 2, 3, 3, 2, 1, 4, 5, 3]  # rata-rata 2,5 eksemplar
    offline_sizes = scramble(sizes * 10 + [1, 2, 3, 4, 2, 3, 1, 4], chance)
    payments = []
    for laptop in OFFLINE:
        payments += [(OFFLINE_FROM + timedelta(seconds=int(14400 * chance())), laptop, offline_sizes.pop(), 'selesai', True) for _ in range(36)]
    online = [(day, size, 'selesai') for day, size in zip([day for day, count in enumerate(DAILY) for _ in range(count - 108 * (day == 9))],
                                                          scramble(sizes * 4489 + [2, 3], chance))]
    online += [(int(10 * chance()), size, 'batal') for size in [1, 2, 3, 2] * 75]
    connected = [laptop for laptop in range(1, 51) if laptop not in OFFLINE]
    for day, size, status in online:
        moment = OPENING + timedelta(days=day, seconds=int(39600 * chance()))
        laptops = connected if moment >= OFFLINE_FROM else range(1, 51)
        payments.append((moment, laptops[int(len(laptops) * chance())], size, status, False))
    return sorted(payments)


def crisis_baskets(stock, causes, sold, kopi, payments, chance):
    """Eksemplar yang diambil transaksi, per jenis transaksi.

    Label berpotongan tambahan hanya terjual dengan potongan itu di dua hari terakhir.
    """
    late, extra = causes['late'], causes['extra']
    later_slots = sum(size for moment, _, size, status, offline in payments if moment >= FIRST_EXTRA and status == 'selesai' and not offline)
    ordinary = scramble((label for label, count in sold.items() if label not in extra for _ in range(count - late.get(label, 0))), chance)
    discounted = [label for label, count in extra.items() for _ in range(count)]
    split = later_slots - len(discounted)
    return {
        'offline': scramble((label for label, count in late.items() for _ in range(count)), chance),
        'later': scramble(discounted + ordinary[:split], chance),
        'earlier': scramble(ordinary[split:] + [label for label in extra for _ in range(sold[label] - extra[label])], chance),
        'batal': [label for label in scramble(stock.labels, chance) if label not in extra and label != kopi][:600],
    }


def crisis_transactions(stock, extra, prices, payments, baskets, chance):
    """Baris transaksi dan penjualan, dengan mengambil isi setiap transaksi dari baskets."""
    sequence, switched_on, payment_rows, lines = {}, dict(OFFLINE), [], {}
    for moment, laptop, size, status, offline in payments:
        sequence[laptop] = sequence.get(laptop, 0) + 1
        number = laptop * 100000 + sequence[laptop]
        if offline:
            switched_on[laptop] += timedelta(seconds=1 + int(2 * chance()))
            received = switched_on[laptop]
        else:
            received = moment + timedelta(seconds=int(2 * chance()) if chance() < 0.95 else 5 + int(70 * chance()))
        cancelled = str(moment + timedelta(seconds=120 + int(1200 * chance()))) if status == 'batal' else None
        payment_rows.append((number, f'K{laptop:02}', str(moment), str(received), 'Tunai' if chance() < 0.45 else 'QRIS', status, cancelled))
        basket = baskets['offline' if offline else status if status == 'batal' else 'later' if moment >= FIRST_EXTRA else 'earlier']
        for _ in range(size):
            label = basket.pop()
            title, origin = stock.labels[label]
            discount = prices[title] * (3 if label in extra and moment >= FIRST_EXTRA else 2) // 10
            # diskon_disetujui memakai nilai awalnya, yaitu sama dengan diskon
            approved = (discount, COMMISSION) if origin == 'titipan' else (None, None)
            lines.setdefault(number, []).append((label, prices[title], discount, *approved))
    sale_rows = []  # nomor baris mengikuti urutan diterima server
    for number, *_ in sorted(payment_rows, key=lambda row: (row[3], row[0])):
        sale_rows += [(len(sale_rows) + index, number, *line) for index, line in enumerate(lines[number], 1)]
    return payment_rows, sale_rows


def crisis_totals(stock, payment_rows, sale_rows):
    """Dua jumlah dari transaksi selesai.

    known: {label: [terjual, hak penerbit]} dari yang sudah diterima server saat laporan dibuat.
    drawer: {(tanggal, kasir): [tunai, qris]} dari semuanya.
    """
    known, drawer = {label: [0, 0] for label in stock.labels}, {}
    finished = {number: received < str(REPORTED) for number, _, _, received, _, status, _ in payment_rows if status == 'selesai'}
    cashier_day = {number: (moment[:10], cashier, method == 'QRIS') for number, cashier, moment, _, method, _, _ in payment_rows}
    for _, number, label, price, discount, approved, commission in sale_rows:
        if number not in finished:
            continue
        day, cashier, qris = cashier_day[number]
        drawer.setdefault((day, cashier), [0, 0])[qris] += price - discount
        if finished[number] and approved is not None:
            known[label][0] += 1
            known[label][1] += (price - approved) * (100 - commission) // 100
    return known, drawer


def crisis_report_details(stock, prices, counted, known):
    """Isi laporan setiap penerbit: {penerbit: [baris laporan_rinci tanpa nomor laporannya]}."""
    details = {publisher: [] for publisher in stock.of_publisher}
    for label in sorted([*stock.lumbung, *stock.others]):
        good, broken, sample = counted[label]
        copies_sold, rights = known[label]
        rights += broken * (prices[stock.labels[label][0]] * 4 // 5) * (100 - COMMISSION) // 100
        unexplained = stock.accepted[label] - copies_sold - broken - sample - good
        details[stock.publisher_of[label]].append((label, copies_sold, broken, sample, good, unexplained, rights))
    return details


def crisis_reports(order, silent, names, details, chance):
    """Baris laporan dan laporan_riwayat, dengan nomor laporan menurut order. Penerbit di silent tidak menjawab sampai 14 hari."""
    answer_days = workdays(date(2105, 7, 27), date(2105, 8, 7))
    report_rows, history = [], []
    for number, publisher in enumerate(order, 1):
        made = REPORTED + timedelta(minutes=3 * number)
        sent = made + timedelta(minutes=60 + int(60 * chance()))
        answered = datetime(2105, 8, 7, 10, 20) if publisher == LUMBUNG else datetime(2105, 8, 10) if publisher in silent else \
            datetime.combine(answer_days[int(len(answer_days) * chance())], datetime.min.time()) + timedelta(minutes=540 + int(420 * chance()))
        paid = answered.replace(hour=14, minute=0) + timedelta(days=3)
        while paid.weekday() > 4:
            paid += timedelta(days=1)
        status = 'disanggah' if publisher == LUMBUNG else 'dibayar' if paid < datetime(2105, 8, 10) else 'disetujui'
        money = f'{sum(line[-1] for line in details[publisher]):,}'.replace(',', '.')
        history += [(number, str(made), None, 'draf', 'Yusuf', 'Versi 1'),
                    (number, str(sent), 'draf', 'terkirim', 'Yusuf', f'Diperiksa Wulan, Rp{money}'),
                    (number, str(answered), 'terkirim', 'disanggah' if publisher == LUMBUNG else 'disetujui', 'Sistem' if publisher in silent else names[publisher],
                     'Menurut catatannya 13.590 eksemplar harus dibayar; laporan menulis 13.410' if publisher == LUMBUNG
                     else '14 hari tanpa sanggahan' if publisher in silent else 'Email persetujuan disimpan')]
        if status == 'dibayar':
            history.append((number, str(paid), 'disetujui', 'dibayar', 'Yusuf', 'Bukti transfer disimpan'))
        report_rows.append((number, publisher, 1, status, str(made), str(sent.date()), None if publisher == LUMBUNG else str(answered.date()),
                            str(paid.date()) if status == 'dibayar' else None))
    return report_rows, history


def build_crisis(connection):
    """Delapan tabel stok, lalu laporan, persetujuan diskon, catatan Bu Marlina, dan tutup kas, menurut keadaan 10 Agustus."""
    # Urutan langkahnya menentukan angka acak yang didapat setiap langkah, jadi jangan ditukar.
    chance = random.Random(2105).random  # lihat build_stock
    stock = crisis_stock(chance)
    titles, labels, of_publisher, accepted = stock.titles, stock.labels, stock.of_publisher, stock.accepted
    kopi = next(label for label in stock.lumbung if labels[label][0] == 428)  # harganya bukan kelipatan Rp2.500, jadi tidak pernah terjual
    causes = crisis_causes(stock, chance)
    lost, short = causes['lost'], causes['short']
    damaged, samples, sold = crisis_sales(stock, causes, kopi, chance)
    prices = crisis_prices(stock, causes, sold, chance)
    deliveries = crisis_deliveries(stock, short, chance)
    payments = crisis_payments(chance)
    baskets = crisis_baskets(stock, causes, sold, kopi, payments, chance)
    payment_rows, sale_rows = crisis_transactions(stock, causes['extra'], prices, payments, baskets, chance)

    counted = {label: (accepted[label] - sold[label] - lost.get(label, 0) - damaged.get(label, 0) - samples.get(label, 0),
                       damaged.get(label, 0), samples.get(label, 0)) for label in labels}
    known, drawer = crisis_totals(stock, payment_rows, sale_rows)
    details = crisis_report_details(stock, prices, counted, known)
    publishers = publisher_rows(of_publisher)
    order = scramble(of_publisher, chance)
    silent = set(scramble((publisher for publisher in of_publisher if publisher != LUMBUNG), chance)[:30])
    report_rows, history = crisis_reports(order, silent, {publisher: name for publisher, name, _ in publishers}, details, chance)
    approval_days = workdays(date(2105, 6, 1), date(2105, 6, 19))
    waiting = f'Menunggu data 3 perangkat: laptop {", ".join(map(str, OFFLINE))}'

    connection.executescript(CRISIS_TABLES)
    insert_rows(connection, {
        'penerbit': publishers,
        'judul': title_rows(titles, prices),
        'label': [(label, *pair) for label, pair in labels.items()],
        'kiriman': [(number, publisher, str(day)) for number, (day, publisher, _) in enumerate(deliveries, 1)],
        'kiriman_rinci': [(number, label, *load[label]) for number, (_, _, load) in enumerate(deliveries, 1) for label in sorted(load)],
        'hitung_fisik': [(label, *counts) for label, counts in counted.items()],
        'transaksi': sorted(payment_rows),
        'penjualan': sale_rows,
        'laporan': report_rows,
        'laporan_rinci': [(number, *line) for number, publisher in enumerate(order, 1) for line in details[publisher]],
        'laporan_riwayat': history,
        'persetujuan_diskon': [(publisher, publisher, 20, '2105-07-10', '2105-07-19', str(approval_days[int(len(approval_days) * chance())])) for publisher in of_publisher],
        'catatan_penerbit': [(labels[label][0], accepted[label] + short.get(label, 0), sum(counted[label])) for label in stock.lumbung],
        'tutup_kas': [(cashier, day, *money, waiting if day == '2105-07-19' and int(cashier[1:]) in OFFLINE else None)
                      for (day, cashier), money in sorted(drawer.items())],
    })


# --- Menulis file -----------------------------------------------------------

BUILDERS = {  # file data: pembuat tabelnya
    'rak-keliling/data/03-tabel-dan-sql-dasar.sqlite': build_basic,
    'rak-keliling/data/16-sql-untuk-mencocokkan-stok.sqlite': build_stock,
    'rak-keliling/data/22-menelusuri-selisih-dengan-sql.sqlite': build_crisis,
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
