"""
Machine Learning models for dental caries detection
Includes simple CNN and transfer learning options
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models
from typing import Dict, Optional
from tqdm import tqdm
import time


class SimpleCNN(nn.Module):
    """Simple CNN architecture for binary classification"""
    
    def __init__(self, num_classes: int = 2, dropout_rate: float = 0.3):
        super(SimpleCNN, self).__init__()
        
        # Convolutional layers
        self.conv1 = nn.Conv2d(3, 32, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm2d(32)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.bn2 = nn.BatchNorm2d(64)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1)
        self.bn3 = nn.BatchNorm2d(128)
        self.conv4 = nn.Conv2d(128, 256, kernel_size=3, padding=1)
        self.bn4 = nn.BatchNorm2d(256)
        
        # Pooling
        self.pool = nn.MaxPool2d(2, 2)
        
        # Global average pooling
        self.global_pool = nn.AdaptiveAvgPool2d((1, 1))
        
        # Fully connected layers
        self.fc1 = nn.Linear(256, 128)
        self.dropout1 = nn.Dropout(dropout_rate)
        self.fc2 = nn.Linear(128, 64)
        self.dropout2 = nn.Dropout(dropout_rate)
        self.fc3 = nn.Linear(64, 1)  # Binary output
        
    def forward(self, x):
        # Conv block 1
        x = self.pool(F.relu(self.bn1(self.conv1(x))))
        
        # Conv block 2
        x = self.pool(F.relu(self.bn2(self.conv2(x))))
        
        # Conv block 3
        x = self.pool(F.relu(self.bn3(self.conv3(x))))
        
        # Conv block 4
        x = self.pool(F.relu(self.bn4(self.conv4(x))))
        
        # Global pooling
        x = self.global_pool(x)
        x = x.view(x.size(0), -1)
        
        # Fully connected layers
        x = F.relu(self.fc1(x))
        x = self.dropout1(x)
        x = F.relu(self.fc2(x))
        x = self.dropout2(x)
        x = self.fc3(x)
        
        return x


class ResNet18Binary(nn.Module):
    """ResNet18 adapted for binary classification"""
    
    def __init__(self, pretrained: bool = True, dropout_rate: float = 0.3):
        super(ResNet18Binary, self).__init__()
        
        # Load pretrained ResNet18
        self.resnet = models.resnet18(pretrained=pretrained)
        
        # Modify the final layer for binary classification
        num_features = self.resnet.fc.in_features
        self.resnet.fc = nn.Sequential(
            nn.Dropout(dropout_rate),
            nn.Linear(num_features, 256),
            nn.ReLU(),
            nn.Dropout(dropout_rate),
            nn.Linear(256, 1)
        )
        
    def forward(self, x):
        return self.resnet(x)


class EfficientNetB0Binary(nn.Module):
    """EfficientNet-B0 adapted for binary classification"""
    
    def __init__(self, pretrained: bool = True, dropout_rate: float = 0.3):
        super(EfficientNetB0Binary, self).__init__()
        
        # Load pretrained EfficientNet-B0
        self.efficientnet = models.efficientnet_b0(pretrained=pretrained)
        
        # Modify the classifier for binary classification
        num_features = self.efficientnet.classifier[1].in_features
        self.efficientnet.classifier = nn.Sequential(
            nn.Dropout(dropout_rate),
            nn.Linear(num_features, 256),
            nn.ReLU(),
            nn.Dropout(dropout_rate),
            nn.Linear(256, 1)
        )
        
    def forward(self, x):
        return self.efficientnet(x)


def get_model(config: Dict) -> nn.Module:
    """
    Factory function to create model based on configuration
    
    Args:
        config: Configuration dictionary
    
    Returns:
        PyTorch model
    """
    model_name = config['model']['name']
    num_classes = config['model']['num_classes']
    dropout_rate = config['model']['dropout_rate']
    pretrained = config['model'].get('pretrained', False)
    
    if model_name == "SimpleCNN":
        model = SimpleCNN(num_classes=num_classes, dropout_rate=dropout_rate)
    elif model_name == "ResNet18":
        model = ResNet18Binary(pretrained=pretrained, dropout_rate=dropout_rate)
    elif model_name == "EfficientNetB0":
        model = EfficientNetB0Binary(pretrained=pretrained, dropout_rate=dropout_rate)
    else:
        raise ValueError(f"Unknown model: {model_name}")
    
    return model


class ModelTrainer:
    """Trainer class for model training and evaluation"""
    
    def __init__(self, model: nn.Module, config: Dict, device: str = 'cuda'):
        self.model = model.to(device)
        self.config = config
        self.device = device
        
        # Loss function for binary classification
        self.criterion = nn.BCEWithLogitsLoss()
        
        # Optimizer
        self.optimizer = self._get_optimizer()
        
        # Learning rate scheduler
        self.scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            self.optimizer, 
            mode='min', 
            factor=0.5, 
            patience=5
        )
        
        # Training history
        self.history = {
            'train_loss': [],
            'val_loss': [],
            'train_acc': [],
            'val_acc': []
        }
        
        # Early stopping
        self.best_val_loss = float('inf')
        self.patience_counter = 0
        
    def _get_optimizer(self):
        """Get optimizer based on configuration"""
        lr = self.config['training']['learning_rate']
        
        if self.config['training']['optimizer'] == 'adam':
            return torch.optim.Adam(self.model.parameters(), lr=lr)
        elif self.config['training']['optimizer'] == 'sgd':
            return torch.optim.SGD(self.model.parameters(), lr=lr, momentum=0.9)
        else:
            raise ValueError(f"Unknown optimizer: {self.config['training']['optimizer']}")
    
    def train_epoch(self, train_loader):
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        correct = 0
        total = 0
        
        # Progress bar for training
        pbar = tqdm(train_loader, desc='Training', leave=False)
        
        for batch_idx, (images, labels) in enumerate(pbar):
            images = images.to(self.device)
            labels = labels.to(self.device).unsqueeze(1)
            
            # Forward pass
            outputs = self.model(images)
            loss = self.criterion(outputs, labels)
            
            # Backward pass
            self.optimizer.zero_grad()
            loss.backward()
            self.optimizer.step()
            
            # Statistics
            total_loss += loss.item()
            predicted = torch.sigmoid(outputs) > 0.5
            total += labels.size(0)
            correct += (predicted == labels).sum().item()
            
            # Update progress bar
            current_acc = 100. * correct / total
            avg_loss = total_loss / (batch_idx + 1)
            pbar.set_postfix({
                'loss': f'{avg_loss:.4f}',
                'acc': f'{current_acc:.2f}%',
                'batch': f'{batch_idx+1}/{len(train_loader)}'
            })
        
        avg_loss = total_loss / len(train_loader)
        accuracy = 100. * correct / total
        
        return avg_loss, accuracy
    
    def validate(self, val_loader):
        """Validate the model"""
        self.model.eval()
        total_loss = 0
        correct = 0
        total = 0
        
        with torch.no_grad():
            for images, labels in val_loader:
                images = images.to(self.device)
                labels = labels.to(self.device).unsqueeze(1)
                
                outputs = self.model(images)
                loss = self.criterion(outputs, labels)
                
                total_loss += loss.item()
                predicted = torch.sigmoid(outputs) > 0.5
                total += labels.size(0)
                correct += (predicted == labels).sum().item()
        
        avg_loss = total_loss / len(val_loader)
        accuracy = 100. * correct / total
        
        return avg_loss, accuracy
    
    def train(self, train_loader, val_loader, epochs: Optional[int] = None):
        """Train the model"""
        if epochs is None:
            epochs = self.config['training']['epochs']
        
        print(f"Starting training for {epochs} epochs...")
        print(f"Device: {self.device}")
        
        for epoch in range(1, epochs + 1):
            # Train
            train_loss, train_acc = self.train_epoch(train_loader)
            
            # Validate
            val_loss, val_acc = self.validate(val_loader)
            
            # Update history
            self.history['train_loss'].append(train_loss)
            self.history['val_loss'].append(val_loss)
            self.history['train_acc'].append(train_acc)
            self.history['val_acc'].append(val_acc)
            
            # Learning rate scheduling
            self.scheduler.step(val_loss)
            
            # Print progress
            print(f"Epoch [{epoch}/{epochs}]")
            print(f"  Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.2f}%")
            print(f"  Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.2f}%")
            
            # Early stopping check
            if self.config['training']['early_stopping']['enabled']:
                if val_loss < self.best_val_loss:
                    self.best_val_loss = val_loss
                    self.patience_counter = 0
                    # Save best model
                    self.save_checkpoint(f"best_model_epoch_{epoch}.pth")
                else:
                    self.patience_counter += 1
                    
                if self.patience_counter >= self.config['training']['early_stopping']['patience']:
                    print(f"Early stopping triggered at epoch {epoch}")
                    break
        
        return self.history
    
    def save_checkpoint(self, filename: str):
        """Save model checkpoint"""
        checkpoint = {
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'history': self.history,
            'config': self.config
        }
        torch.save(checkpoint, filename)
        print(f"Model saved to {filename}")
    
    def load_checkpoint(self, filename: str):
        """Load model checkpoint"""
        checkpoint = torch.load(filename, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        self.history = checkpoint['history']
        print(f"Model loaded from {filename}")


def predict_batch(model: nn.Module, images: torch.Tensor, device: str = 'cuda') -> torch.Tensor:
    """
    Make predictions on a batch of images
    
    Returns:
        Tensor of probabilities (0-1 range)
    """
    model.eval()
    images = images.to(device)
    
    with torch.no_grad():
        outputs = model(images)
        probabilities = torch.sigmoid(outputs)
    
    return probabilities


if __name__ == "__main__":
    # Test model creation
    import yaml
    
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    model = get_model(config)
    print(f"Model created: {config['model']['name']}")
    print(f"Parameters: {sum(p.numel() for p in model.parameters()):,}")
    
    # Test forward pass
    dummy_input = torch.randn(2, 3, 224, 224)
    output = model(dummy_input)
    print(f"Output shape: {output.shape}")