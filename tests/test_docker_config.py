"""
Bộ kiểm thử tự động xác thực cấu hình Dockerfile đa tầng, .dockerignore và docker-compose.yml
theo tiêu chuẩn docker-expert.
"""

from pathlib import Path
import pytest
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_dockerfile_multi_stage_structure():
    """Kiểm tra cấu trúc Dockerfile đa tầng và các tiêu chuẩn tối ưu hóa."""
    dockerfile_path = PROJECT_ROOT / "Dockerfile"
    assert dockerfile_path.exists(), "Dockerfile không tồn tại trong thư mục gốc!"

    content = dockerfile_path.read_text(encoding="utf-8")

    # 1. Kiểm tra Multi-stage build
    assert "AS builder" in content, "Dockerfile thiếu stage builder!"
    assert "AS runtime" in content, "Dockerfile thiếu stage runtime!"

    # 2. Kiểm tra Python base image
    assert "python:3.11-slim" in content, "Dockerfile không dùng python:3.11-slim tối ưu!"

    # 3. Kiểm tra biến môi trường tối ưu Python
    assert "PYTHONUNBUFFERED=1" in content, "Thiếu biến môi trường PYTHONUNBUFFERED=1!"
    assert "PYTHONDONTWRITEBYTECODE=1" in content, "Thiếu biến môi trường PYTHONDONTWRITEBYTECODE=1!"

    # 4. Kiểm tra Non-root user
    assert "useradd" in content or "adduser" in content, "Thiếu bước tạo user non-root!"
    assert "USER 1001" in content or "USER appuser" in content, "Thiếu chỉ thị chuyển sang user non-root!"

    # 5. Kiểm tra Healthcheck
    assert "HEALTHCHECK" in content, "Thiếu chỉ thị HEALTHCHECK giám sát container!"
    assert "curl" in content, "HEALTHCHECK nên dùng curl để kiểm tra endpoint sức khỏe!"

    # 6. Kiểm tra các cổng dịch vụ
    assert "EXPOSE 8000 8501" in content or ("8000" in content and "8501" in content), "Thiếu khai báo cổng EXPOSE 8000 và 8501!"

    # 7. Kiểm tra Entrypoint script
    assert "docker-entrypoint.sh" in content, "Thiếu khai báo docker-entrypoint.sh trong Dockerfile!"


def test_dockerignore_coverage():
    """Kiểm tra tệp .dockerignore loại trừ đầy đủ các tệp rác, cache và môi trường."""
    dockerignore_path = PROJECT_ROOT / ".dockerignore"
    assert dockerignore_path.exists(), ".dockerignore không tồn tại trong thư mục gốc!"

    content = dockerignore_path.read_text(encoding="utf-8")

    # Kiểm tra các mẫu loại trừ quan trọng
    expected_patterns = [
        ".git",
        "__pycache__",
        "*.py[cod]",
        ".venv",
        ".pytest_cache",
        ".coverage",
        "*.log",
    ]

    for pat in expected_patterns:
        assert pat in content, f".dockerignore thiếu mẫu loại trừ quan trọng: {pat}"


def test_docker_entrypoint_modes():
    """Kiểm tra script docker-entrypoint.sh hỗ trợ đầy đủ các chế độ khởi động."""
    entrypoint_path = PROJECT_ROOT / "docker-entrypoint.sh"
    assert entrypoint_path.exists(), "docker-entrypoint.sh không tồn tại!"

    content = entrypoint_path.read_text(encoding="utf-8")

    # Kiểm tra các chế độ vận hành
    assert "api)" in content, "Thiếu chế độ khởi chạy api!"
    assert "web)" in content, "Thiếu chế độ khởi chạy web!"
    assert "test)" in content, "Thiếu chế độ kiểm thử test!"
    assert "all)" in content, "Thiếu chế độ khởi chạy all (toàn bộ hệ sinh thái)!"
    assert "uvicorn" in content, "Thiếu lệnh uvicorn khởi chạy API!"
    assert "streamlit" in content, "Thiếu lệnh streamlit khởi chạy Web!"


def test_docker_compose_validity():
    """Kiểm tra cú pháp và cấu trúc điều phối dịch vụ trong docker-compose.yml."""
    compose_path = PROJECT_ROOT / "docker-compose.yml"
    assert compose_path.exists(), "docker-compose.yml không tồn tại!"

    content = compose_path.read_text(encoding="utf-8")

    # 1. Kiểm tra cú pháp YAML hợp lệ
    parsed = yaml.safe_load(content)
    assert isinstance(parsed, dict), "Cú pháp docker-compose.yml không hợp lệ!"
    assert "services" in parsed, "docker-compose.yml thiếu mục services!"

    services = parsed["services"]

    # 2. Kiểm tra dịch vụ API
    assert "api" in services, "Thiếu service api trong docker-compose.yml!"
    api_svc = services["api"]
    assert "healthcheck" in api_svc, "Service api thiếu healthcheck!"
    assert "volumes" in api_svc, "Service api thiếu cấu hình volumes lưu trữ!"

    # 3. Kiểm tra dịch vụ Web
    assert "web" in services, "Thiếu service web trong docker-compose.yml!"
    web_svc = services["web"]
    assert "depends_on" in web_svc, "Service web thiếu ràng buộc depends_on api!"
    assert "healthcheck" in web_svc, "Service web thiếu healthcheck!"

    # 4. Kiểm tra volumes và networks
    assert "volumes" in parsed, "Thiếu định nghĩa volumes cấp cao!"
    assert "edufeedback_data" in parsed["volumes"], "Thiếu volume edufeedback_data!"
    assert "networks" in parsed, "Thiếu định nghĩa networks cấp cao!"
