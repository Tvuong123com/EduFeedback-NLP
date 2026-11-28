"""
Động cơ Khuyến nghị Hành động Thông minh (Smart Action Recommendation Engine) cho EduFeedback AI.
Chuyên trách phân tích ngữ cảnh, phát hiện thực thể sự cố (thiết bị, phòng học, mức độ khẩn cấp)
và đưa ra các giải pháp hành động cụ thể cho:
1. Quản trị Cơ sở vật chất (Phòng Quản trị CSVC & Thiết bị)
2. Cải tiến Phương pháp Sư phạm (Giảng viên & Ban chủ nhiệm Bộ môn)
3. Tối ưu hóa Chương trình Đào tạo (Phòng Đào tạo & Hội đồng Khoa)
4. Dịch vụ Sinh viên & Hành chính chung
"""

import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum


# =====================================================================
# ENUMS & DATA STRUCTURES
# =====================================================================
class RecommendationCategory(str, Enum):
    FACILITY = "FACILITY"
    PEDAGOGY = "PEDAGOGY"
    CURRICULUM = "CURRICULUM"
    STUDENT_SERVICE = "STUDENT_SERVICE"
    GENERAL = "GENERAL"


class PriorityLevel(str, Enum):
    URGENT = "URGENT"    # P1: 4 - 8 giờ SLA (Nguy cơ an toàn, sự cố phòng thi)
    HIGH = "HIGH"        # P2: 24 giờ SLA (Thiết bị giảng dạy chính hỏng)
    MEDIUM = "MEDIUM"    # P3: 3 - 5 ngày (Thiết bị phụ, điều chỉnh bài tập)
    LOW = "LOW"          # P4: Trong kỳ học / Khảo sát định kỳ


@dataclass
class FacilityEntity:
    room_code: Optional[str] = None
    device_type: Optional[str] = None
    issue_detail: Optional[str] = None
    is_safety_hazard: bool = False


@dataclass
class PedagogyEntity:
    issue_type: str  # speed, workload, materials, interaction, delivery
    issue_label: str
    suggested_action: str
    severity: str = "MEDIUM"


@dataclass
class RecommendationResult:
    category: str
    target_department: str
    priority: str
    sla_hours: int
    title: str
    action_plan: str
    extracted_entities: Dict[str, Any] = field(default_factory=dict)
    auto_ticket_recommended: bool = False
    ticket_type: str = "FACILITY"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category,
            "target_department": self.target_department,
            "priority": self.priority,
            "sla_hours": self.sla_hours,
            "title": self.title,
            "action_plan": self.action_plan,
            "extracted_entities": self.extracted_entities,
            "auto_ticket_recommended": self.auto_ticket_recommended,
            "ticket_type": self.ticket_type,
        }


# =====================================================================
# PATTERN MATCHING & DICTIONARIES
# =====================================================================
# Regex trích xuất mã phòng học: B102, A205, C101, Lab 2, PM01, Giảng đường 1...
ROOM_REGEX = re.compile(
    r"(?:phòng|p\.|p\b|giảng\s*đường|lab|pm)\s*([A-Za-z0-9\.\-]+)|([A-Za-z][0-9]{3}\b)",
    re.IGNORECASE,
)

