import json

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.middleware.auth_middleware import giai_ma_token
from app.services.websocket_manager import manager

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str | None = None) -> None:
    """Điểm kết nối real-time — chỉ lo xác thực + giữ kết nối, không chứa nghiệp vụ (ARCHITECTURE.md mục 6). Token truyền qua query
    string vì WebSocket API gốc của trình duyệt không cho set header Authorization lúc bắt tay kết nối.

    Sửa 12/12/2026: không có token = kết nối ẩn danh (khách chưa đăng nhập xem sơ đồ ghế) — chỉ nhận tín hiệu "có thay đổi" theo chủ đề,
    không nhận thông báo. Có token mà sai / hết hạn thì vẫn đóng (1008). Giao diện gửi {"theo_doi": ["chuyen:<id>", ...]} để đăng ký chủ
    đề đang hiển thị (gửi lại = thay toàn bộ danh sách).
    """
    nguoi_dung_id = None
    if token:
        try:
            nguoi_dung_id = giai_ma_token(token)
        except jwt.InvalidTokenError:
            await websocket.close(code=1008)  # 1008 = policy violation (token sai/hết hạn)
            return

    await manager.connect(nguoi_dung_id, websocket)
    try:
        while True:
            tin = await websocket.receive_text()
            try:
                du_lieu = json.loads(tin)
            except ValueError:
                continue  # tin giữ kết nối sống / không phải JSON
            if isinstance(du_lieu, dict) and isinstance(du_lieu.get("theo_doi"), list):
                manager.dang_ky(websocket, du_lieu["theo_doi"])
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(nguoi_dung_id, websocket)
