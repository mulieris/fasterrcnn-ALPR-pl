import copy
import io
from contextlib import redirect_stdout

import numpy as np
import pycocotools.mask as mask_util
import torch
import utils
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval


def convert_to_coco_api(ds):
    coco_ds = COCO()
    # Identyfikatory adnotacji muszą zaczynać się od 1, nie od 0
    ann_id = 1
    dataset = {"images": [], "categories": [], "annotations": []}
    categories = set()
    for img_idx in range(len(ds)):
        # Obraz i cele (adnotacje)
        img, targets = ds[img_idx]
        image_id = targets["image_id"].item()  # .item() — int z tensora
        img_dict = {}
        img_dict["id"] = image_id
        img_dict["height"] = img.shape[-2]
        img_dict["width"] = img.shape[-1]
        dataset["images"].append(img_dict)

        bboxes = targets["boxes"].clone()
        bboxes[:, 2:] -= bboxes[:, :2]  # konwersja do [x, y, w, h]
        bboxes = bboxes.tolist()
        labels = targets["labels"].tolist()
        areas = targets["area"].tolist()
        iscrowd = targets["iscrowd"].tolist()
        num_objs = len(bboxes)

        for i in range(num_objs):
            ann = {}
            ann["image_id"] = image_id
            ann["bbox"] = bboxes[i]
            ann["category_id"] = labels[i]
            categories.add(labels[i])
            ann["area"] = areas[i]
            ann["iscrowd"] = iscrowd[i]
            ann["id"] = ann_id
            dataset["annotations"].append(ann)
            ann_id += 1

    dataset["categories"] = [{"id": i} for i in sorted(categories)]
    coco_ds.dataset = dataset
    coco_ds.createIndex()
    return coco_ds


def get_coco_api_from_dataset(dataset):
    # Dla torchvision.datasets.CocoDetection można by zwrócić dataset.coco;
    # tutaj własny Dataset — zawsze convert_to_coco_api.
    return convert_to_coco_api(dataset)


# Pozostałe funkcje z szablonu COCO (maski, keypoints) usunięto — nieużywane w tym projekcie.