# Từ khóa thiết bị và bộ phận chịu trách nhiệm
FACILITY_KEYWORDS: Dict[str, Dict[str, Any]] = {
    "máy chiếu": {
        "device": "Máy chiếu (Projector)",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "mờ": "Kiểm tra thay bóng đèn máy chiếu hoặc vệ sinh lăng kính; cân chỉnh tiêu cự hiển thị.",
            "hỏng": "Cử kỹ thuật viên thay thế máy chiếu dự phòng ngay trong ngày làm việc.",
            "chập": "Kiểm tra đường dây cáp tín hiệu HDMI/VGA và nguồn điện máy chiếu.",
            "kêu": "Bảo dưỡng quạt tản nhiệt của máy chiếu để tránh quá nhiệt tắt đột ngột.",
            "default": "Kiểm tra, bảo dưỡng kỹ thuật máy chiếu và hệ thống hiển thị phòng học.",
        },
    },
    "projector": {
        "device": "Máy chiếu (Projector)",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "default": "Kiểm tra thay thế cáp kết nối và cân chỉnh lăng kính máy chiếu.",
        },
    },
    "điều hòa": {
        "device": "Hệ thống Điều hòa (Máy lạnh)",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "nóng": "Nạp thêm gas làm lạnh và vệ sinh lưới lọc bụi điều hòa.",
            "chảy nước": "Thông tắc đường ống thoát nước ngưng và vệ sinh máng hứng nước điều hòa.",
            "kêu": "Kiểm tra vòng bi quạt lồng sóc dàn lạnh hoặc chân đế giảm rung cục nóng.",
            "hỏng": "Thay thế rơ-le nhiệt hoặc bo mạch điều khiển điều hòa; bố trí quạt phụ tạm thời.",
            "default": "Vệ sinh lưới lọc, bảo dưỡng hệ thống điều hòa nhiệt độ phòng học.",
        },
    },
    "máy lạnh": {
        "device": "Hệ thống Điều hòa (Máy lạnh)",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "default": "Kiểm tra nạp gas, vệ sinh màng lọc và bảo dưỡng hệ thống làm mát phòng học.",
        },
    },
    "quạt": {
        "device": "Quạt trần / Quạt treo tường",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.MEDIUM,
        "default_sla": 48,
        "actions": {
            "kêu": "Tra dầu bôi trơn trục quay và cân chỉnh cánh quạt chống rung.",
            "hỏng": "Thay thế tụ khởi động hoặc thay mới quạt treo tường bị kẹt trục.",
            "default": "Bảo trì, vệ sinh cánh quạt và kiểm tra an toàn ti treo quạt trần.",
        },
    },
    "wifi": {
        "device": "Mạng không dây (Campus Wifi)",
        "dept": "Trung tâm Dịch vụ CNTT & Mạng",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 12,
        "actions": {
            "yếu": "Tối ưu hóa công suất phát sóng Access Point và kiểm tra hiện tượng nhiễu kênh tần số 2.4/5GHz.",
            "rớt": "Khởi động lại bộ điều khiển không dây (WLC) và kiểm tra băng thông cấp phát theo phòng.",
            "không vào": "Kiểm tra máy chủ cấp phát DHCP và chứng chỉ xác thực sinh viên trên cổng mạng.",
            "default": "Kiểm tra băng thông, khởi động lại Access Point tại khu vực phòng học.",
        },
    },
    "mạng": {
        "device": "Hạ tầng Mạng Internet",
        "dept": "Trung tâm Dịch vụ CNTT & Mạng",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 12,
        "actions": {
            "default": "Kiểm tra đường truyền Internet cáp quang và cân bằng tải router khu vực.",
        },
    },
    "internet": {
        "device": "Hạ tầng Mạng Internet",
        "dept": "Trung tâm Dịch vụ CNTT & Mạng",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 12,
        "actions": {
            "default": "Kiểm tra đường truyền Internet cáp quang và cân bằng tải router khu vực.",
        },
    },
    "micro": {
        "device": "Hệ thống Âm thanh / Micro",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 12,
        "actions": {
            "rè": "Thay pin sạc micro mới, kiểm tra đầu bọc côn thu và điều chỉnh núm Gain âm lượng.",
            "hú": "Điều chỉnh góc đặt loa kiểm âm tránh thẳng hướng thu của micro; chỉnh Equalizer cắt tần số hú.",
            "mất tiếng": "Kiểm tra tần số sóng không dây UHF giữa đầu phát micro và bộ thu âm thanh.",
            "default": "Thay pin và cân chỉnh âm thanh micro giảng đường.",
        },
    },
    "loa": {
        "device": "Hệ thống Âm thanh / Loa",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "rè": "Kiểm tra màng loa và dây jack cắm 3.5mm/XLR kết nối âm thanh giảng viên.",
            "default": "Kiểm tra amply và dây dẫn hệ thống loa phòng học.",
        },
    },
    "âm thanh": {
        "device": "Hệ thống Âm thanh Giảng đường",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "default": "Cân chỉnh âm lượng amply, thay pin micro và khử tạp âm hệ thống âm thanh.",
        },
    },
    "bàn ghế": {
        "device": "Bàn ghế Giảng đường",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.MEDIUM,
        "default_sla": 72,
        "actions": {
            "gãy": "Thay thế bàn ghế gãy chân hoặc hàn gia cố khung sắt chịu lực; đưa ghế dự phòng vào thay thế.",
            "lung lay": "Siết chặt vít nở liên kết mặt bàn và chân ghế cố định sàn.",
            "cũ": "Lập danh sách thay mới bàn ghế trong đợt bảo dưỡng hè.",
            "default": "Rà soát, sửa chữa và thay thế bàn ghế hư hỏng tại phòng học.",
        },
    },
    "ổ điện": {
        "device": "Hệ thống Ổ cắm & Điện lưới",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.URGENT,
        "default_sla": 8,
        "actions": {
            "chập": "Ngắt atomat lộ điện khu vực ngay lập tức; thay mới cụm ổ cắm chống cháy nổ.",
            "hở": "Cách ly ổ cắm hở điện nguy hiểm; bọc gen cách điện và thay nắp che an toàn trong 4 giờ.",
            "mùi khét": "Ngắt điện ngay lập tức, kiểm tra phụ tải dây dẫn tránh nguy cơ chập cháy điện.",
            "không có điện": "Kiểm tra atomat nguồn tầng và thay thế ổ cắm hỏng tiếp xúc.",
            "default": "Kiểm tra đo thông mạch và an toàn điện hệ thống ổ cắm phòng học.",
        },
    },
    "ổ cắm": {
        "device": "Hệ thống Ổ cắm Điện",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "default": "Kiểm tra tiếp xúc điện và thay mới các hạt ổ cắm lỏng lẻo.",
        },
    },
    "máy tính": {
        "device": "Máy tính Phòng Lab / Thực hành",
        "dept": "Trung tâm Dịch vụ CNTT & Quản trị Lab",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "đơ": "Ghost lại hệ điều hành sạch từ image chuẩn; vệ sinh thanh RAM và quạt tản nhiệt CPU.",
            "màn hình xanh": "Kiểm tra lỗi ổ cứng SSD hoặc xung đột driver card màn hình.",
            "chuột": "Thay mới chuột quang hoặc bàn phím USB bị kẹt phím liệt nút.",
            "chậm": "Dọn dẹp tệp tin rác tạm thời, nâng cấp ổ SSD và cài đặt phần mềm đóng băng ổ đĩa DeepFreeze.",
            "default": "Bảo dưỡng máy tính phòng lab, cập nhật phần mềm thực hành theo yêu cầu giảng viên.",
        },
    },
    "máy lab": {
        "device": "Máy tính Phòng Lab",
        "dept": "Trung tâm Dịch vụ CNTT & Quản trị Lab",
        "default_priority": PriorityLevel.HIGH,
        "default_sla": 24,
        "actions": {
            "default": "Kiểm tra phần cứng và cài đặt phần mềm thực hành chuẩn cho máy tính phòng Lab.",
        },
    },
    "bảng": {
        "device": "Bảng viết (Bảng từ / Phấn / Bút lông)",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.LOW,
        "default_sla": 72,
        "actions": {
            "bẩn": "Lau chùi chuyên dụng tẩy vết mực chết trên bảng từ trắng; bổ sung bông lau bảng mới.",
            "xước": "Sơn lại bề mặt bảng chống lóa hoặc thay tấm bảng từ chống xước mới.",
            "default": "Vệ sinh bề mặt bảng và trang bị đầy đủ bút viết/phấn lau bảng.",
        },
    },
    "đèn": {
        "device": "Hệ thống Chiếu sáng / Đèn phòng học",
        "dept": "Phòng Quản trị Thiết bị & CSVC",
        "default_priority": PriorityLevel.MEDIUM,
        "default_sla": 48,
        "actions": {
            "cháy": "Thay bóng tuýp LED mới để đảm bảo độ rọi chuẩn tối thiểu 300 Lux cho phòng học.",
            "nhấp nháy": "Thay thế chấn lưu (tăng phô) hoặc đui đèn tiếp xúc kém.",
            "default": "Kiểm tra và thay thế bóng đèn chiếu sáng phòng học.",
        },
    },
}

