import torch
from torch.utils.data import DataLoader

from ultralytics import YOLO
from ultralytics.models.yolo.detect import DetectionTrainer

from freddata import FREDDataset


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


event_dataset = FREDDataset(
    split="train",
    dataset_path="FRED/",
    class_to_id={"drone": 1},
    modality="event",
)

eventloader = DataLoader(event_dataset, batch_size=4, shuffle=True, collate_fn=custom_collate_fn, num_workers=2)


class CustomDataTrainer(DetectionTrainer):
    def get_dataloader(self, dataset_path, batch_size=16, rank=0, mode="train"):
        return DataLoader(
            event_dataset,
            batch_size=4,
            shuffle=True,
            num_workers=2,
            collate_fn=custom_collate_fn,
        )


model = YOLO("yolo26x.pt")

# When training the YOLO model,
# we want to use the DataLoader we are familiar with, but ultralytics YOLO
# doesn't directly support this by default. So we need to override the
# DetectionTrainer inside the YOLO model.
model.train(trainer=CustomDataTrainer, data="yolo_data.yaml", epochs=2) 