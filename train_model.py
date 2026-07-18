import os
import shutil
import random
from ultralytics import YOLO

# Configuration
SOURCE_DIR = 'carsdataset'
DATASET_DIR = 'training_data'
MODEL_NAME = 'yolov8n-cls.pt'
OUTPUT_MODEL = 'ambulance_classifier.pt'

def prepare_data():
    """Organizes images into train/val folders for YOLOv8 classification."""
    print("Preparing dataset for training...")
    if os.path.exists(DATASET_DIR):
        shutil.rmtree(DATASET_DIR)
    
    for split in ['train', 'val']:
        for cls in ['ambulance', 'noambulance']:
            os.makedirs(os.path.join(DATASET_DIR, split, cls), exist_ok=True)
    
    for cls in ['ambulance', 'noambulance']:
        src_path = os.path.join(SOURCE_DIR, cls)
        images = [f for f in os.listdir(src_path) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        random.shuffle(images)
        
        split_point = int(len(images) * 0.8) # 80% train, 20% val
        train_imgs = images[:split_point]
        val_imgs = images[split_point:]
        
        for img in train_imgs:
            shutil.copy(os.path.join(src_path, img), os.path.join(DATASET_DIR, 'train', cls, img))
        for img in val_imgs:
            shutil.copy(os.path.join(src_path, img), os.path.join(DATASET_DIR, 'val', cls, img))
            
    print(f"Preparation complete. Data stored in '{DATASET_DIR}'.")

def train_model():
    """Trains the YOLOv8-cls model."""
    print(f"Loading base model: {MODEL_NAME}")
    model = YOLO(MODEL_NAME)
    
    print("Starting training (25 epochs)...")
    results = model.train(data=DATASET_DIR, epochs=25, imgsz=224, verbose=True)
    
    # Save the best model to the root directory
    best_model_path = os.path.join(results.save_dir, 'weights', 'best.pt')
    if os.path.exists(best_model_path):
        shutil.copy(best_model_path, OUTPUT_MODEL)
        print(f"Training successful! Model saved as '{OUTPUT_MODEL}'.")
    else:
        print("Error: best.pt not found after training.")

if __name__ == "__main__":
    prepare_data()
    train_model()
