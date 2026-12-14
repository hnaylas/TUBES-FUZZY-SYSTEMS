"""
TUGAS BESAR FUZZY SYSTEMS - KASUS 1: RISIKO KREDIT BANK
Metode  : Mamdani (AND = min, agregasi = max) + defuzzification Centroid
Input   : Gaji (juta/bulan) dan Persentase cicilan terhadap gaji (%)
Output  : Skor risiko kredit (0-100), dipilih 10 dengan skor TERKECIL
Catatan : fuzzification, inferensi, defuzzification ditulis sendiri
          (tanpa scikit-fuzzy / simpful). pandas hanya untuk baca-tulis Excel.
"""

import os
import sys
import pandas as pd

# ============================================================
# 1. KONFIGURASI
# ============================================================
FOLDER = os.path.dirname(os.path.abspath(__file__))
KANDIDAT_FILE_DATA = ["resiko_kredit.xlsx"]  # nama file bisa beda ejaan
FILE_OUTPUT = "peringkat.xlsx"
JUMLAH_TERBAIK = 10

# Fungsi keanggotaan INPUT: (a, b, c, d) = trapesium. Segitiga: b == c.
# Bahu kiri : a == b  (nilai 1 sejak awal sampai c)
# Bahu kanan: c == d  (nilai 1 dari b sampai seterusnya)
MF_GAJI = {
    "rendah": (0, 0, 4, 9),
    "sedang": (4, 10, 10, 16),
    "tinggi": (11, 17, 30, 30),
}
MF_CICILAN = {
    "ringan": (0, 0, 15, 30),
    "sedang": (20, 35, 35, 50),
    "berat": (40, 52, 70, 70),
}
# Fungsi keanggotaan OUTPUT (skor risiko 0-100)
MF_RISIKO = {
    "rendah": (0, 0, 20, 45),
    "sedang": (25, 50, 50, 75),
    "tinggi": (55, 80, 100, 100),
}

# Rule base: (gaji, cicilan) -> risiko
RULES = [
    ("rendah", "ringan", "sedang"),
    ("rendah", "sedang", "tinggi"),
    ("rendah", "berat", "tinggi"),
    ("sedang", "ringan", "rendah"),
    ("sedang", "sedang", "sedang"),
    ("sedang", "berat", "tinggi"),
    ("tinggi", "ringan", "rendah"),
    ("tinggi", "sedang", "rendah"),
    ("tinggi", "berat", "sedang"),
]

# ============================================================
# 2. FUNGSI KEANGGOTAAN (dipakai di fuzzification & defuzzification)
# ============================================================
def trapesium(x, a, b, c, d):
    """Derajat keanggotaan x pada himpunan trapesium (a, b, c, d)."""
    if x < b:                       # sisi naik
        if a == b:                  # bahu kiri
            return 1.0
        return max(0.0, (x - a) / (b - a))
    if x <= c:                      # puncak
        return 1.0
    if c == d:                      # bahu kanan
        return 1.0
    return max(0.0, (d - x) / (d - c))   # sisi turun


# ============================================================
# 3. BACA DATA
# ============================================================
def baca_data():
    """Baca file Excel; baris header otomatis dilewati (hanya baris angka diambil)."""
    path = None
    for nama in KANDIDAT_FILE_DATA:
        p = os.path.join(FOLDER, nama)
        if os.path.exists(p):
            path = p
            break
    if path is None:
        sys.exit(f"File data tidak ditemukan. Taruh salah satu dari {KANDIDAT_FILE_DATA} "
                 f"di folder yang sama dengan program.")

    mentah = pd.read_excel(path, header=None).iloc[:, :3]
    mentah.columns = ["id", "gaji", "cicilan"]
    mentah = mentah.apply(pd.to_numeric, errors="coerce").dropna()   # buang baris header/kosong
    mentah["id"] = mentah["id"].astype(int)
    return mentah.reset_index(drop=True)


