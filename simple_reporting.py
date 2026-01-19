"""
Simple reporting module for dental caries detection
Generates evaluation metrics and visualizations
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve, confusion_matrix, classification_report
)
import torch
from typing import Dict, List, Tuple, Optional
from datetime import datetime


class Reporter:
    """Generate reports and visualizations for model evaluation"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.results = {}
        
        # Create output directories
        self.reports_dir = config['output']['reports_dir']
        self.plots_dir = config['output']['plots_dir']
        
        os.makedirs(self.reports_dir, exist_ok=True)
        os.makedirs(self.plots_dir, exist_ok=True)
        
    def evaluate_model(self, model, test_loader, device: str = 'cuda') -> Dict:
        """
        Evaluate model on test set
        
        Returns:
            Dictionary with evaluation metrics
        """
        model.eval()
        all_predictions = []
        all_probabilities = []
        all_labels = []
        
        print("Evaluating model on test set...")
        
        with torch.no_grad():
            for images, labels in test_loader:
                images = images.to(device)
                labels = labels.numpy()
                
                outputs = model(images)
                probabilities = torch.sigmoid(outputs).cpu().numpy().squeeze()
                predictions = (probabilities > self.config['evaluation']['confidence_threshold']).astype(int)
                
                all_predictions.extend(predictions)
                all_probabilities.extend(probabilities)
                all_labels.extend(labels)
        
        # Convert to numpy arrays
        y_true = np.array(all_labels)
        y_pred = np.array(all_predictions)
        y_prob = np.array(all_probabilities)
        
        # Calculate metrics
        metrics = {
            'accuracy': accuracy_score(y_true, y_pred),
            'precision': precision_score(y_true, y_pred, zero_division=0),
            'recall': recall_score(y_true, y_pred, zero_division=0),
            'f1_score': f1_score(y_true, y_pred, zero_division=0),
            'auc_roc': roc_auc_score(y_true, y_prob) if len(np.unique(y_true)) > 1 else 0.0,
            'total_samples': len(y_true),
            'positive_samples': int(np.sum(y_true)),
            'negative_samples': int(np.sum(1 - y_true)),
            'predicted_positive': int(np.sum(y_pred)),
            'predicted_negative': int(np.sum(1 - y_pred))
        }
        
        # Store for later use
        self.results = {
            'metrics': metrics,
            'y_true': y_true,
            'y_pred': y_pred,
            'y_prob': y_prob
        }
        
        return metrics
    
    def plot_confusion_matrix(self):
        """Plot and save confusion matrix"""
        if 'y_true' not in self.results:
            print("No results to plot. Run evaluate_model first.")
            return
        
        cm = confusion_matrix(self.results['y_true'], self.results['y_pred'])
        
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                    xticklabels=['No Caries', 'Caries'],
                    yticklabels=['No Caries', 'Caries'])
        plt.title('Confusion Matrix - Dental Caries Detection')
        plt.ylabel('True Label')
        plt.xlabel('Predicted Label')
        
        # Add percentage annotations
        cm_norm = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis] * 100
        for i in range(2):
            for j in range(2):
                plt.text(j + 0.5, i + 0.7, f'({cm_norm[i, j]:.1f}%)',
                        ha='center', va='center', color='gray', fontsize=10)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.plots_dir, 'confusion_matrix.png'), dpi=300, bbox_inches='tight')
        plt.close()
        print(f"Confusion matrix saved to {self.plots_dir}/confusion_matrix.png")
    
    def plot_roc_curve(self):
        """Plot and save ROC curve"""
        if 'y_true' not in self.results or len(np.unique(self.results['y_true'])) < 2:
            print("Cannot plot ROC curve - need both classes in test set")
            return
        
        fpr, tpr, thresholds = roc_curve(self.results['y_true'], self.results['y_prob'])
        auc = self.results['metrics']['auc_roc']
        
        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, color='darkorange', lw=2, 
                label=f'ROC Curve (AUC = {auc:.3f})')
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--', 
                label='Random Classifier')
        
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title('ROC Curve - Dental Caries Detection')
        plt.legend(loc="lower right")
        plt.grid(alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.plots_dir, 'roc_curve.png'), dpi=300, bbox_inches='tight')
        plt.close()
        print(f"ROC curve saved to {self.plots_dir}/roc_curve.png")
    
    def plot_training_history(self, history: Dict):
        """Plot training history (loss and accuracy)"""
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        
        # Plot loss
        axes[0].plot(history['train_loss'], label='Train Loss', linewidth=2)
        axes[0].plot(history['val_loss'], label='Validation Loss', linewidth=2)
        axes[0].set_xlabel('Epoch')
        axes[0].set_ylabel('Loss')
        axes[0].set_title('Training and Validation Loss')
        axes[0].legend()
        axes[0].grid(alpha=0.3)
        
        # Plot accuracy
        axes[1].plot(history['train_acc'], label='Train Accuracy', linewidth=2)
        axes[1].plot(history['val_acc'], label='Validation Accuracy', linewidth=2)
        axes[1].set_xlabel('Epoch')
        axes[1].set_ylabel('Accuracy (%)')
        axes[1].set_title('Training and Validation Accuracy')
        axes[1].legend()
        axes[1].grid(alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.plots_dir, 'training_history.png'), dpi=300, bbox_inches='tight')
        plt.close()
        print(f"Training history plot saved to {self.plots_dir}/training_history.png")
    
    def plot_prediction_distribution(self):
        """Plot distribution of prediction probabilities"""
        if 'y_prob' not in self.results:
            print("No results to plot. Run evaluate_model first.")
            return
        
        plt.figure(figsize=(10, 6))
        
        # Separate probabilities by true class
        no_caries_probs = self.results['y_prob'][self.results['y_true'] == 0]
        caries_probs = self.results['y_prob'][self.results['y_true'] == 1]
        
        # Plot histograms
        plt.hist(no_caries_probs, bins=30, alpha=0.5, label='No Caries (True)', 
                color='blue', edgecolor='black')
        plt.hist(caries_probs, bins=30, alpha=0.5, label='Caries (True)', 
                color='red', edgecolor='black')
        
        # Add threshold line
        threshold = self.config['evaluation']['confidence_threshold']
        plt.axvline(x=threshold, color='green', linestyle='--', linewidth=2,
                   label=f'Threshold ({threshold})')
        
        plt.xlabel('Predicted Probability of Caries')
        plt.ylabel('Frequency')
        plt.title('Distribution of Prediction Probabilities')
        plt.legend()
        plt.grid(alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.plots_dir, 'prediction_distribution.png'), 
                   dpi=300, bbox_inches='tight')
        plt.close()
        print(f"Prediction distribution saved to {self.plots_dir}/prediction_distribution.png")
    
    def generate_text_report(self):
        """Generate detailed text report"""
        if 'metrics' not in self.results:
            print("No results to report. Run evaluate_model first.")
            return
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report_lines = [
            "=" * 60,
            "DENTAL CARIES DETECTION - MODEL EVALUATION REPORT",
            "=" * 60,
            f"Generated: {timestamp}",
            "",
            "MODEL CONFIGURATION:",
            "-" * 40,
            f"Model Type: {self.config['model']['name']}",
            f"Image Size: {self.config['preprocessing']['image_size']}x{self.config['preprocessing']['image_size']}",
            f"Batch Size: {self.config['training']['batch_size']}",
            f"Learning Rate: {self.config['training']['learning_rate']}",
            f"Confidence Threshold: {self.config['evaluation']['confidence_threshold']}",
            "",
            "DATASET SUMMARY:",
            "-" * 40,
            f"Total Test Samples: {self.results['metrics']['total_samples']}",
            f"Positive Samples (Caries): {self.results['metrics']['positive_samples']}",
            f"Negative Samples (No Caries): {self.results['metrics']['negative_samples']}",
            f"Class Balance: {self.results['metrics']['positive_samples']/self.results['metrics']['total_samples']*100:.1f}% positive",
            "",
            "PERFORMANCE METRICS:",
            "-" * 40,
            f"Accuracy: {self.results['metrics']['accuracy']*100:.2f}%",
            f"Precision: {self.results['metrics']['precision']*100:.2f}%",
            f"Recall (Sensitivity): {self.results['metrics']['recall']*100:.2f}%",
            f"F1-Score: {self.results['metrics']['f1_score']*100:.2f}%",
            f"AUC-ROC: {self.results['metrics']['auc_roc']:.4f}",
            "",
            "PREDICTIONS SUMMARY:",
            "-" * 40,
            f"Predicted Positive: {self.results['metrics']['predicted_positive']}",
            f"Predicted Negative: {self.results['metrics']['predicted_negative']}",
            "",
            "CONFUSION MATRIX:",
            "-" * 40
        ]
        
        # Add confusion matrix
        cm = confusion_matrix(self.results['y_true'], self.results['y_pred'])
        report_lines.extend([
            "              Predicted",
            "              No Caries  Caries",
            f"True No Caries    {cm[0, 0]:4d}    {cm[0, 1]:4d}",
            f"True Caries       {cm[1, 0]:4d}    {cm[1, 1]:4d}",
            "",
            "DETAILED CLASSIFICATION REPORT:",
            "-" * 40
        ])
        
        # Add classification report
        class_report = classification_report(
            self.results['y_true'], 
            self.results['y_pred'],
            target_names=['No Caries', 'Caries']
        )
        report_lines.append(class_report)
        
        # Save report
        report_path = os.path.join(self.reports_dir, 'evaluation_report.txt')
        with open(report_path, 'w') as f:
            f.write('\n'.join(report_lines))
        
        print(f"Text report saved to {report_path}")
        
        # Also print to console
        print("\n" + "\n".join(report_lines))
    
    def save_results_json(self):
        """Save results as JSON for later analysis"""
        if 'metrics' not in self.results:
            print("No results to save. Run evaluate_model first.")
            return
        
        # Prepare data for JSON serialization
        json_results = {
            'timestamp': datetime.now().isoformat(),
            'config': {
                'model': self.config['model'],
                'preprocessing': self.config['preprocessing'],
                'training': self.config['training'],
                'evaluation': self.config['evaluation']
            },
            'metrics': self.results['metrics'],
            'predictions': {
                'y_true': self.results['y_true'].tolist(),
                'y_pred': self.results['y_pred'].tolist(),
                'y_prob': self.results['y_prob'].tolist()
            }
        }
        
        json_path = os.path.join(self.reports_dir, 'results.json')
        with open(json_path, 'w') as f:
            json.dump(json_results, f, indent=2)
        
        print(f"Results JSON saved to {json_path}")
    
    def generate_full_report(self, model, test_loader, history: Optional[Dict] = None, 
                           device: str = 'cuda'):
        """
        Generate complete evaluation report with all visualizations
        
        Args:
            model: Trained model
            test_loader: Test data loader
            history: Training history dictionary
            device: Device to run evaluation on
        """
        print("\n" + "="*60)
        print("GENERATING COMPREHENSIVE EVALUATION REPORT")
        print("="*60 + "\n")
        
        # Evaluate model
        metrics = self.evaluate_model(model, test_loader, device)
        
        # Generate all visualizations and reports
        self.plot_confusion_matrix()
        self.plot_roc_curve()
        self.plot_prediction_distribution()
        
        if history:
            self.plot_training_history(history)
        
        self.generate_text_report()
        self.save_results_json()
        
        print("\n" + "="*60)
        print("REPORT GENERATION COMPLETE")
        print(f"Reports saved to: {self.reports_dir}")
        print(f"Plots saved to: {self.plots_dir}")
        print("="*60)
        
        return metrics


if __name__ == "__main__":
    # Test reporting functionality
    import yaml
    
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    reporter = Reporter(config)
    print("Reporter initialized successfully!")
    print(f"Reports will be saved to: {reporter.reports_dir}")
    print(f"Plots will be saved to: {reporter.plots_dir}")