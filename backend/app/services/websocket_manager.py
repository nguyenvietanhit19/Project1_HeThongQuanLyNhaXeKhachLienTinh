import asyncio
import logging
import re
import threading

from fastapi import WebSocket

logger = logging.getLogger(__name__)

# Chủ đề trang được theo dõi (tín hiệu "có thay đổi" từ DB, xem migration 20261212_1100): chuyen:<uuid>, tuyen:<uuid>, van_phong:<uuid>
_MAU_CHU_DE = re.compile(r"^(chuyen|tuyen|van_phong):[0-9a-fA-F-]{36}$")
SO_CHU_DE_TOI_DA = 50  # mỗi kết nối theo dõi tối đa ngần này chủ đề
GOP_TIN_HIEU_GIAY = 0.4  # gom các tín hiệu tới liền nhau của cùng chủ đề thành 1 lần gửi


class WebSocketManager:
    """Hạ tầng real-time dùng chung — ARCHITECTURE.md mục 6 (sửa 12/12/2026).

    - Mỗi người dùng giữ được NHIỀU kết nối (nhiều tab / nhiều trang cùng lúc) — trước đây tab sau ghi đè tab trước.
    - Kết nối không đăng nhập (khách xem sơ đồ ghế) được phép, chỉ để nhận tín hiệu theo chủ đề.
    - Mỗi kết nối đăng ký các CHỦ ĐỀ đang hiển thị; tín hiệu "có thay đổi" chỉ gửi tới kết nối theo dõi đúng chủ đề.
    - Gửi từ code đồng bộ (route sync chạy trong threadpool) → đưa về ĐÚNG vòng lặp chính bằng run_coroutine_threadsafe; lỗi ghi log.
    """

    def __init__(self):
        self.theo_nguoi: dict[str, set[WebSocket]] = {}
        self.chu_de_cua: dict[WebSocket, set[str]] = {}
        self.theo_chu_de: dict[str, set[WebSocket]] = {}
        self.loop: asyncio.AbstractEventLoop | None = None
        self._cho_gui: set[str] = set()  # chủ đề đang chờ gộp
        self._hen_gui = None

    # ---------------------------------------------------------------- kết nối
    async def connect(self, nguoi_dung_id: str | None, websocket: WebSocket) -> None:
        await websocket.accept()
        if self.loop is None:
            self.loop = asyncio.get_running_loop()
        if nguoi_dung_id:
            self.theo_nguoi.setdefault(str(nguoi_dung_id), set()).add(websocket)
        self.chu_de_cua[websocket] = set()

    def disconnect(self, nguoi_dung_id: str | None, websocket: WebSocket | None = None) -> None:
        """Gỡ 1 kết nối (websocket=None: gỡ mọi kết nối của người đó — giữ tương thích cách gọi cũ)."""
        ds = [websocket] if websocket is not None else list(self.theo_nguoi.get(str(nguoi_dung_id), set()))
        for ws in ds:
            self._go(ws, nguoi_dung_id)

    def _go(self, websocket: WebSocket, nguoi_dung_id: str | None = None) -> None:
        for chu_de in self.chu_de_cua.pop(websocket, set()):
            nhom = self.theo_chu_de.get(chu_de)
            if nhom:
                nhom.discard(websocket)
                if not nhom:
                    self.theo_chu_de.pop(chu_de, None)
        khoa_nguoi = [str(nguoi_dung_id)] if nguoi_dung_id else [k for k, v in self.theo_nguoi.items() if websocket in v]
        for k in khoa_nguoi:
            nhom = self.theo_nguoi.get(k)
            if nhom:
                nhom.discard(websocket)
                if not nhom:
                    self.theo_nguoi.pop(k, None)

    def dang_ky(self, websocket: WebSocket, chu_de: list) -> None:
        """Thay toàn bộ danh sách chủ đề kết nối này theo dõi (bỏ chủ đề sai định dạng, tối đa SO_CHU_DE_TOI_DA)."""
        if websocket not in self.chu_de_cua:
            return
        moi = {str(c) for c in (chu_de or []) if isinstance(c, str) and _MAU_CHU_DE.match(c)}
        moi = set(sorted(moi)[:SO_CHU_DE_TOI_DA])
        cu = self.chu_de_cua[websocket]
        for c in cu - moi:
            nhom = self.theo_chu_de.get(c)
            if nhom:
                nhom.discard(websocket)
                if not nhom:
                    self.theo_chu_de.pop(c, None)
        for c in moi - cu:
            self.theo_chu_de.setdefault(c, set()).add(websocket)
        self.chu_de_cua[websocket] = moi

    async def _gui(self, websocket: WebSocket, du_lieu: dict) -> None:
        try:
            await websocket.send_json(du_lieu)
        except Exception:  # noqa: BLE001 — kết nối đã chết: gỡ, không làm hỏng việc gửi cho người khác
            self._go(websocket)

    # ---------------------------------------------------------------- gửi
    async def broadcast(self, nguoi_dung_id: str, noi_dung: str) -> None:
        """Đẩy THÔNG BÁO tới mọi kết nối của người dùng đang online. KHÔNG lưu bảng thong_bao — nơi gọi phải ghi
        thong_bao_repository.tao(...) TRƯỚC (DATABASE.md mục 6.1) để người offline vẫn đọc lại được."""
        for ws in list(self.theo_nguoi.get(str(nguoi_dung_id), set())):
            await self._gui(ws, {"noi_dung": noi_dung})

    async def gui_su_kien(self, nguoi_dung_id: str, du_lieu: dict) -> None:
        """Gửi 1 TÍN HIỆU (không lưu thong_bao) cho mọi kết nối của người dùng — có khóa "loai" để giao diện phân biệt với thông báo."""
        for ws in list(self.theo_nguoi.get(str(nguoi_dung_id), set())):
            await self._gui(ws, du_lieu)

    def nhan_tin_hieu_db(self, chu_de: list[str]) -> None:
        """Gọi TRONG vòng lặp chính khi DB phát NOTIFY: gom chủ đề, sau GOP_TIN_HIEU_GIAY mới gửi 1 lần (chống dồn dập)."""
        self._cho_gui.update(chu_de)
        if self._hen_gui is None:
            self._hen_gui = asyncio.get_running_loop().call_later(GOP_TIN_HIEU_GIAY, lambda: asyncio.ensure_future(self._xa_tin_hieu()))

    async def _xa_tin_hieu(self) -> None:
        self._hen_gui = None
        chu_de, self._cho_gui = self._cho_gui, set()
        theo_ket_noi: dict[WebSocket, list[str]] = {}
        for c in chu_de:
            for ws in self.theo_chu_de.get(c, set()):
                theo_ket_noi.setdefault(ws, []).append(c)
        for ws, ds in theo_ket_noi.items():
            await self._gui(ws, {"loai": "thay_doi", "chu_de": sorted(ds)})


