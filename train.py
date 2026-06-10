import os
import torch
import torchvision
from torchvision.models.detection import FasterRCNN
from torchvision.models.detection.rpn import AnchorGenerator
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from engine import ewaluu_model, trenuj_jedna_epoke
import utils
from PIL import Image
import torchvision.transforms as T
from torch.utils.data import Dataset, DataLoader
from pycocotools.coco import COCO


def pobierz_transformacje(train):
    transforms = []
    transforms.append(T.PILToTensor())
    transforms.append(T.ConvertImageDtype(torch.float))
    if train:
        transforms.append(T.RandomHorizontalFlip(0.5))
        # Można dodać dodatkowe augmentacje (np. rotację, zmianę jasności itp.)
    return T.Compose(transforms)


class ZbiorTablicPolskich(Dataset):
    def __init__(self, root, annotation_file, transforms=None):
        self.root = root
        self.coco = COCO(annotation_file)
        self.ids = list(sorted(self.coco.imgs.keys()))
        self.transforms = transforms

    def __getitem__(self, index):
        img_id = self.ids[index]
        ann_ids = self.coco.getAnnIds(imgIds=img_id)
        anns = self.coco.loadAnns(ann_ids)

        path = self.coco.loadImgs(img_id)[0]['file_name']
        img = Image.open(os.path.join(self.root, path)).convert('RGB')

        boxes = []
        labels = []
        for ann in anns:
            xmin, ymin, w, h = ann['bbox']
            boxes.append([xmin, ymin, xmin + w, ymin + h])
            labels.append(ann['category_id'])  # 1 oznacza klasę „plate”

        boxes = torch.as_tensor(boxes, dtype=torch.float32)
        labels = torch.as_tensor(labels, dtype=torch.int64)
        image_id = torch.tensor([img_id])
        area = torch.as_tensor([ann['area'] for ann in anns], dtype=torch.float32)
        iscrowd = torch.as_tensor([ann['iscrowd'] for ann in anns], dtype=torch.int64)

        target = {}
        target["boxes"] = boxes
        target["labels"] = labels
        target["image_id"] = torch.tensor(img_id)
        target["area"] = area
        target["iscrowd"] = iscrowd

        if self.transforms is not None:
            img = self.transforms(img)

        return img, target

    def __len__(self):
        return len(self.ids)


def pobierz_model(num_classes=2):  # 1 klasa (tablica) + tło
    model = torchvision.models.detection.fasterrcnn_resnet50_fpn(weights='DEFAULT')
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    return model


def main():
    device = torch.device('cuda') if torch.cuda.is_available() else torch.device('cpu')

    train_root = "data/train/"
    train_ann = "data/train/_annotations.plate.coco.json"
    val_root = "data/valid/"
    val_ann = "data/valid/_annotations.plate.coco.json"  

    dataset_train = ZbiorTablicPolskich(train_root, train_ann, pobierz_transformacje(train=True))
    dataset_val = ZbiorTablicPolskich(val_root, val_ann, pobierz_transformacje(train=False))

    data_loader_train = DataLoader(
        dataset_train,
        batch_size=2,
        shuffle=True,
        num_workers=0,
        collate_fn=utils.collate_fn
    )

    data_loader_val = DataLoader(
        dataset_val,
        batch_size=1,
        shuffle=False,
        num_workers=0,
        collate_fn=utils.collate_fn
    )

    model = pobierz_model(num_classes=2)
    model.to(device)

    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.SGD(params, lr=0.005, momentum=0.9, weight_decay=0.0005)
    lr_scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=3, gamma=0.1)

    num_epochs = 20

    for epoch in range(num_epochs):
        trenuj_jedna_epoke(model, optimizer, data_loader_train, device, epoch, print_freq=10)
        lr_scheduler.step()
        ewaluu_model(model, data_loader_val, device=device)

    os.makedirs('models', exist_ok=True)
    torch.save(model.state_dict(), "models/fasterrcnn_polish_plates.pth")
    print("Model został zapisany.")


if __name__ == "__main__":
    main()