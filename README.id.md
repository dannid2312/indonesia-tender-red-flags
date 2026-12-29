# Tanda bahaya (red flags) dalam tender pemerintah Indonesia

[Read in English](README.md)

Alat ini memeriksa **1,08 juta kontrak pemerintah Indonesia (2014 sampai 2024)** dengan lima tanda bahaya dan menjelaskan
alasan setiap kontrak ditandai, supaya pemeriksa tahu harus mulai dari mana.

**[Buka aplikasi](https://indonesia-tender-red-flags-unxst634zxhbv6qdpylgbu.streamlit.app/)** (dalam bahasa Inggris)

> Tanda bahaya adalah alasan untuk bertanya, bukan bukti pelanggaran. Nama penyedia disamarkan di aplikasi dan datanya.

## Temuan utama

Angka berikut memakai data yang dikumpulkan pada 3 Agustus 2026.

- **Sekitar 1 dari 100 kontrak punya dua tanda atau lebih.** Dari 1,08 juta kontrak, tersisa 10.919 untuk diperiksa.
- **13% kontrak bernilai 99,5% atau lebih dari harga perkiraan pemerintah.**
- **Kebiasaan bertahan lama.** Satuan kerja dengan harga tidak biasa pada 2014 sampai 2018 cenderung mengalaminya lagi sejak
  2019 (korelasi 0,54 sampai 0,59, sedangkan tanda acak 0,00).
- **Dominasi satu penyedia jarang, tetapi berulang.** Dari 19 satuan kerja yang mengalaminya sampai 2018, 10 mengalaminya lagi.
  Pada satuan kerja lain hanya 1%.

## Lima tanda bahaya

| Tanda | Aturan | Kontrak |
|---|---|---|
| Harga hampir sama dengan perkiraan | Minimal 99,5% dari harga perkiraan | 13,1% |
| Harga jauh di bawah perkiraan | Kurang dari 80% dari harga perkiraan | 6,7% |
| Banyak kontrak ke satu penyedia sekaligus | Minimal 4 dari satu satuan kerja dalam 14 hari | 2,3% |
| Pemenang ditetapkan sangat cepat | 2% tercepat untuk jenis pengadaan dan tahun yang sama | 1,2% |
| Satu penyedia mendominasi | Lebih dari separuh belanja tahunan satuan kerja, dan minimal 4 dari 8 kontrak atau lebih | 0,1% |

## Menjalankan aplikasi

```bash
pip install -r requirements.txt
python run.py
```

Perintah ini memeriksa data baru, memperbarui hasil jika ada, lalu membuka aplikasi.

## Keterbatasan

- Data tahun terbaru belum lengkap. Sekitar 10% tender tahun 2020 dan 45% tender tahun 2021 sampai 2023 tidak mencantumkan
  pemenang. Kontrak tahun 2024 hanya sekitar 2.500.
- Data tidak memuat jumlah peserta tender, metode pemilihan, atau kejadian setelah kontrak diberikan.
- Pengadaan langsung dan e-katalog tidak termasuk.
- Sumber data tidak menjelaskan kolom harga perkiraan dengan jelas. Harga pemenang hampir tidak pernah melebihinya, sesuai
  dengan sifat HPS.

## Sumber data dan konflik kepentingan

Data berasal dari [Indonesia Corruption Watch melalui OCP Data
Registry](https://data.open-contracting.org/en/publication/101) dengan [lisensi
ODbL](https://opendatacommons.org/licenses/odbl/1-0/). Berkas di `app_data/` diolah dari data tersebut dan dibagikan dengan
lisensi yang sama.

Kontrak yang dimenangkan perorangan tidak disertakan. Begitu juga 334 kontrak dari Komisi Pemberantasan Korupsi (KPK), karena
saya bekerja di sana dan sedang tugas belajar. Ini proyek pribadi, hanya memakai data publik, dan tidak mewakili KPK.
