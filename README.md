# Stereo Camera Measurement

**Nama:** Hafidz Ulum Ramadhani

**NRP:** 5024241014

Program ini memakai video dari stereo camera untuk melakukan rectification,
menghitung disparity dan koordinat 3D, lalu mengukur tinggi subjek serta ukuran
objek. Image processing menggunakan OpenCV dan NumPy. Fungsi stereo yang
dipakai bersama ada di `stereo_common.py`.

## Video yang dipakai

Video kiri dan kanan ada di `video/left/20261206_001902.mp4` dan
`video/right/20261206_001902.mp4`. Keduanya berukuran 640 x 480, 30 fps, dan
berisi 1514 frame (sekitar 50,5 detik).

Ukuran manual untuk pembanding: tinggi orang 169 cm, panjang objek 24 cm, lebar
objek 12 cm, dan tinggi objek 12 cm. Nilai ini sudah menjadi default di program.
Jalankan `measurement.py`, lalu ukur dengan klik dua titik ujung pada video.
Hasil pengukuran dan perbandingannya disimpan ke `result/measurements.csv`.

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

Untuk laporan, catat hasil aktual program dan error-nya terhadap ukuran manual.
Sertakan juga screenshot rectification dan disparity sebagai bukti.

## Video bukti

Video bukti ada di [Google Drive](https://drive.google.com/drive/folders/1FRvcHYmijD0v0VKa7Vh1XJPZtt0pKDnv?usp=drive_link).

## Setup

Jalankan perintah ini dari PowerShell di folder proyek:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Menjalankan program

Jalankan satu program sesuai kebutuhan. Semua program menggunakan pasangan
video kiri dan kanan yang sama.

### 1. Rectification

Menampilkan video kiri dan kanan yang sudah di-rectify dengan garis horizontal.
Klik fitur yang sama di kedua sisi untuk melihat selisih barisnya.

```powershell
.\.venv\Scripts\python.exe rectification.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

### 2. Disparity dan koordinat 3D

Menampilkan heatmap disparity. Klik titik pada gambar kiri untuk melihat
koordinat piksel dan posisi X/Y/Z dalam meter. Hasilnya tampil di jendela dan
terminal.

```powershell
.\.venv\Scripts\python.exe disparity_distance.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

### 3. Measurement

Pilih jenis ukuran dengan tombol `h` (tinggi orang), `l` (panjang objek), `w`
(lebar objek), atau `o` (tinggi objek), lalu klik dua titik ujungnya. Hasil
ditampilkan dalam sentimeter dan disimpan ke `result/measurements.csv` saat
program ditutup.

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

Default ukuran manualnya adalah 169 cm untuk tinggi orang, 24 cm untuk panjang
objek, dan 12 cm untuk lebar maupun tinggi objek. Nilainya bisa diganti dengan
argumen `--person-height-cm`, `--object-length-cm`, `--object-width-cm`, dan
`--object-height-cm`.

## Catatan

Video kiri dan kanan harus tersinkron, punya resolusi yang sama, dan sesuai
dengan ukuran kalibrasi 640 x 480. Video akan diputar lagi dari awal setelah
mencapai frame terakhir.

Untuk mengganti nilai manual, tambahkan argumen yang sesuai. Contoh:

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4" --person-height-cm 170
```

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