# Các nguy cơ an toàn khẩn cấp (P1 - URGENT)
SAFETY_HAZARD_PATTERNS = [
    r"chập\s*điện",
    r"cháy",
    r"tóe\s*lửa",
    r"mùi\s*khét",
    r"giật\s*điện",
    r"hở\s*điện",
    r"nổ",
    r"sập",
    r"rơi\s*xuống",
    r"bốc\s*khói",
    r"nguy\s*hiểm",
]

# Các nhóm vấn đề phương pháp sư phạm
PEDAGOGY_PATTERNS: Dict[str, Dict[str, Any]] = {
    "speed": {
        "keywords": [
            r"nhanh",
            r"quá\s*nhanh",
            r"chạy\s*bài",
            r"không\s*kịp\s*(?:chép|ghi|hiểu)",
            r"nuốt\s*chữ",
            r"nói\s*nhanh",
            r"lướt\s*slide",
            r"nhanh\s*quá",
        ],
        "label": "Tốc độ giảng dạy quá nhanh",
        "action": (
            "Điều chỉnh nhịp độ bài giảng; dành 10 phút đầu giờ ôn tập kiến thức cốt lõi và 10 phút cuối giờ "
            "giải đáp thắc mắc; giảm 15-20% mật độ chữ trên slide để sinh viên kịp nắm bắt nội dung trọng tâm."
        ),
    },
    "workload": {
        "keywords": [
            r"nhiều\s*bài\s*tập",
            r"quá\s*tải",
            r"áp\s*lực",
            r"deadline\s*(?:dồn|gấp|sát)",
            r"nặng",
            r"đồ\s*án\s*quá\s*dài",
            r"chấm\s*(?:khắt\s*khe|chặt)",
            r"bài\s*tập\s*lớn\s*nặng",
        ],
        "label": "Khối lượng bài tập / Đồ án quá tải",
        "action": (
            "Phân bổ đồ án lớn thành 3 giai đoạn (milestones) nộp định kỳ; công bố ma trận tiêu chí đánh giá "
            "(Rubric) chi tiết từ đầu kỳ học; cân nhắc tinh gọn các bài tập nhỏ có nội dung trùng lặp."
        ),
    },
    "materials": {
        "keywords": [
            r"slide\s*sơ\s*sài",
            r"thiếu\s*(?:tài\s*liệu|slide|giáo\s*trình)",
            r"tài\s*liệu\s*(?:cũ|lạc\s*hậu|tiếng\s*anh\s*khó)",
            r"không\s*có\s*(?:tài\s*liệu|slide|file)",
            r"chưa\s*up\s*slide",
            r"slide\s*chữ\s*không",
        ],
        "label": "Tài liệu học tập & Slide bài giảng chưa tối ưu",
        "action": (
            "Cập nhật slide bài giảng và tài liệu đọc trước lên hệ thống LMS tối thiểu 24 giờ trước buổi học; "
            "bổ sung danh mục tài liệu tham khảo song ngữ và bảng giải thích thuật ngữ chuyên ngành."
        ),
    },
    "delivery": {
        "keywords": [
            r"buồn\s*ngủ",
            r"đọc\s*chép",
            r"đọc\s*slide",
            r"lý\s*thuyết\s*suông",
            r"khó\s*hiểu",
            r"không\s*thực\s*tế",
            r"nhàm\s*chán",
            r"khô\s*khan",
            r"giọng\s*(?:đều\s*đều|buồn\s*ngủ)",
        ],
        "label": "Phương pháp truyền đạt còn đơn điệu, thiếu tương tác",
        "action": (
            "Tích hợp các nghiên cứu tình huống thực tế (Case Studies); đan xen câu hỏi trắc nghiệm tương tác "
            "ngắn trên lớp (Mentimeter/Kahoot) sau mỗi 20 phút giảng; tăng cường liên hệ bài toán doanh nghiệp."
        ),
    },
    "interaction": {
        "keywords": [
            r"khó\s*tính",
            r"gắt\s*gỏng",
            r"không\s*trả\s*lời\s*mail",
            r"thiếu\s*nhiệt\s*tình",
            r"đi\s*(?:trễ|muộn)",
            r"nghỉ\s*(?:dạy|đột\s*xuất)",
            r"bỏ\s*tiết",
            r"coi\s*thường",
            r"phân\s*biệt",
        ],
        "label": "Tương tác & Thái độ hỗ trợ sinh viên",
        "action": (
            "Thiết lập lịch tiếp sinh viên cố định (Office Hours) tối thiểu 2 giờ/tuần; cam kết phản hồi email "
            "học thuật của sinh viên trong vòng 48 giờ; Trưởng bộ môn gặp gỡ trao đổi chia sẻ kỹ năng sư phạm."
        ),
    },
}

