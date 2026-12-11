import torch
import torch.nn     as nn       # Provides fundamental building blocks for building a neural network
import torch.optim  as optim    # Implements various optimization algorithms
import torchvision              # Contains popular datasets, model archs, image transformations for computer vision
import torchvision.transforms as transforms # Common computer vision transformations
import torch.nn.functional as F # Provides stateless functions like F.relu, F.sigmoid, etc.



## 1. Prepare the Dataset

# Use transforms.Compose to build a preprocessing pipeline that converts images into tensors that a neural net can use.
# ToTensor() converts np array to PyTorch tensor, rearranges the shape to CxHxW, scales pixel values to floats 0.0-1.0.
# Normalize() adjusts pixel values to go from range [0,1] to [-1,1], centred around zero.
# transform = transforms.Compose([transforms.ToTensor(), transforms.Normalize((0.1307,), (0.3081,))])

# # Create dataloader which feeds the dataset to model during training. Feeds images in batches, instead of one at a time.
# # num_workers=2 uses 2 background processes to load and preprocess the images while model trains, so model doesn't have to wait.
# trainset = torchvision.datasets.MNIST(root='./data', train=True, download=True, transform=transform)

# trainloader = torch.utils.data.DataLoader(trainset, batch_size=64, shuffle=True, num_workers=2)

# testset = torchvision.datasets.MNIST(root='./data', train=False, download=True, transform=transform)

# testloader = torch.utils.data.DataLoader(testset, batch_size=64, shuffle=False, num_workers=2)

# classes = ('0', '1', '2', '3', '4', '5', '6', '7', '8', '9')



## 2. Define CNN architecture.
class Net(nn.Module):
    def __init__(self):
        super(Net, self).__init__()
        self.conv1 = nn.Conv2d(1, 6, 5)
        self.pool = nn.MaxPool2d(2, 2)
        self.conv2 = nn.Conv2d(6, 16, 5)
        self.fc1 = nn.Linear(16 * 4 * 4, 120)
        self.fc2 = nn.Linear(120, 84)
        self.fc3 = nn.Linear(84, 10)

    def forward(self, x):
        x = self.pool(F.relu(self.conv1(x)))
        x = self.pool(F.relu(self.conv2(x)))
        x = x.view(-1, 16 * 4 * 4)
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))
        x = self.fc3(x)
        return x


net = Net()



if __name__ == "__main__":
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize((0.1307,), (0.3081,)),
    ])

    trainset = torchvision.datasets.MNIST(root="./data", train=True, download=True, transform=transform)
    trainloader = torch.utils.data.DataLoader(trainset, batch_size=64, shuffle=True, num_workers=2)

    testset = torchvision.datasets.MNIST(root="./data", train=False, download=True, transform=transform)
    testloader = torch.utils.data.DataLoader(testset, batch_size=64, shuffle=False, num_workers=2)

    classes = ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9")

    net = Net()
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.SGD(net.parameters(), lr=0.001, momentum=0.9)

    for epoch in range(2):
        running_loss = 0.0
        for i, data in enumerate(trainloader, 0):
            inputs, labels = data

            optimizer.zero_grad()
            outputs = net(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item()
            if i % 100 == 99:
                print("[%d, %5d] loss: %.3f" % (epoch + 1, i + 1, running_loss / 2000))
                running_loss = 0.0

    print("Finished Training")