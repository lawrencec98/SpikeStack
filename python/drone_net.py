import torch
import torch.nn     as nn       # Provides fundamental building blocks for building a neural network
import torch.optim  as optim    # Implements various optimization algorithms
import torchvision              # Contains popular datasets, model archs, image transformations for computer vision
import torchvision.transforms as transforms # Common computer vision transformations
import torch.nn.functional as F # Provides stateless functions like F.relu, F.sigmoid, etc.

from torch.utils.data import DataLoader
import torchvision.transforms.v2 as T
from freddata import FREDDataset
from conv_net import Net

from torchvision.models.detection import fasterrcnn_resnet50_fpn

device = torch.device('cuda')

TARGET_W, TARGET_H = 256, 256

transform = T.Compose([
    T.Resize((TARGET_H, TARGET_W)),
    T.ToImage(),
    T.ToDtype(torch.float32, scale=True),
])


def detection_collate_fn(batch):
    images = []
    formatted_targets = []

    for pil_img, target in batch:
        orig_w, orig_h = pil_img.size
        scale_x = TARGET_W / orig_w
        scale_y = TARGET_H / orig_h

        images.append(transform(pil_img))

        boxes = []
        labels = []
        for ann in target["annotations"]:
            x, y, w, h = ann["bbox"]
            x1 = max(0.0, min(float(TARGET_W), x * scale_x))
            y1 = max(0.0, min(float(TARGET_H), y * scale_y))
            x2 = max(0.0, min(float(TARGET_W), (x + w) * scale_x))
            y2 = max(0.0, min(float(TARGET_H), (y + h) * scale_y))

            if x2 > x1 and y2 > y1:
                boxes.append([x1, y1, x2, y2])
                labels.append(ann["category_id"])

        formatted_targets.append({
            "boxes": torch.tensor(boxes, dtype=torch.float32) if boxes else torch.zeros((0, 4), dtype=torch.float32),
            "labels": torch.tensor(labels, dtype=torch.int64) if labels else torch.zeros((0,), dtype=torch.int64),
            "image_id": torch.tensor([target["image_id"]], dtype=torch.int64),
        })

    return images, formatted_targets


rgb_dataset = FREDDataset(
    split="train",
    dataset_path="FRED/",
    class_to_id={"drone": 1},
    modality="rgb",
)

event_dataset = FREDDataset(
    split="train",
    dataset_path="FRED/",
    class_to_id={"drone": 1},
    modality="event",
)


rgbloader = DataLoader(rgb_dataset, batch_size=4, shuffle=True, collate_fn=detection_collate_fn, num_workers=2)

eventloader = DataLoader(event_dataset, batch_size=4, shuffle=True, collate_fn=detection_collate_fn, num_workers=2)


# 2 classes: 0 = background, 1 = drone
net = fasterrcnn_resnet50_fpn(
    weights=None,
    weights_backbone=None,
    num_classes=2,
    min_size=256,
    max_size=256,
).to(device)

optimizer = optim.SGD(net.parameters(), lr=0.001, momentum=0.9, weight_decay=1e-4)

net.train()
for epoch in range(4):
    running_loss = 0.0
    valid_steps = 0

    for i, (inputs, targets) in enumerate(eventloader):
        inputs = [img.to(device, non_blocking=True) for img in inputs]
        targets = [{k: v.to(device, non_blocking=True) for k, v in t.items()} for t in targets]

        optimizer.zero_grad()
        loss_dict = net(inputs, targets)
        losses = sum(loss for loss in loss_dict.values())

        if not torch.isfinite(losses):
            print(f"Non-finite loss at epoch {epoch+1}, step {i}:", {k: v.item() for k, v in loss_dict.items()})
            continue

        losses.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), max_norm=5.0)
        optimizer.step()

        running_loss += losses.item()
        valid_steps += 1

        if (i + 1) % 100 == 0 and valid_steps > 0:
            print(f"[{epoch + 1}, {i + 1:5d}] avg loss: {running_loss / valid_steps:.4f}")
            running_loss = 0.0
            valid_steps = 0



'''
Some benchmarks

With batchsize=2, Shuffle=False
[1,   100] avg loss: 0.5957
[1,   200] avg loss: 0.2813
[1,   300] avg loss: 0.4571
[1,   400] avg loss: 0.2602
[1,   500] avg loss: 0.2524
[1,   600] avg loss: 0.1931
[1,   700] avg loss: 0.1466
[1,   800] avg loss: 0.1487
[1,   900] avg loss: 0.2452
[1,  1000] avg loss: 0.1903
[1,  1100] avg loss: 0.1790
[2,   100] avg loss: 0.1292
[2,   200] avg loss: 0.1989
[2,   300] avg loss: 0.5368
[2,   400] avg loss: 0.2065
[2,   500] avg loss: 0.1755
[2,   600] avg loss: 0.1605
[2,   700] avg loss: 0.1300
[2,   800] avg loss: 0.1186
[2,   900] avg loss: 0.1901
[2,  1000] avg loss: 0.1576
[2,  1100] avg loss: 0.1539


batchsize=4, Shuffle=True
[1,   100] avg loss: 0.6676
[1,   200] avg loss: 0.2858
[1,   300] avg loss: 0.2440
[1,   400] avg loss: 0.2078
[1,   500] avg loss: 0.2056
[2,   100] avg loss: 0.1789
[2,   200] avg loss: 0.1688
[2,   300] avg loss: 0.1582
[2,   400] avg loss: 0.1773
[2,   500] avg loss: 0.1649


#epochs from 2 to 4
[1,   100] avg loss: 0.7103
[1,   200] avg loss: 0.2779
[1,   300] avg loss: 0.2423
[1,   400] avg loss: 0.2175
[1,   500] avg loss: 0.2092
[2,   100] avg loss: 0.1921
[2,   200] avg loss: 0.1754
[2,   300] avg loss: 0.1655
[2,   400] avg loss: 0.1615
[2,   500] avg loss: 0.1620
[3,   100] avg loss: 0.1560
[3,   200] avg loss: 0.1427
[3,   300] avg loss: 0.1391
[3,   400] avg loss: 0.1353
[3,   500] avg loss: 0.1391
[4,   100] avg loss: 0.1290
[4,   200] avg loss: 0.1339
[4,   300] avg loss: 0.1326
[4,   400] avg loss: 0.1397
[4,   500] avg loss: 0.1262

'''