# Các nhóm vấn đề chương trình đào tạo
CURRICULUM_PATTERNS: Dict[str, Dict[str, Any]] = {
    "practice_gap": {
        "keywords": [
            r"ít\s*thực\s*hành",
            r"thiếu\s*thực\s*hành",
            r"lý\s*thuyết\s*nhiều",
            r"thực\s*hành\s*ít",
            r"không\s*áp\s*dụng\s*được",
            r"không\s*thực\s*tế",
        ],
        "label": "Thời lượng thực hành chưa tương xứng với lý thuyết",
        "action": (
            "Đề xuất Ban chủ nhiệm Khoa và Hội đồng Đào tạo tăng tỷ trọng giờ Lab thực hành lên tối thiểu 40% "
            "tổng thời lượng môn học; thiết kế các bài Lab gắn liền với các công nghệ thực tế đang sử dụng rộng rãi."
        ),
    },
    "outdated": {
        "keywords": [
            r"lạc\s*hậu",
            r"kiến\s*thức\s*cũ",
            r"lỗi\s*thời",
            r"không\s*dùng\s*nữa",
            r"giáo\s*trình\s*cũ",
        ],
        "label": "Nội dung chương trình đào tạo có phần lỗi thời",
        "action": (
            "Rà soát cập nhật đề cương chi tiết học phần; loại bỏ các framework/công nghệ cũ không còn thông dụng "
            "và cập nhật các chuyên đề xu hướng mới (Cloud, AI, Microservices, DevOps) vào học phần."
        ),
    },
    "overlap": {
        "keywords": [
            r"trùng\s*lặp",
            r"học\s*rồi",
            r"trùng\s*nội\s*dung",
            r"giống\s*môn",
        ],
        "label": "Nội dung môn học bị trùng lặp với môn học khác",
        "action": (
            "Tổ chức họp giao ban bộ môn rà soát ma trận chuẩn đầu ra giữa các học phần liên quan; cắt giảm "
            "nội dung lý thuyết giao thoa và điều chỉnh môn tiên quyết."
        ),
    },
}


# =====================================================================
# THUẬT TOÁN TRÍCH XUẤT THỰC THỂ (ENTITY EXTRACTION ALGORITHMS)
# =====================================================================
def extract_facility_entity(text: str) -> FacilityEntity:
    """
    Trích xuất thực thể phòng học, thiết bị và nhận diện mối nguy an toàn trong phản hồi CSVC.
    """
    if not text or not isinstance(text, str):
        return FacilityEntity()

    clean_text = text.strip()

    # 1. Trích xuất mã phòng học
    room_code = None
    room_match = ROOM_REGEX.search(clean_text)
    if room_match:
        room_code = room_match.group(1) or room_match.group(2)
        if room_code:
            room_code = room_code.upper().strip()

    # 2. Trích xuất thiết bị
    device_found = None
    text_lower = clean_text.lower()
    for kw in FACILITY_KEYWORDS.keys():
        if re.search(r"\b" + re.escape(kw) + r"\b", text_lower):
            device_found = kw
            break

    # 3. Kiểm tra nguy cơ an toàn khẩn cấp
    is_safety = any(re.search(pat, text_lower) for pat in SAFETY_HAZARD_PATTERNS)

    # 4. Trích xuất chi tiết vấn đề
    issue_detail = None
    for issue_key in ["chập", "cháy", "hở", "mờ", "nóng", "chảy nước", "kêu", "hỏng", "rè", "yếu", "rớt", "gãy"]:
        if issue_key in text_lower:
            issue_detail = issue_key
            break

    return FacilityEntity(
        room_code=room_code,
        device_type=device_found,
        issue_detail=issue_detail,
        is_safety_hazard=is_safety,
    )


# Alias tương thích số nhiều
extract_facility_entities = extract_facility_entity


def extract_pedagogy_issues(text: str) -> List[PedagogyEntity]:
    """
    Trích xuất các vấn đề phương pháp sư phạm từ phản hồi tiêu cực về Giảng viên.
    """
    if not text or not isinstance(text, str):
        return []

    issues = []
    text_lower = text.lower()

    for category_key, conf in PEDAGOGY_PATTERNS.items():
        for kw_pattern in conf["keywords"]:
            if re.search(kw_pattern, text_lower):
                issues.append(
                    PedagogyEntity(
                        issue_type=category_key,
                        issue_label=conf["label"],
                        suggested_action=conf["action"],
                        severity="HIGH" if category_key in ["speed", "interaction"] else "MEDIUM",
                    )
                )
                break  # Khớp 1 từ khóa của nhóm là đủ

    return issues


def extract_curriculum_issues(text: str) -> List[Dict[str, Any]]:
    """
    Trích xuất các bất cập trong chương trình đào tạo từ phản hồi sinh viên.
    """
    if not text or not isinstance(text, str):
        return []

    issues = []
    text_lower = text.lower()

    for cat_key, conf in CURRICULUM_PATTERNS.items():
        for kw_pattern in conf["keywords"]:
            if re.search(kw_pattern, text_lower):
                issues.append({
                    "category": cat_key,
                    "label": conf["label"],
                    "action": conf["action"],
                })
                break

    return issues


