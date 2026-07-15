# 🛡️ MQTT Broker Performance & DoS Attack Simulation

> **Simulasi dan Monitoring Kinerja MQTT Broker terhadap Serangan Denial of Service (TCP SYN Flood) pada Lingkungan IoT**

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](#)
[![MQTT](https://img.shields.io/badge/Protocol-MQTT%20v3.1.1-660066)](#)
[![License](https://img.shields.io/badge/License-Academic%20Research-blue)](#)
[![Platform](https://img.shields.io/badge/Platform-Ubuntu%2022.04%20LTS-E95420?logo=ubuntu&logoColor=white)](#)

---

## 📋 Daftar Isi

- [Deskripsi Proyek](#-deskripsi-proyek)
- [Topologi Jaringan](#-topologi-jaringan)
- [Arsitektur Sistem](#-arsitektur-sistem)
- [MQTT Broker yang Diuji](#-mqtt-broker-yang-diuji)
- [Struktur Proyek](#-struktur-proyek)
- [Prasyarat](#-prasyarat)
- [Instalasi](#-instalasi)
- [Konfigurasi Parameter Pengujian](#-konfigurasi-parameter-pengujian)
- [Cara Penggunaan](#-cara-penggunaan)
  - [Skenario 1 — Pengujian Baseline (Tanpa Serangan)](#skenario-1--pengujian-baseline-tanpa-serangan)
  - [Skenario 2 — Pengujian dengan Serangan DoS](#skenario-2--pengujian-dengan-serangan-dos)
- [Metrik Evaluasi](#-metrik-evaluasi)
- [Output dan Hasil](#-output-dan-hasil)
- [Metode Analisis Data](#-metode-analisis-data)
- [Teknologi yang Digunakan](#-teknologi-yang-digunakan)
- [Penulis](#-penulis)

---

## 📖 Deskripsi Proyek

Program simulasi ini merupakan bagian dari penelitian skripsi yang bertujuan untuk **menganalisis kinerja empat MQTT broker** — Mosquitto, VerneMQ, Moquette, dan Vert.x MQTT — dalam dua kondisi pengujian:

1. **Kondisi Baseline** — Kinerja broker dalam keadaan normal tanpa gangguan
2. **Kondisi Serangan DoS** — Kinerja broker saat menerima serangan **TCP SYN Flood**

Penelitian menggunakan pendekatan **eksperimental kuantitatif** dengan lingkungan pengujian virtual yang terisolasi dan terkontrol menggunakan VMware Workstation. Seluruh VM dihubungkan melalui **Host-Only Network** pada subnet `192.168.43.0/24` sehingga trafik MQTT maupun trafik serangan berlangsung secara terisolasi dari jaringan eksternal.

### 🎯 Tujuan Penelitian

- Mengukur dampak serangan TCP SYN Flood terhadap kinerja masing-masing broker
- Membandingkan kinerja keempat broker secara lintas kondisi dan lintas metrik
- Menentukan broker MQTT yang paling optimal sebagai rekomendasi untuk sistem IoT

---

## 🌐 Topologi Jaringan

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Host-Only Network (192.168.43.0/24)              │
│                                                                     │
│  ┌──────────────────┐    ┌──────────────────┐    ┌───────────────┐  │
│  │    Client 1       │    │    Client 2       │    │   Client 3    │  │
│  │  (MQTT Broker)    │    │ (Publisher/Sub/   │    │  (Attacker)   │  │
│  │  192.168.43.128   │    │   Monitoring)     │    │ 192.168.43.130│  │
│  │                   │    │  192.168.43.129   │    │               │  │
│  │ • Mosquitto :1883 │◄───┤                   │    │ hping3        │  │
│  │ • Moquette  :1884 │    │ • main.py         │    │ --flood       │  │
│  │ • Vert.x    :1885 │    │ • broker_monitor  │    │ TCP SYN Flood │  │
│  │ • VerneMQ   :1886 │◄───┤ • tcpdump         │    │               │  │
│  │                   │◄───┼───────────────────┼────┤ ──► SYN ──►   │  │
│  └──────────────────┘    └──────────────────┘    └───────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

| Node | IP Address | Peran |
|------|-----------|-------|
| **Client 1** — Server Broker | `192.168.43.128` | Menjalankan MQTT broker (satu broker aktif per sesi). Target serangan DoS. |
| **Client 2** — Publisher/Subscriber/Monitor | `192.168.43.129` | Mengirim & menerima pesan MQTT, memantau CPU broker, menangkap paket jaringan. |
| **Client 3** — Attacker | `192.168.43.130` | Meluncurkan serangan TCP SYN Flood menggunakan `hping3 --flood`. |

---

## 🏗️ Arsitektur Sistem

```
Client 2 (192.168.43.129)                 Client 1 (192.168.43.128)
┌───────────────────────────┐             ┌────────────────────────┐
│                           │             │                        │
│  ┌─────────────────────┐  │   MQTT      │  ┌──────────────────┐  │
│  │     main.py          │──┼──Publish──►│  │   MQTT Broker     │  │
│  │  (Publisher/Sub)     │◄─┼──Subscribe──┤  │  (Mosquitto /     │  │
│  │  • QoS 0, 1, 2      │  │             │  │   VerneMQ /       │  │
│  │  • Message Rate      │  │             │  │   Moquette /      │  │
│  │  • Latency Tracking  │  │             │  │   Vert.x MQTT)    │  │
│  └─────────────────────┘  │             │  └──────────────────┘  │
│                           │             │           ▲             │
│  ┌─────────────────────┐  │   SSH       │           │             │
│  │  broker_monitor.py   │──┼───────────►│   CPU Monitoring       │
│  │  • CPU Usage         │  │             │   via psutil/PID       │
│  │  • Memory Usage      │  │             │                        │
│  │  • Network I/O       │  │             └────────────────────────┘
│  └─────────────────────┘  │
│                           │             Client 3 (192.168.43.130)
│  ┌─────────────────────┐  │             ┌────────────────────────┐
│  │     tcpdump          │  │             │  sudo hping3 -S        │
│  │  • Packet Capture    │  │             │    --flood -V          │
│  │  • .pcap → Wireshark │  │             │    -p [PORT] -d 100    │
│  └─────────────────────┘  │             │    192.168.43.128       │
└───────────────────────────┘             └────────────────────────┘
```

---

## 🖥️ MQTT Broker yang Diuji

| No | Broker | Port | Bahasa | Arsitektur |
|----|--------|------|--------|------------|
| 1 | **Mosquitto** | 1883 | C | Single-threaded, lightweight |
| 2 | **Moquette** | 1884 | Java | Embeddable, Netty-based |
| 3 | **Vert.x MQTT** | 1885 | Java | Event-driven, reactive (Vert.x) |
| 4 | **VerneMQ** | 1886 | Erlang | Distributed, clusterable |

---

## 📁 Struktur Proyek

```
Program_Simulation/
│
├── 📄 README.md                              # Dokumentasi proyek
├── 📄 BAB 3 Metodologi Penelitian.docx       # Dokumen metodologi penelitian
│
├── 📂 Client 1 - Server - Broker Monitoring/
│   └── 📄 broker_monitor.py                  # Script monitoring CPU, Memory, Network broker
│
└── 📂 Client 2 - MQTT Simulation/
    ├── 📄 main.py                            # Entry point — menjalankan pengujian MQTT
    ├── 📄 config.py                          # Konfigurasi parameter MQTT, QoS, dan skenario
    ├── 📄 mqtt_performance_tester.py         # Core engine — pengujian performa MQTT
    ├── 📄 performance_monitor.py             # Modul monitoring CPU, Memory, Network (psutil)
    ├── 📄 real_time_plotter.py               # Visualisasi real-time & export CSV/grafik
    ├── 📄 test_results.py                    # Analisis hasil: QoS compliance, packet loss, latency
    └── 📄 requirements.txt                   # Daftar dependensi Python
```

### Penjelasan Modul

| File | Deskripsi |
|------|-----------|
| `broker_monitor.py` | Dijalankan di **Client 1 (Server)**. Memantau penggunaan CPU, Memory, dan Network I/O dari proses broker berdasarkan PID. Menghasilkan CSV dan grafik real-time (CPU, Memory, Network). |
| `main.py` | Dijalankan di **Client 2**. Entry point interaktif untuk menjalankan pengujian. Mendukung mode interaktif, command-line arguments, pemilihan skenario, dan perbandingan QoS. |
| `config.py` | Menyimpan seluruh konfigurasi: alamat broker, port, parameter pengujian, threshold QoS, skenario test (light/normal/heavy/stress), dan konfigurasi plot. |
| `mqtt_performance_tester.py` | Core testing engine. Mengelola koneksi MQTT, publish/subscribe messages, tracking latency per-message, deteksi duplikasi & out-of-order, perhitungan packet loss real-time, dan network bytes tracking. |
| `performance_monitor.py` | Modul monitoring sistem menggunakan `psutil`. Mengumpulkan metrik CPU, Memory, dan Network I/O secara periodik dalam thread terpisah. |
| `real_time_plotter.py` | Menampilkan 6 grafik real-time (CPU, Memory, Throughput, Packet Loss Rate, Latency, Performance Summary). Export data ke CSV dengan kolom yang diperluas. |
| `test_results.py` | Memproses hasil pengujian: perhitungan latency (avg, min, max, P50, P95, P99, jitter), QoS quality score, compliance check, dan generate laporan detail (TXT + JSON). |

---

## ⚙️ Prasyarat

### Perangkat Keras (Virtualisasi)
- **Host Machine**: Minimal 8 GB RAM, Prosesor multi-core
- **VMware Workstation 15** (atau yang lebih baru)
- **3 Virtual Machine** Ubuntu 22.04 LTS, masing-masing:
  - Prosesor: 1 Core
  - RAM: 2 GB
  - Storage: 20 GB
  - Network: Host-Only Adapter (`192.168.43.0/24`)

### Perangkat Lunak

| Komponen | Versi Minimum | Keterangan |
|----------|--------------|------------|
| Python | 3.8+ | Runtime utama untuk script simulasi |
| paho-mqtt | 1.6.0+ | Library MQTT client (QoS 0, 1, 2) |
| psutil | 5.9.0+ | Monitoring CPU, Memory, Network |
| matplotlib | 3.5.0+ | Visualisasi grafik real-time |
| pandas | 1.3.0+ | Pemrosesan data CSV |
| colorama | — | Terminal output berwarna |
| Wireshark | — | Analisis paket jaringan (pcap) |
| tcpdump | — | Packet capture di terminal |
| hping3 | — | Tool serangan TCP SYN Flood |

---

## 🚀 Instalasi

### 1. Clone Repository

```bash
git clone https://github.com/WafiqRaicyha/Code-simulation-attacking-mqtt-broker.git
cd Code-simulation-attacking-mqtt-broker
```

### 2. Install Dependensi Python (Client 2)

```bash
cd "Client 2 - MQTT Simulation"
pip install -r requirements.txt
```

### 3. Install Tools Tambahan (di VM Ubuntu)

```bash
# Wireshark & tcpdump
sudo apt update
sudo apt install -y wireshark tcpdump

# hping3 (untuk Client 3 - Attacker)
sudo apt install -y hping3

# Paho MQTT library
pip install paho-mqtt psutil matplotlib pandas colorama
```

### 4. Install MQTT Brokers (Client 1)

```bash
# Mosquitto
sudo apt install -y mosquitto mosquitto-clients

# VerneMQ, Moquette, Vert.x MQTT
# Ikuti dokumentasi resmi masing-masing broker
```

---

## 🔧 Konfigurasi Parameter Pengujian

Berdasarkan metodologi penelitian (BAB 3), parameter pengujian yang digunakan adalah:

| Parameter | Nilai | Keterangan |
|-----------|-------|------------|
| **MQTT Broker** | Mosquitto, VerneMQ, Moquette, Vert.x MQTT | Diuji secara bergantian |
| **QoS Level** | 0, 1, 2 | At most once, At least once, Exactly once |
| **Laju Pesan** | 100, 1.000, 10.000 msg/s | Beban rendah, menengah, tinggi |
| **Durasi Timeout** | 60 detik | Per skenario pengujian |
| **Total Skenario** | 9 kombinasi per kondisi | 3 QoS × 3 laju pesan |
| **Serangan DoS** | TCP SYN Flood (`hping3 --flood`) | Durasi 60 detik bersamaan dengan pengujian |
| **Jaringan** | Host-Only (`192.168.43.0/24`) | Terisolasi dari jaringan eksternal |

### Konfigurasi dalam `config.py`

```python
class MQTTConfig:
    BROKER_HOST = "192.168.43.128"   # IP Server Broker
    BROKER_PORT = 1883               # Port broker aktif
    TOPIC = "test/topic"             # Topik MQTT
    MESSAGE_COUNT = 10000000         # Jumlah pesan
    MESSAGE_DELAY = 0.01             # Delay antar pesan (10ms)
    TEST_TIMEOUT = 90                # Timeout pengujian (detik)
    QOS_LEVEL = 0                    # Level QoS (0, 1, atau 2)
```

---

## 📖 Cara Penggunaan

### Skenario 1 — Pengujian Baseline (Tanpa Serangan)

Pengujian baseline bertujuan memperoleh nilai kinerja awal broker dalam kondisi normal.

#### Langkah 1: Aktifkan Broker (Client 1)

```bash
# SSH ke server broker dari Client 2
ssh broker2@192.168.43.128

# Aktifkan broker (contoh: Mosquitto)
sudo systemctl start mosquitto

# Verifikasi broker berjalan & catat PID
sudo lsof -i :1883
```

#### Langkah 2: Jalankan Broker Monitor (Client 1)

```bash
cd mqtt_simulation
python3 broker_monitor.py
```

Kemudian isi parameter konfigurasi:
- **Broker**: Pilih broker yang sedang diuji (1-4)
- **Broker Host**: `192.168.43.128`
- **PID**: Masukkan PID dari langkah sebelumnya
- **Topic**: `#` (subscribe semua topik)
- **Duration**: `60` detik
- **Sample Interval**: `1` detik

#### Langkah 3: Jalankan Packet Capture (Client 2)

```bash
cd Data/Mosquitto
sudo timeout 20 tcpdump -i ens33 -s 0 -w /tmp/mosquitto_b1100.pcap
```

#### Langkah 4: Jalankan Simulasi MQTT (Client 2)

```bash
cd mqtt_simulation
python3 main.py
```

Kemudian isi parameter:
- **IP Broker**: `192.168.43.128`
- **Broker Port**: `1883`
- **Topic**: `test/topic`
- **QoS**: `0` (atau `1` / `2`)
- **Number of Messages**: `1000000`
- **Delay**: `0.01`
- **Timeout**: `60`

#### Langkah 5: Kumpulkan Hasil

Setelah simulasi selesai, pindahkan file hasil (CSV, grafik, pcap) ke direktori penyimpanan data.

---

### Skenario 2 — Pengujian dengan Serangan DoS

Pengujian ini mengamati degradasi kinerja broker saat menerima serangan TCP SYN Flood.

#### Langkah 1–4: Sama dengan Skenario Baseline

Ikuti langkah 1–4 pada skenario baseline.

#### Langkah 5: Luncurkan Serangan (Client 3)

> ⚠️ **PERINGATAN**: Serangan ini dilakukan **hanya dalam lingkungan pengujian terisolasi**. Penggunaan di jaringan publik adalah **ilegal**.

```bash
# SSH ke Client 3 (Attacker)
# Jalankan serangan TCP SYN Flood bersamaan dengan simulasi MQTT
sudo timeout 60 hping3 -S --flood -V -p 1883 -d 100 192.168.43.128
```

**Penjelasan parameter `hping3`:**

| Parameter | Keterangan |
|-----------|------------|
| `-S` | Mengirim paket TCP SYN |
| `--flood` | Mode flood — kirim secepat mungkin tanpa menunggu respons |
| `-V` | Verbose mode |
| `-p 1883` | Port tujuan (sesuaikan dengan broker: 1883/1884/1885/1886) |
| `-d 100` | Ukuran data payload (100 bytes) |
| `192.168.43.128` | IP target (server broker) |

#### Langkah 6: Kumpulkan dan Bandingkan Hasil

Data yang dikumpulkan pada kondisi serangan akan dibandingkan dengan data baseline untuk mengukur degradasi.

---

## 📊 Metrik Evaluasi

Program ini mengumpulkan **empat metrik utama** untuk evaluasi kinerja broker:

| Metrik | Satuan | Deskripsi | Arah Optimal |
|--------|--------|-----------|--------------|
| **Throughput** | msg/s | Jumlah pesan yang berhasil diterima per detik | ↑ Higher is better |
| **Latency** | ms | Waktu tunda antara pengiriman dan penerimaan pesan | ↓ Lower is better |
| **Packet Loss** | % | Persentase pesan yang gagal diterima | ↓ Lower is better |
| **CPU Usage** | % | Persentase penggunaan CPU oleh proses broker | ↓ Lower is better |

### Metrik Tambahan (Per QoS Level)

| Metrik | QoS 0 | QoS 1 | QoS 2 |
|--------|-------|-------|-------|
| Delivery Guarantee | None | At least once | Exactly once |
| Duplicate Detection | ✗ | ✓ (expected) | ✓ (should be zero) |
| Out-of-Order Tracking | ✓ | ✓ | ✓ |
| Delivery Confirmation | ✗ | ✓ (PUBACK) | ✓ (4-way handshake) |
| QoS Quality Score | ✓ | ✓ | ✓ |

---

## 📤 Output dan Hasil

### Dari `broker_monitor.py` (Client 1)

```
mqtt_monitoring_results/
└── mosquitto/
    └── session_20250715_143022/
        ├── mqtt_performance_mosquit_20250715_143022.csv   # Data CSV monitoring
        ├── cpu_realtime.jpg                                # Grafik CPU
        ├── memori_realtime.jpg                             # Grafik Memory
        └── network_realtime.jpg                            # Grafik Network
```

### Dari `main.py` (Client 2)

```
mqtt_test_results_20250715_143050/
├── mqtt_performance_20250715_143050.csv       # CSV performa detail
├── mqtt_report_qos0_20250715_143050.txt       # Laporan analisis lengkap
├── mqtt_report_qos0_20250715_143050.json      # Data mentah (JSON)
├── mqtt_enhanced_summary_20250715_143050.csv   # Ringkasan metrik
├── mqtt_performance_qos0_20250715_143050.png   # Grafik gabungan
├── cpu_usage_143100.png                        # Grafik CPU individu
├── memory_usage_143100.png                     # Grafik Memory individu
├── throughput_143100.png                       # Grafik Throughput individu
├── packet_loss_rate_143100.png                 # Grafik Packet Loss individu
├── latency_distribution_143100.png             # Grafik Latency individu
└── performance_summary_143100.png              # Grafik ringkasan performa
```

### Kolom CSV Performance Log

| Kolom | Deskripsi |
|-------|-----------|
| `timestamp` | Waktu pencatatan |
| `relative_time_sec` | Waktu relatif sejak awal pengujian |
| `cpu_percent` | Penggunaan CPU sistem (%) |
| `memory_percent` | Penggunaan Memory sistem (%) |
| `process_cpu_percent` | CPU proses broker (%) |
| `process_memory_mb` | Memory proses broker (MB) |
| `throughput_msg_per_sec` | Throughput pesan per detik |
| `packet_loss_percent` | Persentase packet loss kumulatif |
| `messages_sent_total` | Total pesan terkirim |
| `messages_received_total` | Total pesan diterima |
| `cumulative_bytes_sent` | Total bytes terkirim (aplikasi) |
| `network_bytes_sent_total` | Total bytes terkirim (jaringan) |
| `success_rate_percent` | Tingkat keberhasilan pengiriman (%) |

---

## 📈 Metode Analisis Data

Analisis data dilakukan melalui **empat tahapan** sesuai metodologi penelitian:

### 1. Perhitungan Nilai Rata-Rata Per Kriteria

Nilai representatif setiap metrik dihitung menggunakan rata-rata aritmatika dari 9 skenario:

$$\bar{x} = \frac{1}{n} \sum_{i=1}^{n} x_i$$

di mana $n = 9$ (3 QoS × 3 laju pesan) dan $x_i$ adalah nilai metrik pada skenario ke-$i$.

### 2. Pengukuran Degradasi Metrik Akibat Serangan DoS

$$\Delta = \bar{x}_{serangan} - \bar{x}_{baseline}$$

| Metrik | Interpretasi Degradasi |
|--------|----------------------|
| Throughput | $\Delta < 0$ → penurunan pesan/detik |
| Latency | $\Delta > 0$ → peningkatan waktu tunda |
| Packet Loss | $\Delta > 0$ → peningkatan kehilangan paket |
| CPU Usage | $\Delta > 0$ → peningkatan beban pemrosesan |

### 3. Konversi ke Skor Ordinal (1–4)

Nilai aktual dikonversi ke skor ordinal berdasarkan pemeringkatan relatif antar 4 broker:

| Peringkat | Skor | Keterangan |
|-----------|------|------------|
| Terbaik | 4 | Nilai tertinggi (throughput) / terendah (latency, loss, CPU) |
| Kedua | 3 | — |
| Ketiga | 2 | — |
| Terburuk | 1 | — |

### 4. Perhitungan Total Skor

$$S_{total} = \sum_{i=1}^{8} skor_i$$

Skor maksimum teoritis: $4 \times 8 = 32$. Broker dengan $S_{total}$ tertinggi direkomendasikan sebagai broker paling optimal.

---

## 🛠️ Teknologi yang Digunakan

| Kategori | Teknologi |
|----------|-----------|
| **Bahasa Pemrograman** | Python 3.8+ |
| **Protokol** | MQTT v3.1.1 (OASIS Standard) |
| **MQTT Client Library** | Eclipse Paho MQTT |
| **System Monitoring** | psutil |
| **Visualisasi** | Matplotlib, Pandas |
| **Packet Capture** | tcpdump, Wireshark |
| **Serangan DoS** | hping3 (TCP SYN Flood) |
| **Virtualisasi** | VMware Workstation 15 |
| **Sistem Operasi** | Ubuntu 22.04 LTS |
| **Jaringan** | Host-Only Network (192.168.43.0/24) |

---

## ⚠️ Disclaimer

> Program ini dikembangkan **semata-mata untuk tujuan penelitian akademis** dalam lingkungan pengujian yang terisolasi. Penggunaan tool serangan (hping3) di luar lingkungan pengujian yang sah adalah **ilegal** dan melanggar hukum. Penulis tidak bertanggung jawab atas penyalahgunaan program ini.

---

## 👤 Penulis

**Wafiq Raicyha Imana**

Penelitian Skripsi — Analisis Kinerja MQTT Broker terhadap Serangan DoS pada Lingkungan IoT

---

<p align="center">
  <i>Dibuat dengan ❤️ untuk kontribusi riset keamanan siber pada ekosistem Internet of Things</i>
</p>