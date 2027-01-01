// Dipakai halaman di alamat lama. Bagian yang dituju, misalnya #k-ttl, ikut terbawa ke alamat baru.
location.replace(document.querySelector('link[rel=canonical]').href + location.hash);
