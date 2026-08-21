import os
import argparse
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("train_yolo")

def train_yolo(
    data_yaml: str = "datasets/violence_dataset/data.yaml",
    model_name: str = "yolov8s.pt",
    epochs: int = 25,
    batch_size: int = 16,
    img_size: int = 640,
    lr: float = 0.01,
    device: str = "cpu"
):
    """
    Configurable YOLOv8s Training Pipeline script for Violence & Person Detection.
    Reference configuration:
    - Model: YOLOv8s
    - Dataset: 2,834 Images (1,969 train, 575 val, 290 test)
    - Epochs: 25
    - Batch Size: 16
    """
    logger.info("Initializing YOLOv8 Training...")
    logger.info(f"Model: {model_name} | Epochs: {epochs} | Batch Size: {batch_size} | ImgSize: {img_size}")

    try:
        from ultralytics import YOLO
        model = YOLO(model_name)

        if not os.path.exists(data_yaml):
            logger.warning(f"Dataset YAML {data_yaml} not found. Creating placeholder YAML structure...")
            os.makedirs(os.path.dirname(data_yaml), exist_ok=True)
            with open(data_yaml, "w") as f:
                f.write("""path: ../datasets/violence_dataset
train: images/train
val: images/val
test: images/test

names:
  0: person
  1: fighting
""")

        results = model.train(
            data=data_yaml,
            epochs=epochs,
            batch=batch_size,
            imgsz=img_size,
            lr0=lr,
            device=device,
            name="yolov8s_violence_run",
            project="runs/detect"
        )

        logger.info("YOLOv8 Training completed successfully. Best weights saved to runs/detect/yolov8s_violence_run/weights/best.pt")
        return results

    except Exception as e:
        logger.error(f"Training failed: {e}")
        return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train YOLOv8 for Violence Detection")
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--img-size", type=int, default=640)
    args = parser.parse_args()

    train_yolo(epochs=args.epochs, batch_size=args.batch_size, img_size=args.img_size)
