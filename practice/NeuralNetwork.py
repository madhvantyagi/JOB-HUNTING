import torch 
import torch.nn as nn # neural network module




# Building a Neural Network 

class MathNeural(nn.Module):
    def __init__(self):
        super().__init__()
        self.layer1 = nn.Linear(2, 10)  # matrix of 2 columns and 10 rows
        self.layer2 = nn.ReLU() # this is relu method that turn matrix into a non-negative matrix   
       
       # making second layer of neural network . 
        self.layer3 = nn.Linear(10, 1) # matrix of 10 columns and 1 row
        self.sigmoid = nn.Sigmoid() # this is sigmoid method that turn matrix into a value between 0 and 1


        # Using the Forward Pass here we just define how input travels through 
        def forward(self, x ):
            x = self.layer1(x)
            x = self.layer2(x)
            x=self.layer3(x)
            x=self.sigmoid(x)
            return x 
        

model = MathNeural()

# `parameters()` is a generator — printing it only shows <generator ...>, not tensors.
# Use one of these instead:
for name, p in model.named_parameters():
    print(name, p.shape, p.data)


# Or: print(sum(p.numel() for p in model.parameters()), "parameters total")
 



# Loss functions and optimizer 
import torch.optim as optim
optimizer = optim.SGD(model.parameters(), lr=0.01) # stochastic gradient descent optimizer and learning rate is 0.01 
criterion = nn.BCELoss() # measures the loss between the Y_pred and Y_true


x = torch.randn(1, 2) # random matrix of 1 row and 2 columns and our network  first layer has 10 rows and 2 coloumsn but with transponse  it is 1x2 @ 2x10 matrix  as eq is     y = x@W^T + b 
y = torch.randn(1, 1) # random matrix of 1 row and 1 column 
# traaining the model :
for epoch in range(1000):
    model.train()
    optimizer.zero_grad() # setting the gradients to 0  in each epoch . 
    y_pred = model(x) # forward pass 
    loss = criterion(y_pred, y) # loss function  , can be any type 
    loss.backward() # this part we compute the gradients and we use chain rule , we have better mathematical  way to calculate the gradients 
    optimizer.step() # here we updating the weights and biases 

