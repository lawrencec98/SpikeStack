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


transform = T.Compose([
    T.Resize((256, 256)),
    T.ToImage(),
    T.ToDtype(torch.float32, scale=True),
])


def detection_collate_fn(batch):
    images = []
    formatted_targets = []

    for pil_img, target in batch:
        images.append(transform(pil_img))

        boxes = []
        labels = []
        for ann in target["annotations"]:
            x, y, w, h = ann["bbox"]
            if w > 0 and h > 0:
                boxes.append([x, y, x + w, y + h])
                labels.append(ann["category_id"])

        formatted_targets.append({
            "boxes": torch.tensor(boxes, dtype=torch.float32) if boxes else torch.zeros((0, 4), dtype=torch.float32),
            "labels": torch.tensor(labels, dtype=torch.int64) if labels else torch.zeros((0,), dtype=torch.int64),
            "image_id": torch.tensor([target["image_id"]], dtype=torch.int64),
        })

    return images, formatted_targets


rgb_dataset = FREDDataset(
    split="toy",
    dataset_path="FRED/",
    class_to_id={"drone": 0},
    modality="rgb",
)

event_dataset = FREDDataset(
    split="toy",
    dataset_path="FRED/",
    class_to_id={"drone": 0},
    modality="event",
)


rgbloader = DataLoader(rgb_dataset, batch_size=64, shuffle=False, collate_fn=detection_collate_fn, num_workers=2)

eventloader = DataLoader(event_dataset, batch_size=64, shuffle=False, collate_fn=detection_collate_fn, num_workers=2)


# 2 classes: 0 = background, 1 = drone
net = fasterrcnn_resnet50_fpn(num_classes=2) 
optimizer = optim.SGD(net.parameters(), lr=0.001, momentum=0.9)


# # Train the neural network
# for epoch in range(2):

#     running_loss = 0.0
#     for i, data in enumerate(eventloader, 0):
#         inputs, labels = data

#         optimizer.zero_grad()

#         loss_dict = net(inputs, targets)


device = torch.device('cpu')

net.train()

for epoch in range(2):
    running_loss = 0.0
    for i, data in enumerate(eventloader, 0):
        inputs, labels = data 

        # Explicitly keep/push everything to the CPU
        inputs = [img.to(device) for img in inputs]
        targets = [{k: v.to(device) for k, v in t.items()} for t in labels]

        optimizer.zero_grad()

        # Get the internal loss dictionary from Faster R-CNN
        loss_dict = net(inputs, targets)
        losses = sum(loss for loss in loss_dict.values())

        losses.backward()
        optimizer.step()

        running_loss += losses.item()
        if i % 100 == 99:
            print('[%d, %5d] loss: %.3f' % (epoch + 1, i + 1, running_loss / 100))
            running_loss = 0.0