# =====================================================================
# RECOMMENDATION ENGINE CHÍNH (CORE ACTION RECOMMENDER)
# =====================================================================
def recommend_action(
    text: str,
    sentiment_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    is_urgent: Optional[bool] = None,
) -> RecommendationResult:
    """
    Động cơ phân tích văn bản phản hồi và đưa ra khuyến nghị hành động chi tiết.
    - sentiment_id: 0 (Tiêu cực), 1 (Trung lập), 2 (Tích cực). Mặc định suy diễn nếu None.
    - topic_id: 0 (Giảng viên), 1 (Chương trình), 2 (Cơ sở vật chất), 3 (Khác). Mặc định suy diễn nếu None.
    - is_urgent: Cờ cảnh báo khẩn cấp.
    """
    if not text or not isinstance(text, str) or not text.strip():
        return RecommendationResult(
            category=RecommendationCategory.GENERAL.value,
            target_department="Phòng Đảm bảo Chất lượng",
            priority=PriorityLevel.LOW.value,
            sla_hours=168,
            title="Ghi nhận phản hồi chung",
            action_plan="Lưu trữ phản hồi vào hệ thống phục vụ công tác thống kê định kỳ.",
            auto_ticket_recommended=False,
            ticket_type="GENERAL",
        )

    text_clean = text.strip()
    text_lower = text_clean.lower()

    # Tự động suy diễn topic nếu chưa truyền
    if topic_id is None:
        if any(kw in text_lower for kw in FACILITY_KEYWORDS.keys()) or ROOM_REGEX.search(text_clean):
            topic_id = 2
        elif any(w in text_lower for w in ["thầy", "cô", "giảng viên", "gv", "dạy", "giảng", "nhiệt tình"]):
            topic_id = 0
        elif any(w in text_lower for w in ["môn học", "chương trình", "giáo trình", "thực hành", "lý thuyết", "ctđt"]):
            topic_id = 1
        else:
            topic_id = 3

    # Tự động suy diễn sentiment nếu chưa truyền
    if sentiment_id is None:
        neg_words = ["tệ", "kém", "hỏng", "hư", "chán", "buồn ngủ", "mờ", "nóng", "chậm", "khó hiểu", "áp lực", "rè", "không tốt"]
        pos_words = ["tốt", "hay", "tuyệt vời", "nhiệt tình", "dễ hiểu", "hài lòng", "xuất sắc", "thích", "chu đáo"]
        has_neg = any(w in text_lower for w in neg_words)
        has_pos = any(w in text_lower for w in pos_words)
        if has_neg and not has_pos:
            sentiment_id = 0
        elif has_pos and not has_neg:
            sentiment_id = 2
        else:
            sentiment_id = 1

    # Tự động tính cờ khẩn cấp nếu chưa có
    if is_urgent is None:
        is_urgent = (sentiment_id == 0) and (topic_id in [0, 2])

    # -----------------------------------------------------------------
    # TRƯỜNG HỢP 1: CẢM XÚC TÍCH CỰC (POSITIVE - GHI NHẬN & NHÂN RỘNG)
    # -----------------------------------------------------------------
    if sentiment_id == 2:
        if topic_id == 0:
            return RecommendationResult(
                category=RecommendationCategory.PEDAGOGY.value,
                target_department="Ban Chủ nhiệm Khoa & Bộ môn",
                priority=PriorityLevel.LOW.value,
                sla_hours=168,
                title="Ghi nhận phương pháp giảng dạy xuất sắc của Giảng viên",
                action_plan=(
                    "Ghi nhận phản hồi tích cực của sinh viên vào hồ sơ thi đua giảng dạy cuối kỳ; "
                    "đề xuất mời Giảng viên chia sẻ kinh nghiệm, phương pháp truyền đạt và tương tác tích cực tại buổi "
                    "sinh hoạt học thuật chuyên môn của Khoa."
                ),
                extracted_entities={"sentiment": "Tích cực", "topic": "Giảng viên"},
                auto_ticket_recommended=False,
                ticket_type="PEDAGOGY",
            )
        elif topic_id == 2:
            fac_entity = extract_facility_entity(text_clean)
            room_str = f" tại {fac_entity.room_code}" if fac_entity.room_code else ""
            return RecommendationResult(
                category=RecommendationCategory.FACILITY.value,
                target_department="Phòng Quản trị Thiết bị & CSVC",
                priority=PriorityLevel.LOW.value,
                sla_hours=168,
                title=f"Ghi nhận điều kiện cơ sở vật chất tốt{room_str}",
                action_plan=(
                    "Duy trì quy chuẩn bảo dưỡng định kỳ; ghi nhận nỗ lực của đội ngũ kỹ thuật viên quản lý phòng học."
                ),
                extracted_entities={"room_code": fac_entity.room_code, "device": fac_entity.device_type},
                auto_ticket_recommended=False,
                ticket_type="FACILITY",
            )
        else:
            return RecommendationResult(
                category=RecommendationCategory.CURRICULUM.value if topic_id == 1 else RecommendationCategory.GENERAL.value,
                target_department="Phòng Đào tạo & Phòng ĐBCL",
                priority=PriorityLevel.LOW.value,
                sla_hours=168,
                title="Ghi nhận chất lượng đào tạo & chương trình môn học",
                action_plan="Lưu trữ làm chỉ số hài lòng tiêu biểu (Best Practices) trong báo cáo kiểm định chất lượng.",
                extracted_entities={"sentiment": "Tích cực"},
                auto_ticket_recommended=False,
                ticket_type="GENERAL",
            )

    # -----------------------------------------------------------------
    # TRƯỜNG HỢP 2: CƠ SỞ VẬT CHẤT (FACILITY REPAIR / MAINTENANCE)
    # -----------------------------------------------------------------
    if topic_id == 2:
        fac_entity = extract_facility_entity(text_clean)
        device_kw = fac_entity.device_type
        room = fac_entity.room_code or "chưa xác định cụ thể"

        # Nếu phát hiện nguy cơ an toàn (chập điện, cháy nổ...)
        if fac_entity.is_safety_hazard:
            return RecommendationResult(
                category=RecommendationCategory.FACILITY.value,
                target_department="Phòng Quản trị Thiết bị & CSVC (Tổ Kỹ thuật Điện - Trực khẩn)",
                priority=PriorityLevel.URGENT.value,
                sla_hours=4,
                title=f"[KHẨN CẤP] Khắc phục sự cố nguy cơ mất an toàn tại phòng {room}",
                action_plan=(
                    f"CỬ KỸ THUẬT VIÊN KIỂM TRA VÀ CÁCH LY NGUY HIỂM NGAY LẬP TỨC tại phòng {room}. "
                    "Ngắt atomat lộ điện khu vực; thay thế cụm thiết bị chập cháy; lập biên bản an toàn trong vòng 4 giờ."
                ),
                extracted_entities={
                    "room_code": fac_entity.room_code,
                    "device": fac_entity.device_type or "Thiết bị điện",
                    "hazard": True,
                },
                auto_ticket_recommended=True,
                ticket_type="FACILITY",
            )

        # Nếu nhận diện được thiết bị cụ thể
        if device_kw and device_kw in FACILITY_KEYWORDS:
            conf = FACILITY_KEYWORDS[device_kw]
            device_name = conf["device"]
            target_dept = conf["dept"]
            priority = conf["default_priority"].value
            sla = conf["default_sla"]

            action_text = conf["actions"].get("default")
            for sub_issue, custom_action in conf["actions"].items():
                if sub_issue != "default" and sub_issue in text_lower:
                    action_text = custom_action
                    break

            summary_title = f"Bảo trì, sửa chữa {device_name} tại phòng {room}"
            detailed_plan = (
                f"Tạo phiếu bảo trì kỹ thuật giao {target_dept}. "
                f"Kỹ thuật viên đến hiện trường phòng {room}: {action_text} "
                f"Thời hạn hoàn tất khắc phục và nghiệm thu: trong vòng {sla} giờ."
            )

            return RecommendationResult(
                category=RecommendationCategory.FACILITY.value,
                target_department=target_dept,
                priority=priority,
                sla_hours=sla,
                title=summary_title,
                action_plan=detailed_plan,
                extracted_entities={
                    "room_code": fac_entity.room_code,
                    "device": device_name,
                    "issue_detail": fac_entity.issue_detail,
                },
                auto_ticket_recommended=True,
                ticket_type="FACILITY",
            )

        # Fallback chung cho Cơ sở vật chất khi chưa nhận diện được thiết bị cụ thể
        return RecommendationResult(
            category=RecommendationCategory.FACILITY.value,
            target_department="Phòng Quản trị Thiết bị & CSVC",
            priority=PriorityLevel.HIGH.value if is_urgent else PriorityLevel.MEDIUM.value,
            sla_hours=24 if is_urgent else 48,
            title=f"Kiểm tra, khắc phục phản ánh cơ sở vật chất tại phòng {room}",
            action_plan=(
                f"Cử cán bộ kỹ thuật kiểm tra hiện trạng thiết bị và phòng học {room} theo phản ánh của sinh viên: "
                f"'{text_clean}'. Khắc phục hư hỏng và báo cáo tiến độ về hệ thống quản trị trong 24 giờ."
            ),
            extracted_entities={"room_code": fac_entity.room_code},
            auto_ticket_recommended=True,
            ticket_type="FACILITY",
        )

    # -----------------------------------------------------------------
    # TRƯỜNG HỢP 3: GIẢNG VIÊN & PHƯƠNG PHÁP SƯ PHẠM (PEDAGOGY IMPROVEMENT)
    # -----------------------------------------------------------------
    if topic_id == 0:
        ped_issues = extract_pedagogy_issues(text_clean)

        if ped_issues:
            primary_issue = ped_issues[0]
            summary_title = f"Hỗ trợ cải tiến sư phạm: {primary_issue.issue_label}"
            detailed_plan = (
                f"Khuyến nghị Giảng viên phụ trách lớp học phần: {primary_issue.suggested_action} "
                "Ban Chủ nhiệm Bộ môn theo dõi đánh giá giữa kỳ và hỗ trợ dự giờ trao đổi kinh nghiệm."
            )
            return RecommendationResult(
                category=RecommendationCategory.PEDAGOGY.value,
                target_department="Giảng viên phụ trách & Ban Chủ nhiệm Bộ môn",
                priority=PriorityLevel.HIGH.value if is_urgent else PriorityLevel.MEDIUM.value,
                sla_hours=48 if is_urgent else 120,
                title=summary_title,
                action_plan=detailed_plan,
                extracted_entities={
                    "issue_type": primary_issue.issue_type,
                    "issue_label": primary_issue.issue_label,
                    "all_issues": [i.issue_type for i in ped_issues],
                },
                auto_ticket_recommended=True if is_urgent else False,
                ticket_type="PEDAGOGY",
            )

        # Fallback chung cho phản hồi tiêu cực về Giảng viên
        return RecommendationResult(
            category=RecommendationCategory.PEDAGOGY.value,
            target_department="Giảng viên & Ban Chủ nhiệm Bộ môn",
            priority=PriorityLevel.HIGH.value if is_urgent else PriorityLevel.MEDIUM.value,
            sla_hours=72,
            title="Rà soát chất lượng giảng dạy và tương tác lớp học",
            action_plan=(
                "Giảng viên rà soát lại tiến độ bài giảng và phản hồi của sinh viên; "
                "tăng cường khảo sát nhanh giữa kỳ ẩn danh trên LMS để kịp thời điều chỉnh phương pháp sư phạm."
            ),
            extracted_entities={"topic": "Giảng viên", "sentiment": "Tiêu cực/Trung lập"},
            auto_ticket_recommended=True if is_urgent else False,
            ticket_type="PEDAGOGY",
        )

    # -----------------------------------------------------------------
    # TRƯỜNG HỢP 4: CHƯƠNG TRÌNH ĐÀO TẠO (CURRICULUM OPTIMIZATION)
    # -----------------------------------------------------------------
    if topic_id == 1:
        curr_issues = extract_curriculum_issues(text_clean)
        if curr_issues:
            prim = curr_issues[0]
            return RecommendationResult(
                category=RecommendationCategory.CURRICULUM.value,
                target_department="Phòng Đào tạo & Hội đồng Khoa",
                priority=PriorityLevel.MEDIUM.value,
                sla_hours=168,
                title=f"Đề xuất cải tiến chương trình: {prim['label']}",
                action_plan=prim["action"],
                extracted_entities={"curriculum_issue": prim["category"]},
                auto_ticket_recommended=False,
                ticket_type="CURRICULUM",
            )

        return RecommendationResult(
            category=RecommendationCategory.CURRICULUM.value,
            target_department="Phòng Đào tạo & Hội đồng Khoa",
            priority=PriorityLevel.MEDIUM.value,
            sla_hours=168,
            title="Rà soát đề cương chi tiết học phần và giáo trình môn học",
            action_plan=(
                "Tổng hợp các phản ánh về độ khó và khối lượng kiến thức của môn học để báo cáo Hội đồng Khoa "
                "trong kỳ họp rà soát chương trình đào tạo thường niên."
            ),
            extracted_entities={"topic": "Chương trình"},
            auto_ticket_recommended=False,
            ticket_type="CURRICULUM",
        )

    # -----------------------------------------------------------------
    # TRƯỜNG HỢP 5: CÁC CHỦ ĐỀ KHÁC (STUDENT SERVICES / TUITION / ADMIN)
    # -----------------------------------------------------------------
    target_dept = "Phòng Công tác Sinh viên"
    title_text = "Xử lý góp ý dịch vụ sinh viên & thủ tục hành chính"
    action_text = "Chuyển thông tin phản ánh đến đơn vị phụ trách liên quan để rà soát quy trình phục vụ sinh viên."

    if any(w in text_lower for w in ["học phí", "tiền học", "đóng tiền", "tài chính"]):
        target_dept = "Phòng Kế hoạch - Tài chính"
        title_text = "Giải đáp thắc mắc về chính sách học phí & hỗ trợ sinh viên"
        action_text = "Công bố thông báo giải thích chi tiết cơ cấu học phí và mở kênh hỗ trợ sinh viên khó khăn."
    elif any(w in text_lower for w in ["thư viện", "sách", "mượn sách"]):
        target_dept = "Thư viện Trường"
        title_text = "Cải thiện dịch vụ mượn trả tài liệu & không gian tự học"
        action_text = "Gia hạn thời gian mở cửa phòng tự học và bổ sung bản mềm giáo trình trên thư viện điện tử."
    elif any(w in text_lower for w in ["giữ xe", "nhà xe", "bãi xe"]):
        target_dept = "Phòng Quản trị CSVC (Tổ Quản lý Nhà xe)"
        title_text = "Điều tiết bãi giữ xe sinh viên tránh ùn tắc giờ cao điểm"
        action_text = "Tăng cường phân luồng bãi đỗ xe và bổ sung camera giám sát an ninh tại các nhà xe."

    return RecommendationResult(
        category=RecommendationCategory.STUDENT_SERVICE.value,
        target_department=target_dept,
        priority=PriorityLevel.MEDIUM.value if sentiment_id == 0 else PriorityLevel.LOW.value,
        sla_hours=72,
        title=title_text,
        action_plan=action_text,
        extracted_entities={"topic": "Khác"},
        auto_ticket_recommended=False,
        ticket_type="GENERAL",
    )


