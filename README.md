# Pengukuran Stereo

**Nama:** Hafidz Ulum Ramadhani

**NRP:** 5024241014

Proyek ini menggunakan video stereo untuk melakukan rectifikasi, menghitung
disparity dan koordinat 3D titik yang dipilih, serta mengukur dimensi subjek
dan objek. Pengolahan citra menggunakan OpenCV dan NumPy. Kode geometri stereo
bersama terdapat di `stereo_common.py`.

## Video dan evaluasi

Pasangan video kiri dan kanan yang digunakan tersedia di
`video/left/20261206_001902.mp4` dan `video/right/20261206_001902.mp4`.
Keduanya berukuran 640 x 480, memiliki 30 fps, dan berisi 1514 frame (sekitar
50,5 detik).

Referensi pengukuran manual yang digunakan sebagai nilai bawaan program adalah
tinggi subjek 169 cm serta dimensi objek: panjang 24 cm, lebar 12 cm, dan tinggi
12 cm. Jalankan program pengukuran untuk membuat `result/measurements.csv`.
Nilai hasil program harus berasal dari pengukuran interaktif yang sebenarnya,
bukan perkiraan dari video:

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

Dalam laporan, catat hasil pengukuran program dan selisihnya terhadap ukuran
manual untuk tinggi subjek dan ketiga dimensi objek. Sertakan juga bukti
tampilan rectifikasi yang menunjukkan keselarasan baris serta tampilan
disparity.

## Video bukti

Video bukti proyek tersedia di [Google Drive](https://drive.google.com/drive/folders/1FRvcHYmijD0v0VKa7Vh1XJPZtt0pKDnv?usp=drive_link).

## Instalasi

Jalankan perintah berikut dari PowerShell di folder proyek untuk membuat
virtual environment dan memasang dependensi:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Tiga keluaran program

Semua perintah menggunakan pasangan video kiri dan kanan yang tersinkron serta
kalibrasi yang sama. Jalankan setiap program secara terpisah.

### 1. Rectifikasi

Menampilkan frame kiri dan kanan yang sudah diretifikasi, dilengkapi garis
panduan horizontal. Klik fitur visual yang sama pada kedua tampilan untuk
menampilkan selisih barisnya. Label pada layar menunjukkan tampilan kamera kiri
dan kanan, selisih baris, serta kontrol program.

```powershell
.\.venv\Scripts\python.exe rectification.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

### 2. Disparity dan koordinat 3D

Menampilkan heatmap stereo. Klik titik pada gambar kiri yang sudah diretifikasi
untuk melihat koordinat piksel dan koordinat X/Y/Z dalam meter, baik pada layar
maupun di terminal.

```powershell
.\.venv\Scripts\python.exe disparity_distance.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

### 3. Pengukuran

Tekan `h`, `l`, `w`, atau `o`, lalu klik dua titik ujung dimensi yang ingin
diukur: tinggi subjek, panjang objek, lebar objek, atau tinggi objek. Hasil
ditampilkan dalam sentimeter dan disimpan ke `result/measurements.csv` ketika
program keluar. Label di layar menunjukkan jenis pengukuran aktif, status
pemilihan titik, dan hasil terbaru.

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

Nilai referensi bawaan adalah 169 cm untuk tinggi subjek, 24 cm untuk panjang
objek, serta masing-masing 12 cm untuk lebar dan tinggi objek. Gunakan argumen
`--person-height-cm`, `--object-length-cm`, `--object-width-cm`, atau
`--object-height-cm` untuk mengganti nilai referensi.

## Ketentuan video masukan

Kedua video harus tersinkron, memiliki dimensi yang sama, dan sesuai dengan
ukuran citra kalibrasi 640 x 480. Setelah mencapai akhir, video akan diputar
kembali dari awal.

### Perbandingan dengan pengukuran fisik

Ukur tinggi subjek dan ketiga dimensi objek secara manual. Program menggunakan
nilai referensi yang tercantum di atas secara bawaan. Untuk menggunakan nilai
lain, berikan nilai aktual dalam sentimeter melalui argumen program. Contoh:

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4" --person-height-cm 170
```

Argumen pengganti lainnya adalah `--object-length-cm`, `--object-width-cm`,
dan `--object-height-cm`. Gunakan hasil pengukuran fisik sebagai nilai acuan
evaluasi. CSV menyimpan hasil pengukuran program beserta perbandingannya dengan
nilai manual.

## Menjalankan tes

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
