"""WebSocketManager (sửa 12/12/2026): nhiều kết nối / người, đăng ký chủ đề, gộp tín hiệu, gửi từ luồng khác về vòng lặp chính."""

import asyncio
import threading

from app.services import websocket_manager as wm

UUID1 = "11111111-1111-1111-1111-111111111111"
UUID2 = "22222222-2222-2222-2222-222222222222"


class WsGia:
    def __init__(self, hong=False):
        self.da_nhan = []
        self.hong = hong

    async def accept(self):
        pass

    async def send_json(self, du_lieu):
        if self.hong:
            raise RuntimeError("kết nối đã đóng")
        self.da_nhan.append(du_lieu)


def _chay(coro):
    return asyncio.run(coro)


def test_nhieu_tab_cung_nguoi_deu_nhan_thong_bao():
    m = wm.WebSocketManager()
    a, b = WsGia(), WsGia()

    async def kich_ban():
        await m.connect("u1", a)
        await m.connect("u1", b)
        await m.broadcast("u1", "xin chào")

    _chay(kich_ban())
    assert a.da_nhan == [{"noi_dung": "xin chào"}] and b.da_nhan == [{"noi_dung": "xin chào"}]


def test_dong_1_tab_tab_kia_van_nhan():
    m = wm.WebSocketManager()
    a, b = WsGia(), WsGia()

    async def kich_ban():
        await m.connect("u1", a)
        await m.connect("u1", b)
        m.disconnect("u1", a)
        await m.broadcast("u1", "x")

    _chay(kich_ban())
    assert a.da_nhan == [] and b.da_nhan == [{"noi_dung": "x"}]


def test_ket_noi_chet_tu_go_khong_lam_hong_nguoi_khac():
    m = wm.WebSocketManager()
    chet, song = WsGia(hong=True), WsGia()

    async def kich_ban():
        await m.connect("u1", chet)
        await m.connect("u1", song)
        await m.broadcast("u1", "x")

    _chay(kich_ban())
    assert song.da_nhan == [{"noi_dung": "x"}] and chet not in m.theo_nguoi["u1"]


def test_dang_ky_bo_chu_de_sai_va_gioi_han_so_luong():
    m = wm.WebSocketManager()
    a = WsGia()
    _chay(m.connect(None, a))
    m.dang_ky(a, [f"chuyen:{UUID1}", "rac", "chuyen:khong-phai-uuid", 123] + [f"tuyen:{UUID2[:-2]}{i:02d}" for i in range(80)])
    assert f"chuyen:{UUID1}" in m.chu_de_cua[a] and len(m.chu_de_cua[a]) == wm.SO_CHU_DE_TOI_DA
    m.dang_ky(a, [])
    assert m.chu_de_cua[a] == set() and not m.theo_chu_de


def test_tin_hieu_db_gop_va_chi_toi_dung_chu_de():
    m = wm.WebSocketManager()
    a, b = WsGia(), WsGia()

    async def kich_ban():
        await m.connect(None, a)
        await m.connect("u2", b)
        m.dang_ky(a, [f"chuyen:{UUID1}"])
        m.dang_ky(b, [f"tuyen:{UUID2}"])
        for _ in range(5):
            m.nhan_tin_hieu_db([f"chuyen:{UUID1}"])
        await asyncio.sleep(wm.GOP_TIN_HIEU_GIAY + 0.2)

    _chay(kich_ban())
    assert a.da_nhan == [{"loai": "thay_doi", "chu_de": [f"chuyen:{UUID1}"]}] and b.da_nhan == []


def test_broadcast_sync_tu_luong_khac_ve_dung_vong_lap():
    """Route đồng bộ chạy ở luồng khác gọi broadcast_sync → tin tới được kết nối thuộc vòng lặp chính."""
    m = wm.WebSocketManager()
    a = WsGia()
    cu = wm.manager
    wm.manager = m
    try:
        async def kich_ban():
            await m.connect("u1", a)
            m.loop = asyncio.get_running_loop()
            t = threading.Thread(target=wm.broadcast_sync, args=("u1", "từ luồng khác"))
            t.start()
            await asyncio.get_running_loop().run_in_executor(None, t.join)
            await asyncio.sleep(0.1)

        _chay(kich_ban())
    finally:
        wm.manager = cu
    assert a.da_nhan == [{"noi_dung": "từ luồng khác"}]


def test_chua_co_vong_lap_thi_bo_qua_khong_loi():
    m = wm.WebSocketManager()
    cu = wm.manager
    wm.manager = m
    try:
        wm.broadcast_sync("u1", "x")  # không có ai kết nối, không có vòng lặp — không ném lỗi
    finally:
        wm.manager = cu
