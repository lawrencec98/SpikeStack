import torch


if torch.cuda.is_available():
    print("True")
else:
    print("False")


## IMPLEMENTING 1 LAYER NEURAL NETWORK ##

y_prime = torch.tensor([1.0])
x = torch.tensor([0.5])
w = torch.tensor([0.8], requires_grad=True)
b = torch.tensor([0.0], requires_grad=True)


out = x @ w + b
y = torch.sigmoid(out)

L = torch.nn.functional.binary_cross_entropy(y,y_prime)

print(L.data)

L.backward()

print(w.grad) # could also call "grad_w = torch.autograd.grad(L, w)"
print(b.grad)

# What do the two numbers w.grad and b.grad above mean?
# Magnitude - how sensitive the loss is to changes in that specific parameter.
# +ve - increasing the parameter increases the loss.
# -ve - increasing the parameter decreases the loss.


## IMPLEMENTING MULTILAYER NEURAL NETWORK ##