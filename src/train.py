"""
Module huấn luyện mô hình EduFeedback AI trên bộ dữ liệu UIT-VSFC.
Huấn luyện 2 mô hình độc lập:
1. sentiment_model.joblib (Cảm xúc: 0-Tiêu cực, 1-Trung lập, 2-Tích cực)
2. topic_model.joblib (Chủ đề: 0-Giảng viên, 1-Chương trình, 2-Cơ sở vật chất, 3-Khác)

Pipeline: TfidfVectorizer(ngram_range=(1, 2), max_features=10000) kết hợp LinearSVC / LogisticRegression.
"""

import os
import sys
import json
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from typing import Dict, Any, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score, classification_report

from src.data_loader import load_uit_vsfc, SENTIMENT_MAP, TOPIC_MAP
from src.preprocess import preprocess_feedback

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def build_pipeline(classifier_type: str = "calibrated_linearsvc") -> Pipeline:
    """
    Xây dựng pipeline NLP: TfidfVectorizer (1, 2)-grams + Classifier.
    - 'calibrated_linearsvc': LinearSVC kết hợp CalibratedClassifierCV để vừa đạt độ chính xác cao vừa hỗ trợ predict_proba.
    - 'logistic_regression': LogisticRegression với class_weight='balanced'.
    - 'linearsvc': LinearSVC thuần túy.
    """
    tfidf = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=10000,
        sublinear_tf=True,
    )

    if classifier_type == "calibrated_linearsvc":
        base_svc = LinearSVC(
            C=1.0,
            class_weight="balanced",
            random_state=42,
            dual="auto",
            max_iter=3000
        )
        clf = CalibratedClassifierCV(estimator=base_svc, cv=3)
    elif classifier_type == "logistic_regression":
        clf = LogisticRegression(
            C=2.0,
            class_weight="balanced",
            random_state=42,
            max_iter=1000,
            solver="lbfgs"
        )
    elif classifier_type == "linearsvc":
        clf = LinearSVC(
            C=1.0,
            class_weight="balanced",
            random_state=42,
            dual="auto",
            max_iter=3000
        )
    else:
        raise ValueError(f"Loại classifier không hợp lệ: {classifier_type}")

    return Pipeline([
        ("tfidf", tfidf),
        ("clf", clf),
    ])


def train_and_evaluate_task(
    task_name: str,
    train_x: list,
    train_y: list,
    val_x: list,
    val_y: list,
    test_x: list,
    test_y: list,
    label_map: Dict[int, str],
    classifier_type: str = "calibrated_linearsvc"
) -> Tuple[Pipeline, Dict[str, Any]]:
    """Huấn luyện và đánh giá trên một tác vụ (sentiment hoặc topic)."""
    print(f"\n=======================================================")
    print(f"[*] Bắt đầu huấn luyện tác vụ: {task_name.upper()} ({classifier_type})")
    print(f"=======================================================")

    pipeline = build_pipeline(classifier_type=classifier_type)

    start_time = time.time()
    pipeline.fit(train_x, train_y)
    train_time = time.time() - start_time
    print(f"[+] Huấn luyện xong trong {train_time:.2f}s")

    # Đánh giá trên Validation
    val_preds = pipeline.predict(val_x)
    val_acc = accuracy_score(val_y, val_preds)
    val_macro_f1 = f1_score(val_y, val_preds, average="macro")

    # Đánh giá trên Test
    test_preds = pipeline.predict(test_x)
    test_acc = accuracy_score(test_y, test_preds)
    test_macro_f1 = f1_score(test_y, test_preds, average="macro")
    test_report = classification_report(
        test_y,
        test_preds,
        target_names=[label_map[i] for i in sorted(label_map.keys())],
        digits=4,
        output_dict=True
    )

    print(f"\n--- KẾT QUẢ TÁC VỤ {task_name.upper()} ---")
    print(f"Validation: Accuracy = {val_acc:.4f} | Macro-F1 = {val_macro_f1:.4f}")
    print(f"Test Set:   Accuracy = {test_acc:.4f} | Macro-F1 = {test_macro_f1:.4f}")
    print("\nChi tiết báo cáo phân lớp trên Test set:")
    print(classification_report(
        test_y,
        test_preds,
        target_names=[label_map[i] for i in sorted(label_map.keys())],
        digits=4
    ))

    metrics = {
        "task": task_name,
        "classifier_type": classifier_type,
        "train_time_sec": round(train_time, 2),
        "val_accuracy": round(float(val_acc), 4),
        "val_macro_f1": round(float(val_macro_f1), 4),
        "test_accuracy": round(float(test_acc), 4),
        "test_macro_f1": round(float(test_macro_f1), 4),
        "classification_report": test_report,
    }

    return pipeline, metrics


def run_training_pipeline(force_download: bool = False, classifier_type: str = "calibrated_linearsvc"):
    """Thực thi toàn bộ pipeline huấn luyện cho cả 2 tác vụ Cảm xúc & Chủ đề."""
    # 1. Tải dữ liệu
    train_df, val_df, test_df = load_uit_vsfc(force_download=force_download)

    # 2. Tiền xử lý văn bản
    print("\n[*] Đang áp dụng tiền xử lý (preprocess_feedback) cho các tập dữ liệu...")
    start_p = time.time()
    train_x = [preprocess_feedback(s) for s in train_df["sentence"]]
    val_x = [preprocess_feedback(s) for s in val_df["sentence"]]
    test_x = [preprocess_feedback(s) for s in test_df["sentence"]]
    print(f"[+] Hoàn tất tiền xử lý toàn bộ dữ liệu trong {time.time() - start_p:.2f}s")

    # 3. Huấn luyện Sentiment Model
    sentiment_model, sentiment_metrics = train_and_evaluate_task(
        task_name="sentiment",
        train_x=train_x,
        train_y=train_df["sentiment"].tolist(),
        val_x=val_x,
        val_y=val_df["sentiment"].tolist(),
        test_x=test_x,
        test_y=test_df["sentiment"].tolist(),
        label_map=SENTIMENT_MAP,
        classifier_type=classifier_type
    )

    sentiment_path = MODELS_DIR / "sentiment_model.joblib"
    joblib.dump(sentiment_model, sentiment_path)
    print(f"[+] Đã lưu sentiment_model tại: {sentiment_path}")

    # 4. Huấn luyện Topic Model
    topic_model, topic_metrics = train_and_evaluate_task(
        task_name="topic",
        train_x=train_x,
        train_y=train_df["topic"].tolist(),
        val_x=val_x,
        val_y=val_df["topic"].tolist(),
        test_x=test_x,
        test_y=test_df["topic"].tolist(),
        label_map=TOPIC_MAP,
        classifier_type=classifier_type
    )

    topic_path = MODELS_DIR / "topic_model.joblib"
    joblib.dump(topic_model, topic_path)
    print(f"[+] Đã lưu topic_model tại: {topic_path}")

    # 5. Lưu báo cáo metrics tổng hợp
    summary_metrics = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sentiment_metrics": sentiment_metrics,
        "topic_metrics": topic_metrics,
    }
    metrics_path = MODELS_DIR / "metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(summary_metrics, f, ensure_ascii=False, indent=2)
    print(f"[+] Đã lưu báo cáo đánh giá tại: {metrics_path}")

    return sentiment_model, topic_model, summary_metrics


if __name__ == "__main__":
    run_training_pipeline()
