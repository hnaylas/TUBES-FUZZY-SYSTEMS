"""Membuat grafik fungsi keanggotaan (untuk laporan). Butuh: pip install matplotlib"""
import os
import matplotlib.pyplot as plt
from fuzzy_kredit import MF_GAJI, MF_CICILAN, MF_RISIKO, trapesium, FOLDER


def gambar(mf, batas, judul, xlabel, nama_file):
    n = 500
    xs = [batas[0] + i * (batas[1] - batas[0]) / n for i in range(n + 1)]
    plt.figure(figsize=(7, 3.5))
    for nama, p in mf.items():
        plt.plot(xs, [trapesium(x, *p) for x in xs], label=nama, linewidth=2)
    plt.title(judul)
    plt.xlabel(xlabel)
    plt.ylabel("Derajat keanggotaan")
    plt.ylim(-0.05, 1.1)
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FOLDER, nama_file), dpi=150)
    plt.close()


gambar(MF_GAJI, (0, 26), "MF Input: Gaji", "Gaji (juta/bulan)", "mf_gaji.png")
gambar(MF_CICILAN, (0, 65), "MF Input: Persentase Cicilan", "Cicilan terhadap gaji (%)", "mf_cicilan.png")
gambar(MF_RISIKO, (0, 100), "MF Output: Skor Risiko", "Skor risiko", "mf_risiko.png")
print("Grafik tersimpan: mf_gaji.png, mf_cicilan.png, mf_risiko.png")