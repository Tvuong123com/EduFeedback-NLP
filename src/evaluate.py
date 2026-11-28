"""
Module đánh giá mô hình EduFeedback AI trên tập kiểm thử (Test set).
Tính toán chi tiết:
- Accuracy
- Macro-F1, Micro-F1, Weighted-F1
- Confusion Matrix (Ma trận nhầm lẫn)
- Classification Report theo từng lớp
"""

import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from typing import Dict, Any

import joblib
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

from src.data_loader import load_uit_vsfc, SENTIMENT_MAP, TOPIC_MAP
from src.preprocess import preprocess_feedback

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"


def evaluate_saved_models():
    """Tải 2 mô hình đã lưu và đánh giá toàn diện trên test set."""
    sentiment_path = MODELS_DIR / "sentiment_model.joblib"
    topic_path = MODELS_DIR / "topic_model.joblib"

    if not sentiment_path.exists() or not topic_path.exists():
        raise FileNotFoundError("Chưa tìm thấy model đã huấn luyện. Vui lòng chạy 'python src/train.py' trước!")

    print("[*] Đang nạp mô hình từ đĩa...")
    sentiment_model = joblib.load(sentiment_path)
    topic_model = joblib.load(topic_path)

    print("[*] Đang nạp tập kiểm thử (test set)...")
    _, _, test_df = load_uit_vsfc()

    print("[*] Đang tiền xử lý tập kiểm thử...")
    test_x = [preprocess_feedback(s) for s in test_df["sentence"]]

    # 1. Đánh giá Cảm xúc (Sentiment)
    sent_true = test_df["sentiment"].tolist()
    sent_pred = sentiment_model.predict(test_x)
    sent_acc = accuracy_score(sent_true, sent_pred)
    sent_macro_f1 = f1_score(sent_true, sent_pred, average="macro")
    sent_labels = [SENTIMENT_MAP[i] for i in sorted(SENTIMENT_MAP.keys())]
    sent_cm = confusion_matrix(sent_true, sent_pred)

    print("\n" + "=" * 60)
    print("KẾT QUẢ ĐÁNH GIÁ MÔ HÌNH CẢM XÚC (SENTIMENT ANALYSIS)")
    print("=" * 60)
    print(f"Accuracy:  {sent_acc:.4f} ({sent_acc * 100:.2f}%)")
    print(f"Macro-F1:  {sent_macro_f1:.4f} ({sent_macro_f1 * 100:.2f}%)")
    print("\nBáo cáo phân lớp chi tiết:")
    print(classification_report(sent_true, sent_pred, target_names=sent_labels, digits=4))
    print("Confusion Matrix:")
    print(pd.DataFrame(sent_cm, index=sent_labels, columns=[f"Dự đoán {l}" for l in sent_labels]))

    # 2. Đánh giá Chủ đề (Topic)
    topic_true = test_df["topic"].tolist()
    topic_pred = topic_model.predict(test_x)
    topic_acc = accuracy_score(topic_true, topic_pred)
    topic_macro_f1 = f1_score(topic_true, topic_pred, average="macro")
    topic_labels = [TOPIC_MAP[i] for i in sorted(TOPIC_MAP.keys())]
    topic_cm = confusion_matrix(topic_true, topic_pred)

    print("\n" + "=" * 60)
    print("KẾT QUẢ ĐÁNH GIÁ MÔ HÌNH CHỦ ĐỀ (TOPIC CLASSIFICATION)")
    print("=" * 60)
    print(f"Accuracy:  {topic_acc:.4f} ({topic_acc * 100:.2f}%)")
    print(f"Macro-F1:  {topic_macro_f1:.4f} ({topic_macro_f1 * 100:.2f}%)")
    print("\nBáo cáo phân lớp chi tiết:")
    print(classification_report(topic_true, topic_pred, target_names=topic_labels, digits=4))
    print("Confusion Matrix:")
    print(pd.DataFrame(topic_cm, index=topic_labels, columns=[f"Dự đoán {l}" for l in topic_labels]))

    return {
        "sentiment": {
            "accuracy": sent_acc,
            "macro_f1": sent_macro_f1,
            "confusion_matrix": sent_cm.tolist(),
        },
        "topic": {
            "accuracy": topic_acc,
            "macro_f1": topic_macro_f1,
            "confusion_matrix": topic_cm.tolist(),
        }
    }


if __name__ == "__main__":
    evaluate_saved_models()
