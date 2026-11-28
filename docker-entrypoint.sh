#!/bin/sh
set -e

# =====================================================================
# EDUFEEDBACK AI - DOCKER ENTRYPOINT SCRIPT
# Hỗ trợ điều phối linh hoạt các chế độ vận hành (api, web, all, test)
# =====================================================================

case "$1" in
  api)
    echo "🚀 [EduFeedback AI] Khởi chạy dịch vụ FastAPI REST API trên cổng 8000..."
    exec uvicorn api:app --host 0.0.0.0 --port 8000
    ;;
  web)
    echo "🎓 [EduFeedback AI] Khởi chạy Giao diện Web Liquid Glass trên cổng 8501..."
    exec streamlit run app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
    ;;
  test)
    echo "🧪 [EduFeedback AI] Thực thi bộ kiểm thử tự động pytest..."
    exec pytest tests/ -v
    ;;
  all)
    echo "🌟 [EduFeedback AI] Khởi chạy toàn bộ hệ sinh thái (FastAPI Backend + Streamlit Frontend)..."
    # Khởi chạy FastAPI Backend ở chế độ nền
    uvicorn api:app --host 0.0.0.0 --port 8000 &
    API_PID=$!
    echo "✅ FastAPI Backend đã khởi chạy (PID: $API_PID) tại http://0.0.0.0:8000"

    # Chờ API sẵn sàng
    sleep 2

    # Khởi chạy Streamlit Frontend ở tiến trình chính (foreground)
    streamlit run app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true &
    WEB_PID=$!
    echo "✅ Streamlit Frontend đã khởi chạy (PID: $WEB_PID) tại http://0.0.0.0:8501"

    # Trap tín hiệu dừng tiến trình an toàn (Graceful Shutdown)
    trap "echo 'Đang dừng các dịch vụ EduFeedback...'; kill -TERM $API_PID $WEB_PID 2>/dev/null; exit 0" SIGINT SIGTERM

    # Giữ container chạy và giám sát tiến trình
    wait $WEB_PID $API_PID
    ;;
  *)
    # Chạy lệnh tùy biến nếu có tham số khác
    exec "$@"
    ;;
esac
