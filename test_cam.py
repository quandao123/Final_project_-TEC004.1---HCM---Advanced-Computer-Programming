import cv2
import sqlite3
import datetime
# cv2 là tên thư viện OpenCV trong Python.
# OpenCV = Open Source Computer Vision Library — thư viện xử lý ảnh và video phổ biến nhất hiện tại.
from ultralytics import YOLO


# ============================================================
# KẾT NỐI DATABASE
# ============================================================
conn = sqlite3.connect("quan_ly_lab.db")
cursor = conn.cursor()

# Tạo bảng nếu chưa có (chạy lần đầu cũng không bị lỗi)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS lich_su_muon_tra (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ten_linh_kien TEXT,
        thoi_gian_ghi_nhan TIMESTAMP
    )
""")
conn.commit()


# ============================================================
# HÀM GHI VÀO DATABASE
# ============================================================
def ghi_vao_db(ten_linh_kien):
    thoi_gian = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO lich_su_muon_tra (ten_linh_kien, thoi_gian_ghi_nhan) VALUES (?, ?)",
        (ten_linh_kien, thoi_gian)
    )
    conn.commit()
    print(f"✅ Đã ghi nhận: [{ten_linh_kien}] lúc {thoi_gian}")


# ============================================================
# CHỐNG GHI TRÙNG: chỉ ghi sau mỗi 3 giây/lần detect
# ============================================================
thoi_gian_ghi_cuoi = {}   # { tên_linh_kiện: thời_điểm_ghi_gần_nhất }
COOLDOWN_GIAY = 3         # Ghi tối đa 1 lần mỗi 3 giây cho mỗi loại


# ============================================================
# LẮP CỤC NÃO AI VÀO
# ============================================================
model = YOLO("best.pt")

# Mở con mắt (Webcam mặc định của máy tính)
cap = cv2.VideoCapture(0)

print("Đang khởi động Camera... Bấm phím 'q' trên bàn phím để thoát nha!")

while True:
    # Đọc từng khung hình từ camera
    ret, frame = cap.read()
    if not ret:
        print("Lỗi: Không đọc được camera!")
        break

    # Quăng khung hình cho AI soi
    results = model(frame, conf=0.5)

    # --------------------------------------------------------
    # PHẦN MỚI: Kiểm tra xem AI có detect được gì không
    # --------------------------------------------------------
    boxes = results[0].boxes          # Danh sách các vật thể được phát hiện

    for box in boxes:
        # Lấy tên lớp của vật thể (ví dụ: "mach_dien_tu")
        class_id = int(box.cls[0])
        ten_linh_kien = model.names[class_id]

        # Kiểm tra cooldown: đã đủ 3 giây kể từ lần ghi gần nhất chưa?
        bay_gio = datetime.datetime.now()
        lan_ghi_truoc = thoi_gian_ghi_cuoi.get(ten_linh_kien)

        if lan_ghi_truoc is None or (bay_gio - lan_ghi_truoc).seconds >= COOLDOWN_GIAY:
            ghi_vao_db(ten_linh_kien)
            # Cập nhật thời điểm ghi
            thoi_gian_ghi_cuoi[ten_linh_kien] = bay_gio
    # --------------------------------------------------------

    # Vẽ cái khung vuông và tên đồ vật lên hình
    annotated_frame = results[0].plot()

    # Chiếu lên màn hình
    cv2.imshow("Mat Than AI - Do An Lab", annotated_frame)

    # Lệnh chờ: Bấm phím 'q' để tắt camera
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break


# ============================================================
# DỌN DẸP CHIẾN TRƯỜNG SAU KHI TẮT
# ============================================================
cap.release()
cv2.destroyAllWindows()
conn.close()   # Đóng kết nối database
print("Đã lưu toàn bộ dữ liệu và tắt camera.")
