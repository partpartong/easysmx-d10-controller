# EasySMX D10 Controller Tester

Software sederhana untuk test controller **EasySMX D10** di PC (Windows).
GUI simpel, metode 1 klik — colok controller, buka aplikasi, klik **MULAI TEST**.

## Fitur

| Fitur | Keterangan |
|---|---|
| 🔋 Baca Baterai | Level baterai via XInput (mode wireless + XInput). Kalau pakai kabel / mode DInput, baterai tidak terbaca. |
| 🎮 Test Tombol | Semua tombol (A/B/X/Y, LB/RB, LT/RT, Start/Back, L3/R3, D-Pad) menyala hijau saat ditekan. |
| 🕹️ Test Analog | Visual posisi stick kiri & kanan + nilai X/Y, dan bar trigger LT/RT. |
| 🔍 Cek Error | Deteksi **stick drift** dan **tombol macet** (lepas semua tombol & stick dulu, lalu klik CEK ERROR). Durasi bisa dipilih **3 / 5 / 10 / 30 detik** — makin lama makin akurat. Hasil menampilkan **Avg Error %** tiap stick (rata-rata simpangan dari tengah; 0% = diam sempurna) dan max offset. |
| 🔊 Test Getar | Getar motor **kiri / kanan / keduanya** selama 1 detik (via XInput rumble). |
| ⚡ 1 Klik | Controller auto-terdeteksi saat aplikasi dibuka. Satu klik MULAI TEST untuk pantau live. |

## Cara Pakai (paling gampang)

### Opsi A — Jalankan langsung dari Python
1. Install [Python 3.10+](https://www.python.org/downloads/) (centang **Add Python to PATH** saat install).
2. Install pygame:
   ```
   pip install pygame
   ```
3. Colok EasySMX D10 (USB / dongle 2.4GHz / Bluetooth).
   **Disarankan mode XInput** (biasanya Home + X — cek buku manual).
4. Jalankan:
   ```
   python main.py
   ```

### Opsi B — Jadi file .exe (tanpa Python)
1. Install Python + PyInstaller:
   ```
   pip install pygame pyinstaller
   ```
2. Jalankan `build.bat` (klik 2x).
3. File `.exe` ada di folder `dist/` — bisa dijalankan di PC mana saja tanpa install Python.

## Catatan Penting

- **Baterai** hanya terbaca kalau controller **wireless + mode XInput**. Windows menyediakan data baterai lewat `XInputGetBatteryInformation`; kalau controller pakai kabel atau mode DInput, aplikasi menampilkan "Tidak tersedia" — itu normal, bukan error.
- **Trigger LT/RT** di mode XInput terbaca sebagai axis. Kalau nilainya aneh (mis. selalu 50%), coba ganti mode controller ke XInput.
- **Stick drift**: kalau hasil CEK ERROR menunjukkan drift > 0.15, coba kalibrasi ulang di Windows (tekan `Win+R`, ketik `joy.cpl`, pilih controller → Properties → Settings → Calibrate). Kalau masih drift, stick-nya kemungkinan aus.
- Aplikasi ini **tidak mengubah firmware** dan **tidak mengirim data ke mana pun** — murni baca input lokal.

## File

```
main.py            — aplikasi utama (tkinter + pygame)
requirements.txt   — dependensi (pygame)
build.bat          — build .exe dengan PyInstaller (Windows)
README.md          — file ini
```

## Lisensi

MIT — bebas dipakai dan diubah.
