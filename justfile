# Tampilkan semua perintah
default:
    @just --list

# Jalankan situs di http://localhost:8000 (port lain: just jalan 9000)
jalan port="8000":
    python3 -m http.server {{port}} --bind 127.0.0.1 -d docs

# Buka situs di browser macOS; jalankan `just jalan` lebih dulu
buka port="8000":
    open http://localhost:{{port}}

# Periksa seluruh situs
periksa:
    python3 alat/periksa.py

# Uji pemeriksanya
uji:
    python3 -m unittest discover -s alat/uji

# Periksa situs dan uji pemeriksanya, sebelum commit
cek: periksa uji
