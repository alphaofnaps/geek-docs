#!/usr/bin/env python3
"""Membuat file data SQLite untuk pelajaran SQL: KURSUS/data/NN-nama.sqlite.

    python3 tools/data.py

Tanpa library tambahan. Isi tabelnya selalu sama. File tidak ditulis jika isinya
berbeda dari "data" milik pelajarannya di tools/syllabus.json.
"""
import argparse
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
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


# --- Menulis file -----------------------------------------------------------

BUILDERS = {  # file data: pembuat tabelnya
    'rak-keliling/data/03-tabel-dan-sql-dasar.sqlite': build_basic,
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
