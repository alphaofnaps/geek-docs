default_port := "8000"

# Tampilkan semua perintah
default:
    @just --list

# Jalankan situs di komputer ini (port lain: just serve 9000)
serve port=default_port:
    python3 -m http.server {{port}} --bind 127.0.0.1 -d docs

# Buka situs di browser macOS; jalankan `just serve` lebih dulu
open port=default_port:
    open http://localhost:{{port}}

# Periksa seluruh situs
check:
    python3 tools/check.py

# Buat ulang arsip unduhan Praktik setelah isi folder practice/ sebuah kursus berubah
pack:
    python3 tools/pack.py

# Buat ulang file data pelajaran SQL setelah tools/data.py berubah
data:
    python3 tools/data.py

# Uji pemeriksa situs
test:
    python3 -m unittest discover -s tools/tests

# Jalankan check dan test, sebelum commit
verify: check test