# =====================================================================
# BÁO CÁO & PHÂN TÍCH TỔNG HỢP (AGGREGATE ANALYTICS & REPORTS)
# =====================================================================
def generate_pedagogy_recommendations_for_lecturer(
    feedbacks: List[Any],
) -> List[str]:
    """
    Phân tích tập hợp các phản hồi của một Giảng viên và trả về danh sách Top 3 - 5
    khuyến nghị sư phạm ưu tiên cao nhất, được gom nhóm theo vấn đề thực tế.
    - feedbacks: Danh sách chuỗi text, dict hoặc ORM models Feedback.
    """
    if not feedbacks:
        return [
            "Chưa có đủ phản hồi để phân tích chuyên sâu. Khuyến khích giảng viên tạo khảo sát nhanh trên LMS."
        ]

    issue_counts: Dict[str, int] = {
        "speed": 0,
        "workload": 0,
        "materials": 0,
        "delivery": 0,
        "interaction": 0,
    }

    positive_count = 0
    total_feedbacks = len(feedbacks)

    for item in feedbacks:
        # Chuẩn hóa lấy chuỗi text
        if isinstance(item, str):
            text = item
        elif isinstance(item, dict):
            text = item.get("raw_text") or item.get("sentence") or item.get("text") or ""
            sent_id = item.get("sentiment_id")
            if sent_id == 2:
                positive_count += 1
        elif hasattr(item, "raw_text"):
            text = item.raw_text
            if getattr(item, "sentiment_id", None) == 2:
                positive_count += 1
        else:
            text = str(item)

        issues = extract_pedagogy_issues(text)
        for iss in issues:
            if iss.issue_type in issue_counts:
                issue_counts[iss.issue_type] += 1

    recommendations: List[str] = []

    # Sắp xếp các vấn đề xuất hiện nhiều nhất
    sorted_issues = sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)

    for issue_type, count in sorted_issues:
        if count > 0:
            rec_action = PEDAGOGY_PATTERNS[issue_type]["action"]
            label = PEDAGOGY_PATTERNS[issue_type]["label"]
            recommendations.append(f"[{label} - {count} phản hồi]: {rec_action}")

    # Nếu giảng viên có tỷ lệ tích cực cao
    if positive_count / max(1, total_feedbacks) >= 0.70:
        recommendations.insert(
            0,
            f"Điểm sáng sư phạm: Giảng viên đạt {positive_count}/{total_feedbacks} phản hồi tích cực. "
            "Khuyến khích duy trì phong cách giảng dạy hiện tại và chia sẻ kinh nghiệm tại sinh hoạt bộ môn."
        )

    # Nếu không có phàn nàn nổi trội nào
    if not recommendations:
        recommendations.append(
            "Phản hồi chung ở mức ổn định. Giảng viên nên duy trì trao đổi 2 chiều và lắng nghe ý kiến lớp thường xuyên."
        )

    return recommendations[:4]


