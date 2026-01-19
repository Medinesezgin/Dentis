# Dental Caries Detection System

A simple yet effective machine learning pipeline for detecting dental caries (cavities) in dental X-ray images using PyTorch.

## Overview

This system converts YOLO-format object detection annotations into a binary classification task (caries vs. no caries) and provides a complete training and evaluation pipeline.


<img width="1918" height="1027" alt="image" src="https://github.com/user-attachments/assets/d92e4a3a-0f09-4a9b-bcf2-c59c90cf041b" />
<img width="1918" height="1024" alt="image" src="https://github.com/user-attachments/assets/32664a98-c366-4492-a633-1a312d3d31be" />
<img width="1919" height="1032" alt="image" src="https://github.com/user-attachments/assets/42b2af54-7c75-44d2-986d-1e43557b26eb" />
<img width="1918" height="1027" alt="image" src="https://github.com/user-attachments/assets/dd208ded-b160-458b-bfc1-28d30ccae2dd" />
<img width="1919" height="1026" alt="image" src="https://github.com/user-attachments/assets/7b0f3c70-07e6-4b78-bf31-d9e205e55d33" />
<img width="1914" height="1025" alt="image" src="https://github.com/user-attachments/assets/0bb2087a-2875-4e97-ace5-7d99e1b1e345" />






## Project Structure

```
.
├── config.yaml           # Configuration file
├── data_preprocessing.py # Data loading and augmentation
├── ml_models.py         # Model architectures (SimpleCNN, ResNet18, EfficientNet)
├── simple_reporting.py  # Evaluation metrics and visualizations
├── main.py              # Main training/evaluation script
├── requirements.txt     # Python dependencies
└── caries_yolo/         # Dataset directory (expected structure)
    ├── train/
    │   ├── images/
    │   └── labels/
    ├── valid/
    │   ├── images/
    │   └── labels/
    └── test/
        ├── images/
        └── labels/
```

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Organize your dataset in the YOLO format structure shown above.

## Dataset Format

- **Images**: Dental X-ray images in common formats (jpg, png, etc.)
- **Labels**: YOLO format text files with bounding boxes
  - Format: `class_id x_center y_center width height` (normalized coordinates)
  - For this binary classification, any image with annotations is considered "caries positive"

## Usage

### Quick Test
Verify your setup:
```bash
python main.py --mode test
```

### Training and Evaluation
Train a new model and evaluate it:
```bash
python main.py --mode both --config config.yaml
```

### Training Only
```bash
python main.py --mode train --config config.yaml
```

### Evaluation Only
Evaluate an existing model:
```bash
python main.py --mode evaluate --checkpoint saved_models/best_model.pth
```

## Configuration

Edit `config.yaml` to customize:
- **Data paths**: Point to your dataset location
- **Model selection**: SimpleCNN, ResNet18, or EfficientNetB0
- **Training parameters**: Batch size, learning rate, epochs
- **Augmentation settings**: Rotation, brightness, flipping
- **Evaluation metrics**: Confidence threshold, metrics to compute

### Key Configuration Options

```yaml
model:
  name: "SimpleCNN"        # Model architecture
  dropout_rate: 0.3        # Dropout for regularization

training:
  batch_size: 16           # Batch size
  epochs: 50               # Training epochs
  learning_rate: 0.001     # Initial learning rate

preprocessing:
  image_size: 224          # Input image size
  augmentation:
    enabled: true          # Enable data augmentation
```

## Models Available

1. **SimpleCNN**: Custom lightweight CNN architecture
   - Good for quick experiments
   - Fewer parameters, faster training

2. **ResNet18**: Transfer learning with ResNet-18
   - Better performance with pre-trained weights
   - Recommended for smaller datasets

3. **EfficientNetB0**: State-of-the-art efficient architecture
   - Best accuracy potential
   - More computationally intensive

## Output Files

After training/evaluation, the system generates:

### Models (`saved_models/`)
- `final_model.pth`: Final trained model
- `best_model_epoch_X.pth`: Best model during training

### Reports (`reports/`)
- `evaluation_report.txt`: Detailed text report with metrics
- `results.json`: Results in JSON format for further analysis

### Visualizations (`plots/`)
- `confusion_matrix.png`: Confusion matrix heatmap
- `roc_curve.png`: ROC curve with AUC score
- `training_history.png`: Loss and accuracy curves
- `prediction_distribution.png`: Distribution of prediction probabilities

## Performance Metrics

The system evaluates models using:
- **Accuracy**: Overall correct predictions
- **Precision**: True positives / (True positives + False positives)
- **Recall (Sensitivity)**: True positives / (True positives + False negatives)
- **F1-Score**: Harmonic mean of precision and recall
- **AUC-ROC**: Area under the ROC curve

## Tips for Better Performance

1. **Data Quality**: Ensure clear, well-annotated X-ray images
2. **Class Balance**: Address imbalanced datasets with weighted loss or oversampling
3. **Augmentation**: Enable augmentation for small datasets
4. **Transfer Learning**: Use pre-trained models (ResNet18/EfficientNet) for better results
5. **Hyperparameter Tuning**: Experiment with learning rate, batch size, and dropout
6. **Early Stopping**: Prevents overfitting by monitoring validation loss

## Troubleshooting

- **CUDA out of memory**: Reduce batch size in config.yaml
- **Poor performance**: Try transfer learning models or increase epochs
- **Class imbalance**: Check dataset balance and consider weighted loss
- **Slow training**: Reduce image size or use SimpleCNN

## Future Improvements

- Multi-class classification (different types of dental conditions)
- Segmentation masks for precise caries localization
- Ensemble methods for improved accuracy
- Web interface for easy deployment
- DICOM file support

## License

This project is provided as-is for educational and research purposes.