# ============================================================
# 4. FUZZIFICATION
# ============================================================
def fuzzification(gaji, cicilan):
    """Ubah nilai tegas (crisp) menjadi derajat keanggotaan tiap nilai linguistik."""
    mu_gaji = {nama: trapesium(gaji, *p) for nama, p in MF_GAJI.items()}
    mu_cicilan = {nama: trapesium(cicilan, *p) for nama, p in MF_CICILAN.items()}
    return mu_gaji, mu_cicilan


# ============================================================
# 5. INFERENSI (Mamdani)
# ============================================================
def inferensi(mu_gaji, mu_cicilan):
    """
    Evaluasi tiap rule: kekuatan = min(mu_gaji, mu_cicilan)  (operator AND).
    Rule dengan konsekuen sama digabung dengan max (agregasi sebagian).
    Hasil: dict {himpunan_risiko: kekuatan}.
    """
    kekuatan = {"rendah": 0.0, "sedang": 0.0, "tinggi": 0.0}
    for g, c, r in RULES:
        alpha = min(mu_gaji[g], mu_cicilan[c])
        kekuatan[r] = max(kekuatan[r], alpha)
    return kekuatan


# ============================================================
# 6. DEFUZZIFICATION (Centroid)
# ============================================================
def defuzzification(kekuatan, langkah=0.1):
    """
    Centroid = sum(x * mu(x)) / sum(mu(x)) pada x = 0..100.
    mu(x) = max atas semua himpunan output dari min(kekuatan, mu_himpunan(x)).
    """
    pembilang, penyebut = 0.0, 0.0
    n = int(100 / langkah)
    for i in range(n + 1):
        x = i * langkah
        mu = 0.0
        for nama, alpha in kekuatan.items():
            if alpha > 0:
                mu = max(mu, min(alpha, trapesium(x, *MF_RISIKO[nama])))
        pembilang += x * mu
        penyebut += mu
    return pembilang / penyebut if penyebut > 0 else 0.0


# ============================================================
# 7. HITUNG SKOR SEMUA DATA + URUTKAN
# ============================================================
def hitung_semua(data):
    skor = []
    for _, baris in data.iterrows():
        mu_g, mu_c = fuzzification(baris["gaji"], baris["cicilan"])
        skor.append(defuzzification(inferensi(mu_g, mu_c)))
    data = data.copy()
    data["skor"] = skor
    return data


def urutkan_terbaik(data):
    """
    Skor terkecil = terbaik (risiko rendah).
    Tie-break: cicilan lebih kecil dulu, lalu gaji lebih besar.
    Skor dibulatkan 6 desimal supaya selisih floating point tidak dianggap beda.
    """
    data = data.copy()
    data["skor_bulat"] = data["skor"].round(6)
    data = data.sort_values(["skor_bulat", "cicilan", "gaji"],
                            ascending=[True, True, False])
    top = data.head(JUMLAH_TERBAIK).reset_index(drop=True)
    top.insert(0, "Peringkat", range(1, len(top) + 1))
    return top


# ============================================================
# 8. SIMPAN OUTPUT
# ============================================================
def simpan_output(top):
    hasil = pd.DataFrame({
        "Peringkat": top["Peringkat"],
        "ID": top["id"],
        "Gaji (juta)": top["gaji"],
        "Persentase cicilan (%)": top["cicilan"],
        "Skor (hasil defuzzification)": top["skor"].round(4),
    })
    path = os.path.join(FOLDER, FILE_OUTPUT)
    hasil.to_excel(path, index=False)
    return hasil, path


# ============================================================
# MAIN
# ============================================================
def main():
    data = baca_data()
    print(f"Data terbaca: {len(data)} pengaju")
    data = hitung_semua(data)
    top = urutkan_terbaik(data)
    hasil, path = simpan_output(top)
    print(f"\n{JUMLAH_TERBAIK} pengaju dengan risiko terendah:\n")
    print(hasil.to_string(index=False))
    print(f"\nTersimpan di: {path}")


if __name__ == "__main__":
    main()