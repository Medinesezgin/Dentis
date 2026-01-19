import torch
import torch.nn.functional as F
import cv2
import numpy as np
import albumentations as A
from albumentations.pytorch import ToTensorV2
from ml_models import SimpleCNN  # Senin model sınıfın
import argparse
import os

# Sınıf isimlerini projene göre ayarla
CLASS_NAMES = ["No Caries", "Caries"]

def load_model(model_path, device):
    model = SimpleCNN(num_classes=len(CLASS_NAMES))
    state = torch.load(model_path, map_location=device)
    
    # Eğer state_dict içinde "model_state_dict" gibi bir key varsa ona göre ayarla:
    if isinstance(state, dict) and "model_state_dict" in state:
        model.load_state_dict(state["model_state_dict"])
    else:
        model.load_state_dict(state)
    
    model.to(device)
    model.eval()
    return model

def get_transform():
    # Eğitimde kullandığın en temel preprocess’i burada kullan
    return A.Compose([
        A.Resize(224, 224),
        A.Normalize(mean=(0.5, 0.5, 0.5), std=(0.5, 0.5, 0.5)),
        ToTensorV2()
    ])

def predict_image(model, image_path, device):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Görüntü bulunamadı: {image_path}")

    # OpenCV ile oku (BGR → RGB)
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Görüntü okunamadı: {image_path}")
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    transform = get_transform()
    transformed = transform(image=img)
    tensor = transformed["image"].unsqueeze(0).to(device)  # [1, C, H, W]

    with torch.no_grad():
        outputs = model(tensor)
        probs = F.softmax(outputs, dim=1).cpu().numpy()[0]

    pred_idx = int(np.argmax(probs))
    pred_class = CLASS_NAMES[pred_idx]
    pred_conf = probs[pred_idx]

    return pred_class, pred_conf, probs

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image_path", type=str, required=True,
                        help="Tahmin yapılacak X-ray yolu")
    parser.add_argument("--model_path", type=str, default="saved_models/final_model.pth",
                        help="Eğitilmiş model dosyası")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    model = load_model(args.model_path, device)
    pred_class, pred_conf, probs = predict_image(model, args.image_path, device)

    print("====================================")
    print(f"Görüntü: {args.image_path}")
    print(f"Tahmin edilen sınıf: {pred_class}")
    print(f"Güven skoru: {pred_conf*100:.2f}%")
    print("Sınıf olasılıkları:")
    for idx, p in enumerate(probs):
        print(f"  {CLASS_NAMES[idx]}: {p*100:.2f}%")
    print("====================================")

if __name__ == "__main__":
    main()
