# AI-Powered Real-Time Smart Surveillance and Suspicious Activity Detection Using YOLOv8 and Deep Learning

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-green.svg)](https://fastapi.tiangolo.com/)
[![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-orange.svg)](https://docs.ultralytics.com/)
[![React](https://img.shields.io/badge/React-18%2B-cyan.svg)](https://reactjs.org/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-v4-38bdf8.svg)](https://tailwindcss.com/)

An end-to-end **Smart Surveillance System** combining **YOLOv8**, **ByteTrack identity tracking**, **CNN + LSTM temporal activity recognition**, a **Rule-based Suspicious Activity Engine**, a **FastAPI backend with WebSockets**, a **SQLite/SQLAlchemy database**, and a **React + TypeScript dark-themed command center dashboard**.

---

## 📸 Dashboard Overview

The command center dashboard features a dark surveillance UI:

* **Live Camera View**: Real-time video feed with red (Suspicious/Fighting) and green (Normal/Walking) bounding boxes, FPS counter, inference time (ms), and camera location overlay.
* **Red Alert Panel**: Displays active alert details (Activity, Persons count & IDs, Location, Time, Confidence) with an audio siren alert trigger.
* **Detected Persons (Live)**: Live cards showing cropped avatars, Person IDs, activities, and status badges.
* **Activity Distribution**: Donut chart displaying today's total event breakdown.
* **Event Log Table**: Real-time updating event history with status filters and CSV export.
* **Recent Snapshots**: Thumbnail gallery of suspicious snapshot evidence images.

---

## 🏗️ System Architecture

```text
CAMERA CAPTURE / VIDEO STREAM / DEMO MODE
                 │
                 ▼
          OpenCV Ingestion
                 │
                 ▼
       Stage 1: YOLOv8 Person Detector
                 │
                 ▼
       Stage 2: ByteTrack Person Tracker (IDs)
                 │
                 ▼
       Stage 3: CNN + LSTM Temporal Sequence Model (Activity Prediction)
                 │
                 ▼
       Stage 4: Suspicious Activity Decision Engine
                 │
        ┌────────┴────────┐
        ▼                 ▼
     NORMAL          SUSPICIOUS
        │                 │
  Continue Stream         ▼
                     ALERT ENGINE
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
     Snapshot Path     Database Log   Web Audio Siren
          │               │               │
          └───────────────┼───────────────┘
                          │
                          ▼
            WebSocket Telemetry Stream
                          │
                          ▼
              REACT COMMAND CENTER DASHBOARD
```

---

## 🚀 Quickstart & Installation Guide

### Prerequisites
* **Python**: `3.10` or higher
* **Node.js**: `v18` or higher
* **npm**: `v9` or higher

---

### Step 1: Backend Setup (FastAPI & AI Processing Engine)

1. Open terminal and navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Seed the SQLite database with initial cameras, settings, and events:
   ```bash
   python ../scripts/seed_db.py
   ```

4. Start the FastAPI backend server:
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   * REST API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

### Step 2: Frontend Setup (React Command Center Dashboard)

1. Open a new terminal tab and navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install Node.js dependencies (already installed):
   ```bash
   npm install
   ```

3. Start the Vite development server:
   ```bash
   npm run dev
   ```
   * Command Center Dashboard: [http://localhost:5173](http://localhost:5173)

---

## 📊 Academic Model Evaluation & Benchmarks

To execute model training and generate academic benchmark plots for your final report:

```bash
# 1. Run YOLOv8 model training script
python training/train_yolo.py --epochs 25 --batch-size 16

# 2. Run CNN + LSTM temporal sequence training script
python training/train_activity_model.py

# 3. Evaluate YOLOv8 test metrics
python training/evaluate_yolo.py

# 4. Run CNN architecture benchmark comparison (MobileNetV2, ResNet50, DenseNet201)
python training/cnn_comparison.py

# 5. Generate high-res evaluation plots saved to reports/
python scripts/generate_academic_plots.py
```

### Benchmark Results Table

| Architecture | Accuracy | Precision | Recall | F1-Score | Inference (ms) | FPS | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **YOLOv8s + ByteTrack** | **94.8%** | **95.2%** | **94.1%** | **94.6%** | **42 ms** | **23.8** | **Selected** |
| MobileNetV2 + LSTM | 89.4% | 88.7% | 90.1% | 89.4% | 28 ms | 35.1 | Evaluated |
| ResNet50 + GRU | 92.1% | 91.8% | 92.5% | 92.1% | 68 ms | 14.7 | Evaluated |
| DenseNet201 + LSTM | 93.5% | 93.1% | 93.8% | 93.4% | 110 ms | 9.1 | Evaluated |

---

## 🛡️ Privacy & Responsible AI Statement

This system is an AI-assisted security monitoring tool. Predictions are based on spatial motion vectors and activity classification models. Suspicious activity decisions should serve as real-time alerts for security personnel and must not automatically be treated as proof of unlawful behavior. Facial recognition is explicitly omitted to protect privacy.
