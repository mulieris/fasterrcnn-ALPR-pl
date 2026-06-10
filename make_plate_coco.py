import json
from pathlib import Path
from collections import defaultdict

def coco_znaki_do_tablicy(coco_in_path: Path, coco_out_path: Path, plate_category_name="plate"):
    coco = json.loads(coco_in_path.read_text(encoding="utf-8"))

    images = coco["images"]
    anns = coco["annotations"]

    # grupuj anotacje po image_id
    by_img = defaultdict(list)
    for a in anns:
        # bbox COCO: [x, y, w, h]
        x, y, w, h = a["bbox"]
        if w <= 1 or h <= 1:
            continue
        by_img[a["image_id"]].append((x, y, w, h))

    new_categories = [{"id": 1, "name": plate_category_name, "supercategory": "none"}]
    new_annotations = []
    ann_id = 1

    for img in images:
        img_id = img["id"]
        boxes = by_img.get(img_id, [])
        if not boxes:
            # obraz bez anotacji znaków -> pomijamy (albo można zostawić bez anotacji)
            continue

        xmin = min(x for x, y, w, h in boxes)
        ymin = min(y for x, y, w, h in boxes)
        xmax = max(x + w for x, y, w, h in boxes)
        ymax = max(y + h for x, y, w, h in boxes)

        w_plate = xmax - xmin
        h_plate = ymax - ymin

        # opcjonalny sanity check
        if w_plate <= 2 or h_plate <= 2:
            continue

        new_annotations.append({
            "id": ann_id,
            "image_id": img_id,
            "category_id": 1,
            "bbox": [float(xmin), float(ymin), float(w_plate), float(h_plate)],
            "area": float(w_plate * h_plate),
            "iscrowd": 0
        })
        ann_id += 1

    coco_out = {
        "info": coco.get("info", {}),
        "licenses": coco.get("licenses", []),
        "images": images,
        "annotations": new_annotations,
        "categories": new_categories
    }

    coco_out_path.write_text(json.dumps(coco_out, ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {coco_out_path} | images: {len(images)} | anns: {len(new_annotations)}")

if __name__ == "__main__":
    # ZMIEŃ ŚCIEŻKI pod swoje splity
    base = Path("data")

    for split in ["train", "valid", "test"]:
        in_json = base / split / "_annotations.coco.json"
        out_json = base / split / "_annotations.plate.coco.json"
        coco_znaki_do_tablicy(in_json, out_json)