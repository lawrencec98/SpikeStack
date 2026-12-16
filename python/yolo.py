import torch
from ultralytics import YOLO


# Collate function that will be used by custom dataloader
def custom_collate_fn(batch):
    imgs, cls_list, bboxes_list, batch_idx = [], [], [], []
    for i, (img, classes, boxes) in enumerate(batch):
        imgs.append(img)
        cls_list.append(classes)
        bboxes_list.append(boxes)
        batch_idx.append(torch.full((len(classes),), i, dtype=torch.float32))
    return {
        "img": torch.stack(imgs, 0),
        "cls": torch.cat(cls_list, 0) if cls_list else torch.empty((0,)),
        "bboxes": torch.cat(bboxes_list, 0) if bboxes_list else torch.empty((0, 4)),
        "batch_idx": torch.cat(batch_idx, 0) if batch_idx else torch.empty((0,)),
    }


## FOR TRAINING
# model = YOLO("yolo26x.pt")
# model.train(data="fred_yolo/fred.yaml", epochs=2, imgsz=640, batch=1, workers=2, amp=True)


## FOR INFERENCE
model = YOLO("/home/lawrence/repos/SpikeStack/runs/detect/train-12/weights/best.pt")
results = model.predict(source="fred_yolo/images/train", save=True)

# When training the YOLO model,
# we want to use the DataLoader we are familiar with, but ultralytics YOLO
# doesn't directly support this by default. So we need to override the
# DetectionTrainer inside the YOLO model.
# model.train(trainer=CustomDataTrainer, data="yolo_data.yaml", epochs=2) 