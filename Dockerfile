# =====================================================================
# EDUFEEDBACK AI - MULTI-STAGE DOCKERFILE
# Chuẩn tuân thủ: docker-expert (Tối ưu hóa dung lượng, Bảo mật Non-Root & Caching)
# Phù hợp vận hành 100% trên CPU (FastAPI Microservice + Streamlit Liquid Glass)
# =====================================================================

# ---------------------------------------------------------------------
# STAGE 1: BUILDER (Cài đặt dependencies và chuẩn bị Virtual Environment)
# ---------------------------------------------------------------------
FROM python:3.11-slim AS builder

# Thiết lập biến môi trường build
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Cài đặt các công cụ biên dịch tối thiểu cần thiết cho một số thư viện C-extension
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Tạo môi trường ảo riêng biệt
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /build

# Sao chép và cài đặt dependencies trước để tối ưu hóa Docker Layer Caching
COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt


# ---------------------------------------------------------------------
# STAGE 2: RUNTIME (Môi trường thực thi tối giản & Bảo mật Non-Root)
# ---------------------------------------------------------------------
FROM python:3.11-slim AS runtime

# Thiết lập metadata nhãn chuẩn OCI
LABEL maintainer="EduFeedback AI Team" \
      description="EduFeedback AI - Student Experience & NLP Platform (UIT-VSFC)" \
      version="2.0.0"

# Thiết lập biến môi trường runtime tối ưu hóa
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8000 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    STREAMLIT_SERVER_ENABLE_CORS=false \
    STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=false

# Cài đặt các gói phụ thuộc runtime tối thiểu (curl phục vụ HEALTHCHECK, fonts-dejavu-core phục vụ xuất PDF tiếng Việt Unicode)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    tzdata \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Sao chép môi trường ảo hoàn chỉnh từ builder stage
COPY --from=builder /opt/venv /opt/venv

# Tạo nhóm và người dùng không có đặc quyền root (Non-root user principle)
RUN groupadd --system --gid 1001 appgroup && \
    useradd --system --uid 1001 --gid appgroup --no-create-home appuser

WORKDIR /app

# Khởi tạo trước các thư mục dữ liệu và phân quyền cho appuser
RUN mkdir -p /app/data /app/models && \
    chown -R appuser:appgroup /app

# Sao chép toàn bộ mã nguồn ứng dụng, mô hình và dữ liệu mẫu với quyền sở hữu appuser
COPY --chown=appuser:appgroup app.py api.py requirements.txt sample_feedback.csv sample_feedback.xlsx ./
COPY --chown=appuser:appgroup docker-entrypoint.sh ./
COPY --chown=appuser:appgroup src/ ./src/
COPY --chown=appuser:appgroup frontend/dist/ ./frontend/dist/
COPY --chown=appuser:appgroup models/ ./models/
COPY --chown=appuser:appgroup data/ ./data/

# Chuẩn hóa LF (phòng lỗi CRLF trên Windows) và cấp quyền thực thi cho entrypoint script
RUN sed -i 's/\r$//' /app/docker-entrypoint.sh && chmod +x /app/docker-entrypoint.sh

# Chuyển đổi sang người dùng Non-root an toàn
USER 1001:1001

# Khai báo các cổng mạng dịch vụ (8000: FastAPI, 8501: Streamlit)
EXPOSE 8000 8501

# Kiểm tra sức khỏe tự động (Container Healthcheck)
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || curl -f http://localhost:8501/_stcore/health || exit 1

# Thiết lập entrypoint và lệnh mặc định khởi chạy toàn bộ hệ sinh thái
ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["all"]
