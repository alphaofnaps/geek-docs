#!/usr/bin/env python3
"""Membuat arsip unduhan untuk setiap folder Praktik: KURSUS/practice/NN-nama/ menjadi NN-nama.tar.gz di sebelahnya.

    python3 tools/pack.py

Tanpa library tambahan. Folder yang sama selalu menghasilkan isi arsip yang sama.
"""
import argparse
import gzip
import io
import sys
import tarfile
import zlib
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
FILE_TIME = 1767225600  # 2026-01-01 UTC; tar memperingatkan waktu 1970 dan waktu yang belum tiba


class PackedFile(NamedTuple):
    name: str
    mode: int
    content: bytes


def is_published(path):
    """Berkas yang ikut terbit; .DS_Store dibuat macOS sendiri."""
    return path.is_file() and path.name != '.DS_Store'


def folder_files(folder):
    """Isi yang seharusnya ada di arsip sebuah folder Praktik."""
    return [PackedFile(f'{folder.name}/{path.relative_to(folder).as_posix()}',
                       0o755 if path.stat().st_mode & 0o100 else 0o644, path.read_bytes())
            for path in sorted(folder.rglob('*')) if is_published(path)]


def open_archive(data):
    """Isi arsip sebagai pasangan (keterangan, isi berkas). ValueError jika arsipnya rusak."""
    try:
        with tarfile.open(fileobj=io.BytesIO(gzip.decompress(data)), mode='r:') as archive:
            return [(member, archive.extractfile(member).read() if member.isreg() else b'') for member in archive]
    except (OSError, EOFError, zlib.error, tarfile.TarError) as e:
        raise ValueError(e) from e


def archive_files(members):
    return [PackedFile(member.name, member.mode, content) for member, content in members]


def build_archive(files):
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', fileobj=buffer, mode='wb', mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode='w', format=tarfile.USTAR_FORMAT) as archive:
            for file in files:
                member = tarfile.TarInfo(file.name)
                member.size, member.mode, member.mtime = len(file.content), file.mode, FILE_TIME
                archive.addfile(member, io.BytesIO(file.content))
    return buffer.getvalue()


def is_current(path, files):
    try:
        return path.exists() and archive_files(open_archive(path.read_bytes())) == files
    except ValueError:
        return False


def main():
    parser = argparse.ArgumentParser(description='Membuat arsip unduhan untuk setiap folder Praktik.')
    parser.add_argument('site', metavar='situs', nargs='?', type=Path, default=ROOT / 'docs')
    for folder in sorted(parser.parse_args().site.glob('*/practice/*/')):
        files = folder_files(folder)
        if folder.is_dir() and files:
            path = folder.with_name(folder.name + '.tar.gz')
            # Hasil kompresi berbeda antarversi Python, jadi arsip yang isinya sudah sama tidak ditulis ulang.
            current = is_current(path, files)
            if not current:
                path.write_bytes(build_archive(files))
            print(f'{path.name}: {len(files)} berkas, {"sudah sesuai" if current else "ditulis ulang"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
