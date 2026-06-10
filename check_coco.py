import json
from pycocotools.coco import COCO
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
import os

# Ścieżka do pliku JSON 
ann_file = 'data/train/_annotations.plate.coco.json'
coco = COCO(ann_file)

# Statystyki
print(f"Liczba obrazów: {len(coco.imgs)}")
print(f"Liczba adnotacji: {len(coco.anns)}")
print(f"Kategorie: {coco.cats}")

# Sprawdzenie pierwszego obrazu + bbox
img_id = list(coco.imgs.keys())[0]
img_info = coco.loadImgs(img_id)[0]
ann_ids = coco.getAnnIds(imgIds=img_id)
anns = coco.loadAnns(ann_ids)

print(f"Obraz: {img_info['file_name']}, rozmiar: {img_info['width']}x{img_info['height']}")
print(f"Ramka ograniczająca (bounding box): {anns[0]['bbox']}")

# Wizualizacja (opcjonalnie, do weryfikacji)
img_path = os.path.join('data/train', img_info['file_name'])
img = Image.open(img_path)
plt.imshow(img)
plt.figure(figsize=(10, 6))
plt.imshow(img)
ax = plt.gca()

for ann in anns:
    x, y, w, h = ann["bbox"]
    rect = patches.Rectangle((x, y), w, h, linewidth=2, edgecolor="r", facecolor="none")
    ax.add_patch(rect)

plt.axis("off")
plt.show()