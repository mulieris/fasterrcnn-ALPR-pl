import matplotlib.pyplot as plt

from paths import sciezka_artefaktu_w_obrazach

# Dane z logów (mAP@0.50:0.95 i mAP@0.50 po każdej epoce)
epoki = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18]

mAP_50_95 = [0.741, 0.743, 0.751, 0.751, 0.755, 0.751, 0.753, 0.753, 0.753, 0.753, 0.753, 0.753, 0.753, 0.753, 0.753]
mAP_50    = [0.940, 0.934, 0.934, 0.935, 0.935, 0.935, 0.935, 0.935, 0.935, 0.935, 0.935, 0.935, 0.935, 0.935, 0.935]

# Tworzenie wykresu
plt.figure(figsize=(10, 6))

plt.plot(epoki, mAP_50_95, marker='o', linestyle='-', color='blue', label='mAP@0.50:0.95')
plt.plot(epoki, mAP_50,    marker='s', linestyle='--', color='green', label='mAP@0.50')

# Ustawienia wykresu
plt.title('Ewolucja metryk mAP podczas treningu Faster R-CNN', fontsize=14)
plt.xlabel('Epoka', fontsize=12)
plt.ylabel('Wartość mAP', fontsize=12)
plt.grid(True, linestyle='--', alpha=0.7)
plt.legend(fontsize=11)
plt.xticks(epoki)  
plt.ylim(0.70, 0.96)  

out = sciezka_artefaktu_w_obrazach(None, "mAP_evolution_plot.png")
plt.savefig(out, dpi=300, bbox_inches="tight")
print(f"Zapisano: {out.resolve()}")
plt.show()