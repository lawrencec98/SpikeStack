import torch


if torch.cuda.is_available():
    print("True")
else:
    print("False")


# attempt to implement a basic linear classifer - 1 layer neural network


y_prime = torch.tensor([1.0])
x = torch.tensor([0.5])
w = torch.rand(1, requires_grad=True)
b = torch.rand(1, requires_grad=True)


out = x @ w + b
y = torch.sigmoid(out)

L = torch.nn.functional.binary_cross_entropy(y,y_prime)

print(L)