def generate_facility_hotspot_report(
    feedbacks: List[Any],
) -> Dict[str, Any]:
    """
    Tổng hợp các phản hồi cơ sở vật chất để phát hiện các phòng học và thiết bị
    hư hỏng nhiều nhất (Hotspots Ranking) giúp Ban Quản trị CSVC điều phối.
    """
    room_counter: Dict[str, int] = {}
    device_counter: Dict[str, int] = {}
    urgent_tickets_needed: List[Dict[str, Any]] = []

    for item in feedbacks:
        if isinstance(item, str):
            text = item
        elif isinstance(item, dict):
            text = item.get("raw_text") or item.get("sentence") or item.get("text") or ""
        elif hasattr(item, "raw_text"):
            text = item.raw_text
        else:
            text = str(item)

        rec = recommend_action(text, topic_id=2, sentiment_id=0)
        entities = rec.extracted_entities

        room = entities.get("room_code")
        if room:
            room_counter[room] = room_counter.get(room, 0) + 1

        dev = entities.get("device")
        if dev:
            device_counter[dev] = device_counter.get(dev, 0) + 1

        if rec.auto_ticket_recommended:
            urgent_tickets_needed.append({
                "room": room or "Chưa rõ",
                "device": dev or "Thiết bị chung",
                "priority": rec.priority,
                "action": rec.action_plan,
                "text": text[:100] + ("..." if len(text) > 100 else ""),
            })

    top_rooms = sorted(room_counter.items(), key=lambda x: x[1], reverse=True)[:5]
    top_devices = sorted(device_counter.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "total_analyzed": len(feedbacks),
        "total_urgent_issues": len(urgent_tickets_needed),
        "top_problematic_rooms": [{"room": r, "complaints": c} for r, c in top_rooms],
        "top_broken_devices": [{"device": d, "complaints": c} for d, c in top_devices],
        "urgent_tickets": urgent_tickets_needed[:10],
    }


