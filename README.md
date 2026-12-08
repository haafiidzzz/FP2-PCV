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
objek 18 cm, dan tinggi objek 12 cm. Nilai ini sudah menjadi default di program.
Jalankan `measurement.py`, lalu ukur dengan klik dua titik ujung pada video.
Hasil pengukuran dan perbandingannya disimpan ke `result/measurements.csv`.

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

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
objek, 18 cm untuk lebar, dan 12 cm untuk tinggi objek. Nilainya bisa diganti
dengan argumen `--person-height-cm`, `--object-length-cm`, `--object-width-cm`,
dan `--object-height-cm`.

## Hasil dan evaluasi

Angka di bawah diambil dari hasil yang terlihat pada screenshot. Error absolut
dihitung dari selisih hasil program dan ukuran manual; error relatif dihitung
dari error absolut dibagi ukuran manual.

| Pengukuran | Manual (cm) | Program (cm) | Error (cm) | Error relatif | Bukti |
|---|---:|---:|---:|---:|---|
| Tinggi orang | 169 | 283,19 | 114,19 | 67,6% | Screenshot 702 (terminal) |
| Panjang objek | 24 | 24,19 | 0,19 | 0,8% | Screenshot 705 |
| Lebar objek | 18 | 25,43 | 7,43 | 41,3% | Screenshot 703 |
| Tinggi objek, percobaan 1 | 12 | 20,68 | 8,68 | 72,3% | Screenshot 704 |
| Tinggi objek, percobaan 2 | 12 | 16,98 | 4,98 | 41,5% | Screenshot 702 |

### Rectification

Screenshot menunjukkan selisih baris titik yang dipilih sebesar 0 piksel dan
-4 piksel.

![Rectification dengan selisih baris 0 piksel](assets/Screenshot%20%28700%29.png)

![Rectification dengan selisih baris -4 piksel](assets/Screenshot%20%28701%29.png)

### Disparity dan koordinat 3D

Contoh titik yang dipilih pada dua frame berbeda:

- Screenshot 698, piksel (484, 368): X = 0,249 m, Y = 0,085 m, Z = 0,383 m.
- Screenshot 699, piksel (352, 297): X = 0,666 m, Y = 0,095 m, Z = 2,081 m.

![Disparity dan koordinat titik pada piksel 484, 368](assets/Screenshot%20%28698%29.png)

![Disparity dan koordinat titik pada piksel 352, 297](assets/Screenshot%20%28699%29.png)

### Measurement

Panjang objek paling dekat dengan ukuran manual pada hasil yang dikirim, dengan
error 0,19 cm. Hasil lebar dan tinggi objek masih memiliki error lebih besar.
Tinggi objek juga menghasilkan dua nilai berbeda pada dua percobaan, jadi
keduanya dicatat terpisah dan tidak dirata-ratakan. Hasil tinggi orang pada
screenshot jauh dari ukuran manual, sehingga sebaiknya pengukuran ini diulang
dengan titik ujung yang terlihat jelas.

![Hasil pengukuran tinggi objek dan hasil tinggi orang di terminal](assets/Screenshot%20%28702%29.png)

![Hasil pengukuran lebar objek](assets/Screenshot%20%28703%29.png)

![Percobaan pertama pengukuran tinggi objek](assets/Screenshot%20%28704%29.png)

![Hasil pengukuran panjang objek](assets/Screenshot%20%28705%29.png)

### Screenshot yang masih perlu

- Screenshot mode **Subject height** yang menampilkan seluruh tubuh, kedua
  titik ujung, dan hasil ukur pada jendela program. Screenshot 702 hanya
  memperlihatkan hasil tinggi orang di terminal, sementara jendela program
  sedang menampilkan pengukuran tinggi objek.
- Screenshot disparity dengan titik yang jelas dipilih pada orang dan objek
  secara terpisah. Screenshot 698 dan 699 menunjukkan koordinat titik, tetapi
  belum jelas membuktikan jarak untuk kedua target tersebut.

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