manager = WebSocketManager()


def _chay_tren_vong_lap(coro) -> None:
    """Đưa 1 coroutine về chạy trên vòng lặp chính của app (nơi các WebSocket thuộc về), KHÔNG chờ kết quả; lỗi ghi log.
    Chưa có vòng lặp (chưa ai kết nối WebSocket, hoặc đang chạy unit test) thì bỏ qua — không có ai để gửi."""
    loop = manager.loop
    if loop is None or loop.is_closed():
        coro.close()
        return
    try:
        dang_o_vong_lap = asyncio.get_running_loop() is loop
    except RuntimeError:
        dang_o_vong_lap = False
    if dang_o_vong_lap:
        task = loop.create_task(coro)
    else:
        task = asyncio.run_coroutine_threadsafe(coro, loop)

    def _bao_loi(f):
        if not f.cancelled() and f.exception():
            logger.error("Gửi real-time lỗi: %r", f.exception())

    task.add_done_callback(_bao_loi)


def gui_su_kien_sync(nguoi_dung_id: str, du_lieu: dict) -> None:
    """Bản dùng từ code đồng bộ của gui_su_kien()."""
    _chay_tren_vong_lap(manager.gui_su_kien(nguoi_dung_id, du_lieu))


def broadcast_sync(nguoi_dung_id: str, noi_dung: str) -> None:
    """Bản dùng từ code đồng bộ của broadcast() — Service sync (chuyen_xe_service, gui_hang_service...) gọi hàm này."""
    _chay_tren_vong_lap(manager.broadcast(nguoi_dung_id, noi_dung))


# ---------------------------------------------------------------- nghe tín hiệu thay đổi từ DB (LISTEN thay_doi)
_nghe_da_chay = False


def bat_dau_nghe_db(dsn: str) -> None:
    """Chạy 1 luồng nền giữ 1 kết nối Postgres riêng LISTEN kênh 'thay_doi' (trigger ở migration 20261212_1100). Mất kết nối thì tự nối
    lại (chờ tăng dần tới 30 giây). Mỗi tín hiệu chuyển về vòng lặp chính để gửi cho các kết nối đang theo dõi chủ đề."""
    global _nghe_da_chay
    if _nghe_da_chay:
        return
    _nghe_da_chay = True
    threading.Thread(target=_vong_nghe, args=(dsn,), name="nghe-thay-doi-db", daemon=True).start()


def _vong_nghe(dsn: str) -> None:
    import json
    import select
    import time

    import psycopg2

    cho = 1
    while True:
        conn = None
        try:
            conn = psycopg2.connect(dsn)
            conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)
            with conn.cursor() as cur:
                cur.execute("LISTEN thay_doi;")
            logger.info("Real-time: đang nghe tín hiệu thay đổi từ DB")
            cho = 1
            while True:
                if select.select([conn], [], [], 60) == ([], [], []):
                    with conn.cursor() as cur:  # giữ kết nối sống qua pooler
                        cur.execute("SELECT 1")
                    continue
                conn.poll()
                chu_de: list[str] = []
                while conn.notifies:
                    tb = conn.notifies.pop(0)
                    try:
                        chu_de.extend(json.loads(tb.payload).get("chu_de") or [])
                    except ValueError:
                        continue
                loop = manager.loop
                if chu_de and loop is not None and not loop.is_closed():
                    loop.call_soon_threadsafe(manager.nhan_tin_hieu_db, chu_de)
        except Exception as e:  # noqa: BLE001
            logger.warning("Real-time: mất kết nối nghe DB (%r) — nối lại sau %ss", e, cho)
            time.sleep(cho)
            cho = min(30, cho * 2)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:  # noqa: BLE001
                    pass
