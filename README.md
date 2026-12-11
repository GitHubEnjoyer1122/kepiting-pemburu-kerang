# Kepiting Pemburu Kerang - Simulasi Pathfinding (A\* vs BFS vs DFS)

Simulasi visual interaktif berbasis Python dan Pygame yang membandingkan performa algoritma pencarian jalur **A\***, **Breadth-First Search (BFS)**, dan **Depth-First Search (DFS)** pada peta *grid* 2D berukuran 32x20. Tiga agen kepiting berlomba dari titik awal yang sama menuju satu kerang dengan membandingkan efisiensi pencarian dan kualitas rute secara *real-time*.

## Fitur Utama

* **Kompetisi 3 Algoritma Sekaligus:** Kepiting Merah (**A\*** dengan heuristik Oktil), Kepiting Biru (**BFS**), dan Kepiting Kuning (**DFS**) berlomba dari titik awal yang sama menuju satu kerang.
* **Visualisasi Pencarian Langkah-demi-Langkah:** Menampilkan kotak yang sudah diperiksa (*closed set*), kandidat berikutnya (*frontier*), serta rute pencarian aktif secara *real-time*.
* **Pemindai Fisik (`PHYSICAL_SCAN = True`):** Pemindai A\* dan BFS berjalan melewati sel kosong pada pohon pencarian (*search tree*) tanpa menembus rintangan, sedangkan DFS melakukan *backtracking* (mundur) selangkah demi selangkah saat menemui jalan buntu.
* **Gerakan 8 Arah & Anti *Corner-Cutting*:** Mendukung pergerakan lurus (biaya `1.0`) dan diagonal $45^\circ$ (biaya $\sqrt{2} \approx 1.414$) tanpa memotong sudut rintangan.
* **3 Variasi Peta:**
  1. **Teluk Lapang:** Dasar laut terbuka dengan rintangan tersebar.
  2. **Lorong Batu:** Dinding padat dengan banyak jalan buntu.
  3. **Atol:** Empat cincin karang dengan satu celah di setiap cincin.
* **Pengaturan Tingkat Kesulitan & Percobaan:** *Slider* kedalaman (*depth*) untuk menentukan jarak terpendek antara titik awal dan kerang secara presisi, serta pilihan jumlah percobaan (`1`, `5`, `10`, atau `25` kali).
* **Mode Analisis Otomatis (`F` / `G`):** Menghitung dan merangkum statistik $N$ percobaan secara *real-time* maupun tanpa animasi. Ronde yang sedang atau sudah ditonton ikut dihitung *real-time*, sementara sisanya dilengkapi otomatis tanpa animasi.

## Algoritma yang Dibandingkan

| Agen | Algoritma | Struktur Data | Karakteristik Utama |
| :--- | :--- | :--- | :--- |
| **Merah (A)** | **A\*** | *Min-Heap* (`heapq`) | Menggunakan $f(n) = g(n) + h(n)$ dengan heuristik **Oktil** (8 arah). Menjamin rute optimal dengan ekspansi *node* paling sedikit. |
| **Biru (B)** | **BFS** | *Queue* (`deque`) | Menyebar merata per lapisan (FIFO). Optimal untuk jumlah kotak (*unweighted*), tetapi tidak memperhitungkan bobot desimal $\sqrt{2}$. |
| **Kuning (D)** | **DFS** | *Stack* (`list`) | Menyelam ke satu cabang hingga buntu lalu mundur (*backtracking*). Hemat memori, namun rute sering memutar jauh. |

## Struktur Folder

Disarankan untuk merapikan nama file utama menjadi `kerang_astar.py` di dalam *repository*:

```text
kepiting-pemburu-kerang/
├── kerang_astar.py      # Kode utama simulasi, algoritma, UI, dan analisis
├── requirements.txt     # Daftar library yang dibutuhkan (pygame)
└── README.md            # Dokumentasi proyek
```

*(Opsional: buat file `requirements.txt` berisi satu baris `pygame` agar instalasi lebih praktis).*

## Prasyarat & Instalasi

Pastikan komputer Anda sudah terinstal **Python 3.8+** dan `pip`.

1. **Clone repository ini:**
   ```bash
   git clone https://github.com/username-anda/kepiting-pemburu-kerang.git
   cd kepiting-pemburu-kerang
   ```

2. **Instal library `pygame`:**
   ```bash
   pip install pygame
   ```
   *(Atau jika menggunakan file `requirements.txt`)*:
   ```bash
   pip install -r requirements.txt
   ```

## Cara Menjalankan Program

Jalankan perintah berikut di terminal/CMD dari dalam folder proyek:

```bash
python kerang_astar.py
```

*(Sesuaikan nama file jika Anda menyimpannya dengan nama lain).*

## Kontrol Permainan

### Di Menu Utama
* **Klik Peta / Slider / Dropdown:** Memilih peta, mengatur kedalaman, dan menentukan jumlah percobaan.
* **`H`:** Membuka atau menutup panduan tombol.
* **`ESC`:** Keluar dari aplikasi.

### Saat Bermain
* **`SPASI`:** Memulai ronde atau *pause* / lanjutkan simulasi.
* **`SHIFT`:** Mengaktifkan atau mematikan percepatan animasi (`x10`).
* **`1`, `2`, `3`, atau `TAB`:** Fokus menampilkan *overlay* satu kepiting saja (tekan lagi untuk menampilkan semua).
* **`F` atau `G`:** Membuka layar hasil analisis $N$ percobaan secara *real-time*.
* **`H`:** Menampilkan atau menutup bantuan di dalam game.
* **`ESC`:** Kembali ke menu utama.

### Di Layar Hasil Analisis
* **Panah Atas/Bawah atau Roda Mouse:** Menggulir tabel hasil per percobaan.
* **`R`:** Menghitung ulang percobaan analisis.
* **`ESC` (atau `F` / `G` pada mode *live*):** Kembali ke layar sebelumnya.

## Metrik Evaluasi

* **Node:** Jumlah sel yang diperiksa hingga kerang ditemukan.
* **Total Langkah:** Jumlah langkah perpindahan dari titik awal ke kerang pada jalur akhir.
* **Biaya:** Total bobot jarak jalur akhir (lurus = `1.0`, diagonal = $\sqrt{2}$).
* **Optimal:** Menunjukkan apakah rute yang ditemukan memiliki biaya termurah.
* **CPU (ms):** Waktu komputasi murni prosesor saat memindai rute di memori (tanpa animasi).
* **Tiba (dtk):** Total waktu simulasi di layar dari awal pencarian hingga kepiting menyentuh kerang.
* **Menang:** Jumlah ronde yang dimenangkan oleh masing-masing algoritma.