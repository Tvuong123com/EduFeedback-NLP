"""
Module tải và quản lý dữ liệu UIT-VSFC (Vietnamese Students' Feedback Corpus)
Nguồn: uitnlp/vietnamese_students_feedback (IEEE KSE 2018)
"""

import os
import time
from pathlib import Path
from typing import Dict, Tuple, Optional
import pandas as pd
import requests

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Nhãn Cảm xúc (Sentiment)
SENTIMENT_MAP = {
    0: "Tiêu cực",
    1: "Trung lập",
    2: "Tích cực",
}

SENTIMENT_COLORS = {
    0: "#EF4444",  # Đỏ
    1: "#F59E0B",  # Vàng
    2: "#10B981",  # Xanh lá
}

# Nhãn Chủ đề (Topic)
TOPIC_MAP = {
    0: "Giảng viên",
    1: "Chương trình",
    2: "Cơ sở vật chất",
    3: "Khác",
}

TOPIC_COLORS = {
    0: "#3B82F6",  # Xanh dương
    1: "#8B5CF6",  # Tím
    2: "#EC4899",  # Hồng đậm
    3: "#6B7280",  # Xám
}

# Google Drive URLs được chỉ định trong repo Hugging Face uitnlp/vietnamese_students_feedback
HF_SOURCE_URLS = {
    "train": {
        "sentences": "https://drive.google.com/uc?id=1nzak5OkrheRV1ltOGCXkT671bmjODLhP&export=download",
        "sentiments": "https://drive.google.com/uc?id=1ye-gOZIBqXdKOoi_YxvpT6FeRNmViPPv&export=download",
        "topics": "https://drive.google.com/uc?id=14MuDtwMnNOcr4z_8KdpxprjbwaQ7lJ_C&export=download",
    },
    "val": {
        "sentences": "https://drive.google.com/uc?id=1sMJSR3oRfPc3fe1gK-V3W5F24tov_517&export=download",
        "sentiments": "https://drive.google.com/uc?id=1GiY1AOp41dLXIIkgES4422AuDwmbUseL&export=download",
        "topics": "https://drive.google.com/uc?id=1DwLgDEaFWQe8mOd7EpF-xqMEbDLfdT-W&export=download",
    },
    "test": {
        "sentences": "https://drive.google.com/uc?id=1aNMOeZZbNwSRkjyCWAGtNCMa3YrshR-n&export=download",
        "sentiments": "https://drive.google.com/uc?id=1vkQS5gI0is4ACU58-AbWusnemw7KZNfO&export=download",
        "topics": "https://drive.google.com/uc?id=1_ArMpDguVsbUGl-xSMkTF_p5KpZrmpSB&export=download",
    },
}


def _download_text_with_retry(session: requests.Session, url: str, name: str, max_retries: int = 5) -> str:
    """Tải nội dung text từ Google Drive với cơ chế thử lại (exponential backoff)."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    for attempt in range(1, max_retries + 1):
        try:
            resp = session.get(url, headers=headers, timeout=60)
            if resp.status_code == 200 and not resp.text.strip().startswith("<html"):
                return resp.text
            print(f"    [!] Tải '{name}' thất bại (status={resp.status_code}), thử lại lần {attempt}/{max_retries}...")
        except Exception as e:
            print(f"    [!] Lỗi kết nối '{name}': {e}, thử lại lần {attempt}/{max_retries}...")
        time.sleep(attempt * 2)
    raise RuntimeError(f"Không thể tải file '{name}' từ URL: {url}")


def download_split_data(split: str, target_dir: Path, session: Optional[requests.Session] = None) -> pd.DataFrame:
    """Tải và parse một split (train / val / test) từ source URLs."""
    urls = HF_SOURCE_URLS[split]
    target_dir.mkdir(parents=True, exist_ok=True)
    if session is None:
        session = requests.Session()

    print(f"[*] Đang tải dữ liệu split '{split}'...")
    sentences_text = _download_text_with_retry(session, urls["sentences"], f"{split}_sentences")
    time.sleep(1)
    sentiments_text = _download_text_with_retry(session, urls["sentiments"], f"{split}_sentiments")
    time.sleep(1)
    topics_text = _download_text_with_retry(session, urls["topics"], f"{split}_topics")
    time.sleep(1)

    sentences = [line.strip() for line in sentences_text.strip().split("\n")]
    sentiments = [int(line.strip()) for line in sentiments_text.strip().split("\n")]
    topics = [int(line.strip()) for line in topics_text.strip().split("\n")]

    if not (len(sentences) == len(sentiments) == len(topics)):
        raise ValueError(
            f"Kích thước không khớp ở split {split}: {len(sentences)} sentences, "
            f"{len(sentiments)} sentiments, {len(topics)} topics"
        )

    df = pd.DataFrame({
        "sentence": sentences,
        "sentiment": sentiments,
        "topic": topics,
        "sentiment_label": [SENTIMENT_MAP[s] for s in sentiments],
        "topic_label": [TOPIC_MAP[t] for t in topics],
        "split": split,
    })

    # Lưu bản copy CSV của split
    csv_path = target_dir / f"{split}.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"[+] Đã lưu {split} ({len(df):,} dòng) tại {csv_path}")
    return df


def load_uit_vsfc(force_download: bool = False) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Tải hoặc nạp 3 tập dữ liệu (train_df, val_df, test_df) của bộ dữ liệu UIT-VSFC.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    train_path = DATA_DIR / "train.csv"
    val_path = DATA_DIR / "val.csv"
    test_path = DATA_DIR / "test.csv"
    full_path = DATA_DIR / "uit_vsfc_full.csv"

    if (
        not force_download
        and train_path.exists()
        and val_path.exists()
        and test_path.exists()
    ):
        print("[*] Đang nạp dữ liệu UIT-VSFC từ bộ nhớ đệm (cache local)...")
        train_df = pd.read_csv(train_path, encoding="utf-8-sig")
        val_df = pd.read_csv(val_path, encoding="utf-8-sig")
        test_df = pd.read_csv(test_path, encoding="utf-8-sig")
    else:
        print("[*] Bắt đầu tải bộ dữ liệu UIT-VSFC (uitnlp/vietnamese_students_feedback)...")
        session = requests.Session()
        train_df = download_split_data("train", DATA_DIR, session=session)
        val_df = download_split_data("val", DATA_DIR, session=session)
        test_df = download_split_data("test", DATA_DIR, session=session)

        full_df = pd.concat([train_df, val_df, test_df], ignore_index=True)
        full_df.to_csv(full_path, index=False, encoding="utf-8-sig")
        print(f"[+] Đã tổng hợp toàn bộ corpus ({len(full_df):,} dòng) tại {full_path}")

    return train_df, val_df, test_df


if __name__ == "__main__":
    train_df, val_df, test_df = load_uit_vsfc(force_download=True)
    print("\n=== THỐNG KÊ BỘ DỮ LIỆU UIT-VSFC ===")
    print(f"Tập Huấn luyện (Train): {len(train_df):,} dòng")
    print(f"Tập Kiểm định (Val):     {len(val_df):,} dòng")
    print(f"Tập Kiểm thử (Test):     {len(test_df):,} dòng")
    print("\nPhân bố Cảm xúc trên Train:")
    print(train_df["sentiment_label"].value_counts())
    print("\nPhân bố Chủ đề trên Train:")
    print(train_df["topic_label"].value_counts())
