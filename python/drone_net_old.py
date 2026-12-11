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


transform = T.Compose([
    T.Resize((256, 256)),
    T.ToImage(),
    T.ToDtype(torch.float32, scale=True),
])

def tensor_collate_fn(batch):
    # batch is a list of (pil_image, target) tuples
    images = torch.stack([transform(item[0]) for item in batch], dim=0)  # [B, 3, 256, 256]
    targets = [item[1] for item in batch]
    return images, targets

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


rgbloader = DataLoader(rgb_dataset, batch_size=64, shuffle=False, collate_fn=tensor_collate_fn, num_workers=2)

eventloader = DataLoader(event_dataset, batch_size=64, shuffle=False, collate_fn=tensor_collate_fn, num_workers=2)



net = Net()

## 3. Define loss function and optimizer
criterion = nn.CrossEntropyLoss()
optimizer = optim.SGD(net.parameters(), lr=0.001, momentum=0.9)


# 4. Train the neural network
for epoch in range(2):

    running_loss = 0.0
    for i, data in enumerate(eventloader, 0):
        inputs, labels = data

        optimizer.zero_grad()

        outputs = net(inputs)
        actual_labels = [item['label'] for item in labels] 
        targets_tensor = torch.tensor(actual_labels, dtype=torch.long, device=outputs.device)
        loss = criterion(outputs, targets_tensor)
        loss.backward()
        optimizer.step()

        running_loss += loss.item()
        if i % 100 == 99:
            print('[%d, %5d] loss: %.3f' %
                (epoch + 1, i + 1, running_loss / 2000))
            running_loss = 0.0

print('Finished Training')