# =====================================================================
# TÍCH HỢP TỰ ĐỘNG CƠ SỞ DỮ LIỆU (DATABASE ACTION TICKET INTEGRATION)
# =====================================================================
def auto_create_ticket_from_feedback(
    db: Any,
    feedback_id: int,
    text: str,
    sentiment_id: int,
    topic_id: int,
    is_urgent: Optional[bool] = None,
) -> Optional[Any]:
    """
    Tự động khởi tạo ActionTicket trong cơ sở dữ liệu nếu phản hồi thỏa mãn điều kiện
    khẩn cấp hoặc được hệ thống đề xuất tạo ticket.
    - db: SQLAlchemy Session
    - feedback_id: ID phản hồi trong bảng feedbacks
    """
    try:
        rec = recommend_action(text, sentiment_id=sentiment_id, topic_id=topic_id, is_urgent=is_urgent)

        if not rec.auto_ticket_recommended:
            return None

        # Tránh import vòng: import cục bộ từ src.db.repository
        from src.db.repository import create_action_ticket

        ticket = create_action_ticket(
            db=db,
            description=f"[{rec.title}] - Phản hồi SV: {text.strip()}",
            recommendation_action=rec.action_plan,
            feedback_id=feedback_id,
            ticket_type=rec.ticket_type,
            priority=rec.priority,
            assigned_department=rec.target_department,
        )
        return ticket
    except Exception as exc:
        print(f"[CẢNH BÁO] Không thể tự động tạo ActionTicket cho feedback #{feedback_id}: {exc}")
        return None
