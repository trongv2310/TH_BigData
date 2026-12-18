"""
GĐ08: dựng slide báo cáo cuối kỳ trên đúng mẫu slide đề xuất, kèm lời thuyết trình (notes) và file kịch bản.

    python pipeline/tools/tao_slide_bao_cao.py            # ra docs/bao-cao/Nhom4_Slide_BaoCao_BigData_CO.pptx + KICH_BAN_THUYET_TRINH.md
    python pipeline/tools/tao_slide_bao_cao.py --pdf      # thêm bản PDF (PowerPoint qua COM)
    python pipeline/tools/tao_slide_bao_cao.py --png DIR  # thêm ảnh PNG từng slide để soát

Mẫu: SlideDeXuat/Slide_DeXuat_DoAn_BigData_CO_VeTinh.pptx (chỉ đọc). Giữ slide 1 (bìa), 9 (kiến trúc), 19 (cảm ơn) rồi sửa chữ;
các slide khác dựng mới với nền ảnh băng HUIT chép từ slide mẫu. Mọi số lấy từ docs/nhat-ky/00–06 và metrics/so_do.jsonl.
Sửa câu chữ hay số thì sửa ở đây rồi chạy lại, không sửa tay file .pptx.
"""
import argparse
import copy
import io
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

GOC = Path(__file__).resolve().parents[2]
MAU = GOC / "SlideDeXuat" / "Slide_DeXuat_DoAn_BigData_CO_VeTinh.pptx"
RA = GOC / "docs" / "bao-cao" / "Nhom4_Slide_BaoCao_BigData_CO.pptx"
KICH_BAN = GOC / "docs" / "bao-cao" / "KICH_BAN_THUYET_TRINH.md"
HINH = GOC / "docs" / "hinh"
MC = HINH / "minh-chung"

XANH_DAM, XANH, NEN_THE, VIEN = "0B4A8F", "1F6FC5", "EEF4FB", "C9D8EC"
CHU, CHU_PHU, VANG, CAM, NEN_CAM, XAM_MUI_TEN, XANH_LA = "1F2937", "475569", "F2B705", "C2410C", "FDEDE4", "7B93B5", "0E7C74"
NEN_LA = "E6F4F1"
NGUOI = {"T": "Tống Văn Trọng", "K": "Hồ Sĩ Khải", "Đ": "Cao Hải Đăng", "S": "Huỳnh Quang Sang"}
TEN_NGAN = {"T": "Trọng", "K": "Khải", "Đ": "Đăng", "S": "Sang"}

# icon trong slide mẫu: tên -> (số slide, vị trí shape)
ICON = {"flame": (9, 8), "pin": (2, 10), "satellite": (9, 4), "bulb": (3, 5), "map": (3, 10), "bell": (9, 59),
        "download": (9, 47), "drive": (9, 36), "zap": (9, 41), "radio": (9, 12), "bar": (9, 71), "db": (9, 67),
        "timer": (4, 12), "layers": (4, 19), "shield": (4, 26), "cloud": (9, 16), "check": (8, 7), "line": (8, 17),
        "flow": (9, 21), "scissors": (9, 26), "filter": (9, 31), "send": (9, 51), "search": (10, 5), "filecode": (10, 17),
        "table": (10, 29), "calendar": (11, 18), "box": (11, 23), "grid": (12, 5), "wind": (12, 15), "brain": (12, 20),
        "alert": (13, 40), "dashboard": (14, 34), "present": (14, 39), "key": (15, 27), "memory": (15, 34),
        "server": (16, 12), "filetext": (17, 40), "monitor": (17, 50), "target": (18, 5), "help": (19, 3)}


def rgb(h):
    return RGBColor.from_string(h)


class Bo:
    """Giữ bản trình chiếu đang dựng, icon, nền, và danh sách slide kèm lời nói cho kịch bản."""

    def __init__(self):
        self.prs = Presentation(str(MAU))
        goc = list(self.prs.slides)
        self.mau = {i + 1: s for i, s in enumerate(goc)}
        self.icon_goc = {}
        for ten, (si, j) in ICON.items():
            self.icon_goc[ten] = list(goc[si - 1].shapes)[j].image.blob
        nen = [s for s in goc[1].shapes if s.name == "Freeform 2"][0]
        self.nen_xml = nen._element
        self.nen_anh = goc[1].part.related_part(nen._element.xpath(".//a:blip/@r:embed")[0])
        self.icon_cache = {}
        self.thu_tu = []          # slide theo thứ tự trình chiếu
        self.loi = []             # (tiêu đề, người, giây, lời nói)

    # ---------- slide ----------
    def slide_moi(self, tieu_de, nguoi, giay, loi):
        sl = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        e = copy.deepcopy(self.nen_xml)
        rid = sl.part.relate_to(self.nen_anh, RT.IMAGE)
        e.xpath(".//a:blip")[0].set(qn("r:embed"), rid)
        sl.shapes._spTree.insert(2, e)
        self.dang_ky(sl, tieu_de, nguoi, giay, loi)
        if tieu_de:
            chu(sl, 0.8, 1.28, 18.4, 0.85, tieu_de, 40, XANH_DAM, True, anchor=MSO_ANCHOR.MIDDLE)
            hop(sl, 0.8, 2.18, 1.1, 0.1, VANG, tron=50000)
        return sl

    def dang_ky(self, sl, tieu_de, nguoi, giay, loi):
        self.thu_tu.append(sl)
        self.loi.append((tieu_de, nguoi, giay, loi))
        sl.notes_slide.notes_text_frame.text = f"[{TEN_NGAN[nguoi]}] {loi}"

    def icon(self, ten, mau=XANH_DAM):
        k = (ten, mau)
        if k not in self.icon_cache:
            im = Image.open(io.BytesIO(self.icon_goc[ten])).convert("RGBA")
            r, g, b = rgb(mau)
            a = im.getchannel("A")
            im = Image.new("RGBA", im.size, (r, g, b, 255))
            im.putalpha(a)
            buf = io.BytesIO()
            im.save(buf, "PNG")
            self.icon_cache[k] = buf.getvalue()
        return io.BytesIO(self.icon_cache[k])


B = None   # Bo, gán trong main


# ---------- hình khối cơ bản ----------
def hop(sl, x, y, w, h, nen=NEN_THE, vien=None, tron=6000, hinh=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = sl.shapes.add_shape(hinh, Inches(x), Inches(y), Inches(w), Inches(h))
    if hinh == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = tron / 100000
    if nen:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(nen)
    else:
        s.fill.background()
    if vien:
        s.line.color.rgb = rgb(vien)
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def chu(sl, x, y, w, h, noi_dung, co=18, mau=CHU, dam=False, canh=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, gian=1.0,
        sau=0):
    """noi_dung: chuỗi (xuống dòng = đoạn mới) hoặc list đoạn; mỗi đoạn là chuỗi hoặc list (chữ, {dam, mau, co})."""
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    doan = noi_dung.split("\n") if isinstance(noi_dung, str) else noi_dung
    for i, d in enumerate(doan):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = canh
        p.line_spacing = gian
        if sau:
            p.space_after = Pt(sau)
        runs = [(d, {})] if isinstance(d, str) else d
        for t, kieu in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = "Arial"
            f.size = Pt(kieu.get("co", co))
            f.bold = kieu.get("dam", dam)
            f.color.rgb = rgb(kieu.get("mau", mau))
    return tb


def so_trang(sl, n):
    chu(sl, 18.45, 10.05, 0.8, 0.4, str(n), 20, "000000", canh=PP_ALIGN.RIGHT)


def anh(sl, duong_dan, x, y, w, h, vien=True, canh="giua"):
    """Đặt ảnh vừa khung (x, y, w, h), giữ tỉ lệ; trả về (x, y, w, h) thật."""
    iw, ih = Image.open(duong_dan).size
    tl = min(w / iw, h / ih)
    rw, rh = iw * tl, ih * tl
    rx = x + (w - rw) / 2 if canh == "giua" else x
    ry = y + (h - rh) / 2 if canh == "giua" else y
    p = sl.shapes.add_picture(str(duong_dan), Inches(rx), Inches(ry), Inches(rw), Inches(rh))
    if vien:
        p.line.color.rgb = rgb(VIEN)
        p.line.width = Pt(1)
    return rx, ry, rw, rh


def chu_thich(sl, x, y, w, t, canh=PP_ALIGN.LEFT):
    chu(sl, x, y, w, 0.35, t, 14, CHU_PHU, canh=canh)


def icon_tron(sl, ten, x, y, d=0.9, nen=XANH, mau="FFFFFF"):
    hop(sl, x, y, d, d, nen, hinh=MSO_SHAPE.OVAL)
    k = d * 0.56
    sl.shapes.add_picture(B.icon(ten, mau), Inches(x + (d - k) / 2), Inches(y + (d - k) / 2), Inches(k), Inches(k))


def icon_tran(sl, ten, x, y, k=0.5, mau=XANH_DAM):
    sl.shapes.add_picture(B.icon(ten, mau), Inches(x), Inches(y), Inches(k), Inches(k))


def mui_ten(sl, x1, y1, x2, y2, mau=XAM_MUI_TEN, day=1.5):
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(mau)
    c.line.width = Pt(day)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


def the(sl, x, y, w, h, ten_icon, tieu_de, than, co_than=17, nen=NEN_THE, co_td=20):
    """Thẻ nền nhạt: icon tròn + tiêu đề đậm + mô tả."""
    hop(sl, x, y, w, h, nen)
    icon_tron(sl, ten_icon, x + 0.22, y + 0.22, 0.78)
    chu(sl, x + 1.2, y + 0.2, w - 1.4, 0.55, tieu_de, co_td, XANH_DAM, True, anchor=MSO_ANCHOR.MIDDLE)
    chu(sl, x + 1.2, y + 0.8, w - 1.4, h - 0.95, than, co_than, CHU, gian=1.05)


def o_so(sl, x, y, w, h, so, mo_ta, nen=NEN_THE, mau_so=XANH_DAM, co_so=32, co_mt=16, thanh=XANH_DAM):
    """Ô số liệu: thanh màu bên trái, số lớn, mô tả nhỏ bên dưới."""
    hop(sl, x, y, w, h, nen, tron=4000)
    hop(sl, x, y, 0.12, h, thanh, hinh=MSO_SHAPE.RECTANGLE)
    chu(sl, x + 0.35, y + 0.15, w - 0.5, 0.75, so, co_so, mau_so, True, anchor=MSO_ANCHOR.MIDDLE)
    chu(sl, x + 0.35, y + 0.92, w - 0.5, h - 1.0, mo_ta, co_mt, CHU, gian=1.0)


def ghi_chu_cam(sl, x, y, w, h, nhan, noi_dung, co=17):
    hop(sl, x, y, w, h, NEN_CAM)
    icon_tran(sl, "alert", x + 0.25, y + (h - 0.5) / 2, 0.5, CAM)
    chu(sl, x + 0.95, y + 0.1, w - 1.15, h - 0.2, [[(nhan, {"dam": True, "mau": CAM}), (noi_dung, {})]], co,
        anchor=MSO_ANCHOR.MIDDLE)


def bang(sl, x, y, w, rong_cot, hang, co=16, cao=0.5, dau=True, canh_cot=None, dam_cot0=False, to_hang=None):
    """Bảng thật của PowerPoint; hàng đầu là tiêu đề nền xanh đậm."""
    gf = sl.shapes.add_table(len(hang), len(rong_cot), Inches(x), Inches(y), Inches(w), Inches(cao * len(hang)))
    tb = gf.table
    tong = sum(rong_cot)
    for j, r in enumerate(rong_cot):
        tb.columns[j].width = Inches(w * r / tong)
    for i, dong in enumerate(hang):
        tb.rows[i].height = Inches(cao)
        for j, gia_tri in enumerate(dong):
            c = tb.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.1)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            if dau and i == 0:
                c.fill.fore_color.rgb = rgb(XANH_DAM)
            elif to_hang and i in to_hang:
                c.fill.fore_color.rgb = rgb(to_hang[i])
            else:
                c.fill.fore_color.rgb = rgb(NEN_THE if i % 2 else "FFFFFF")
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = (canh_cot[j] if canh_cot else PP_ALIGN.LEFT)
            r = p.add_run()
            r.text = str(gia_tri)
            f = r.font
            f.name = "Arial"
            f.size = Pt(co)
            f.bold = (dau and i == 0) or (dam_cot0 and j == 0)
            f.color.rgb = rgb("FFFFFF" if dau and i == 0 else CHU)
    return gf


def chuoi_buoc(sl, buoc, y, x0=0.8, x1=19.2, d=1.15, co_td=20, co_mt=16, mau_cuoi=None):
    """Chuỗi bước: vòng tròn icon nối mũi tên, tiêu đề, mô tả dưới (giống slide 13 đề xuất)."""
    n = len(buoc)
    o = (x1 - x0) / n
    for i, (ic, td, mt) in enumerate(buoc):
        cx = x0 + o * i + o / 2
        nen = mau_cuoi if (mau_cuoi and i == n - 1) else XANH_DAM
        icon_tron(sl, ic, cx - d / 2, y, d, nen)
        if i < n - 1:
            mui_ten(sl, cx + d / 2 + 0.12, y + d / 2, cx + o - d / 2 - 0.12, y + d / 2)
        chu(sl, cx - o / 2 + 0.05, y + d + 0.15, o - 0.1, 0.5, td, co_td, XANH_DAM, True, PP_ALIGN.CENTER)
        chu(sl, cx - o / 2 + 0.1, y + d + 0.68, o - 0.2, 1.3, mt, co_mt, CHU, canh=PP_ALIGN.CENTER, gian=1.05)


def dat_chu(shape, text, co=None):
    """Đổi chữ của shape có sẵn, giữ định dạng run đầu."""
    tf = shape.text_frame
    p0 = tf.paragraphs[0]
    for p in tf.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    for r in p0.runs[1:]:
        r._r.getparent().remove(r._r)
    dong = text.split("\n")
    p0.runs[0].text = dong[0]
    if co:
        p0.runs[0].font.size = Pt(co)
    for t in dong[1:]:
        e = copy.deepcopy(p0._p)
        p0._p.getparent().append(e)
        e.xpath(".//a:t")[0].text = t


def shape_ten(sl, ten):
    return [s for s in sl.shapes if s.name == ten][0]


# ============================ NỘI DUNG ============================

def s_bia():
    sl = B.mau[1]
    dat_chu(shape_ten(sl, "TextBox 2"), "MÔN THỰC HÀNH BIG DATA · BÁO CÁO ĐỒ ÁN")
    dat_chu(shape_ten(sl, "TextBox 3"), "HỆ THỐNG BIG DATA GIÁM SÁT KHÍ CO VÀ ĐIỂM CHÁY TRÊN VIỆT NAM\n"
                                        "THEO THỜI GIAN GẦN THỰC TỪ DỮ LIỆU VỆ TINH", co=32)
    dat_chu(shape_ten(sl, "TextBox 4"), "Sentinel-5P TROPOMI · NASA FIRMS · Open-Meteo · HDFS, Spark on YARN, Kafka, "
                                        "Spark Structured Streaming")
    B.dang_ky(sl, "Bìa", "K", 30,
              "Em xin chào thầy và các bạn. Em là Hồ Sĩ Khải, đại diện nhóm 4 lớp 14DHTH05 báo cáo đồ án môn Thực hành Big Data: hệ thống Big Data "
              "giám sát khí CO và điểm cháy trên Việt Nam theo thời gian gần thực từ dữ liệu vệ tinh. Nhóm gồm Hồ Sĩ Khải, "
              "Tống Văn Trọng, Cao Hải Đăng và Huỳnh Quang Sang. Mỗi bạn trình bày liền một lượt phần mình đã làm, cuối buổi là demo chạy thật.")


def s_noi_dung():
    sl = B.slide_moi("Nội dung trình bày", "K", 25,
                     "Bài trình bày đi theo phần việc của từng người, mỗi người nói một lượt. Em trình bày bài toán và dữ liệu. Đăng "
                     "trình bày kiến trúc, lưu trữ phân tán và cách chạy lại cả hệ thống. Trọng trình bày xử lý batch, kết quả phân tích "
                     "và học máy. Sang trình bày luồng gần thực, dashboard, tổng kết và demo. Cuối cùng là phần hỏi đáp.")
    muc = [("1", "Bài toán và dữ liệu", "Khải", "satellite"),
           ("2", "Kiến trúc, lưu trữ phân tán, tái lập", "Đăng", "server"),
           ("3", "Xử lý batch, phân tích, học máy", "Trọng", "brain"),
           ("4", "Streaming, dashboard, tổng kết", "Sang", "zap"),
           ("5", "Demo chạy thật", "Sang", "monitor"),
           ("6", "Hỏi và đáp", "cả nhóm", "target")]
    for i, (so, td, ai, ic) in enumerate(muc):
        cot, hang_ = i % 2, i // 2
        x, y = 0.8 + cot * 9.3, 2.75 + hang_ * 2.3
        hop(sl, x, y, 9.0, 2.0, NEN_THE)
        hop(sl, x, y, 1.5, 2.0, XANH_DAM, tron=6000)
        chu(sl, x, y, 1.5, 2.0, so, 54, "FFFFFF", True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        icon_tran(sl, ic, x + 1.85, y + 0.45, 0.6, XANH)
        chu(sl, x + 2.7, y + 0.35, 6.1, 0.9, td, 24, XANH_DAM, True, anchor=MSO_ANCHOR.MIDDLE)
        chu(sl, x + 2.7, y + 1.2, 6.1, 0.5, f"Trình bày: {ai}", 18, CHU_PHU)
    return sl


def s_bai_toan():
    sl = B.slide_moi("Bài toán, câu hỏi và mục tiêu", "K", 45,
                     "CO sinh ra khi đốt cháy không hoàn toàn: giao thông, công nghiệp, đốt sinh khối, cháy rừng. Trạm mặt đất chỉ đo "
                     "tại điểm, còn vệ tinh Sentinel-5P đo cột CO phủ cả nước mỗi ngày. Nhóm đặt ba câu hỏi: CO thay đổi theo vùng và "
                     "mùa ra sao, điểm cháy liên hệ thế nào với CO tăng, và có cảnh báo được ô CO cao gần thời gian thực không. "
                     "Phạm vi là khung Việt Nam, hai năm 2024–2025, lưới ô 0,1 độ. Bên phải là năm mục tiêu kỹ thuật.")
    chu(sl, 0.8, 2.55, 9.0, 0.5, "Ba câu hỏi cần trả lời", 22, XANH_DAM, True)
    cau = [("map", "CO thay đổi theo vùng và theo mùa ra sao?"),
           ("flame", "Điểm cháy FIRMS liên hệ thế nào với CO tăng?"),
           ("bell", "Có cảnh báo được ô CO cao gần thời gian thực?")]
    for i, (ic, t) in enumerate(cau):
        y = 3.2 + i * 1.3
        hop(sl, 0.8, y, 9.0, 1.1, NEN_THE)
        icon_tron(sl, ic, 1.0, y + 0.15, 0.8)
        chu(sl, 2.05, y, 7.6, 1.1, t, 21, CHU, True, anchor=MSO_ANCHOR.MIDDLE)
    hop(sl, 0.8, 7.2, 9.0, 2.0, "FFFFFF", VIEN)
    chu(sl, 1.05, 7.35, 8.5, 1.8, [
        [("Phạm vi", {"dam": True, "mau": XANH_DAM})],
        "• Khung Việt Nam: lon 102,1–109,5 · lat 8,2–23,4",
        "• Lịch sử 01/01/2024–31/12/2025 (731 ngày); lưới ô 0,1° (~11 km)",
        "• Đại lượng: cột CO (mol/m²), vệ tinh đo cả cột khí"], 18, gian=1.1)
    chu(sl, 10.4, 2.55, 8.8, 0.5, "Mục tiêu kỹ thuật", 22, XANH_DAM, True)
    mt = [("download", "Thu thập NetCDF, CSV, JSON từ NASA và Open-Meteo, cắt khung VN ngay tại nguồn"),
          ("drive", "Lưu trên HDFS dạng Parquet, phân vùng theo ngày, nhân bản 2"),
          ("zap", "Phân tích bằng Spark trên YARN: Spark SQL, tương quan, K-Means, hồi quy GBT"),
          ("send", "Luồng gần thực Kafka + Structured Streaming, cảnh báo ô vượt ngưỡng P95"),
          ("bar", "Trực quan: bản đồ, biểu đồ, dashboard 9 màn")]
    for i, (ic, t) in enumerate(mt):
        y = 3.2 + i * 1.29
        hop(sl, 10.4, y, 8.8, 1.12, NEN_THE)
        icon_tran(sl, ic, 10.65, y + 0.3, 0.52, XANH)
        chu(sl, 11.45, y, 7.55, 1.12, t, 18, CHU, anchor=MSO_ANCHOR.MIDDLE)
    return sl


def s_ket_qua_chinh():
    sl = B.slide_moi("Kết quả chính: trả lời ba câu hỏi", "T", 50,
                     "Tóm lại phần phân tích, đây là câu trả lời ngắn cho ba câu hỏi ban đầu. Một: cột CO mùa khô cao hơn mùa mưa 1,49 lần trên cả nước, Hà Nội cao nhất "
                     "với 0,058 mol trên mét vuông. Hai: điểm cháy có liên hệ dương nhưng yếu; mạnh nhất ở Tây Bắc mùa khô với độ trễ hai "
                     "ngày, hệ số 0,219. Ba: cảnh báo gần thực làm được trên dữ liệu thật của NASA; NASA mất khoảng 45 phút để phát file, "
                     "hệ thống chỉ thêm khoảng 40 giây, và khi phát lại tháng 3 năm 2025 rồi tính lại bằng batch thì khớp 100 phần trăm. "
                     "Phần luồng gần thực này bạn Sang trình bày ngay sau đây.")
    cot = [("map", "CO theo vùng, mùa", "1,49 lần",
            ["Mùa khô (T1–T4) so với mùa mưa (T6–T10), cả nước 0,0430 / 0,0288 mol/m²",
             "Hà Nội cao nhất: 0,0580 mùa khô", "K-Means tách 2 cụm Bắc / Nam"]),
           ("flame", "CO và điểm cháy", "r = 0,219",
            ["Dương nhưng yếu; mạnh nhất Tây Bắc mùa khô, trễ 2 ngày", "Cả nước 0,07–0,10; mùa mưa gần 0",
             "GBT chỉ hơn mốc khí hậu 1,3%"]),
           ("bell", "Cảnh báo gần thực", "~40 giây",
            ["Dữ liệu thật NASA: từ lúc thấy file tới cảnh báo", "NASA phát file sau 43–51 phút (16–17/12)",
             "Phát lại 03/2025: khớp batch 100% / 99,65%"])]
    for i, (ic, td, so, dong) in enumerate(cot):
        x = 0.8 + i * 6.2
        hop(sl, x, 2.6, 5.8, 6.6, NEN_THE)
        icon_tron(sl, ic, x + 0.3, 2.85, 0.95)
        chu(sl, x + 1.45, 2.85, 4.2, 0.95, td, 24, XANH_DAM, True, anchor=MSO_ANCHOR.MIDDLE)
        hop(sl, x + 0.3, 4.1, 5.2, 1.55, XANH_DAM)
        chu(sl, x + 0.3, 4.1, 5.2, 1.55, so, 48, "FFFFFF", True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        chu(sl, x + 0.35, 5.95, 5.1, 3.1, ["• " + d for d in dong], 20, gian=1.05, sau=10)
    return sl


def s_phan_cong():
    sl = B.slide_moi("Phân công công việc", "K", 35,
                     "Phân công giữ đúng như slide đề xuất, và thứ tự trình bày hôm nay đi theo đúng phần việc. Em phụ trách thu thập và "
                     "kiểm tra dữ liệu. Đăng phụ trách hạ tầng HDFS, YARN, Spark, lưu trữ và tích hợp chạy cả pipeline. Trọng phụ trách "
                     "Spark SQL, phân tích và học máy. Sang phụ trách Kafka, Structured Streaming và dashboard. Mỗi giai đoạn đều có nhật ký "
                     "ghi người làm, số đo và quyết định.")
    hang = [["STT", "MSSV", "Họ tên", "Công việc đã làm", "Giai đoạn"],
            ["1", "2001230365", "Hồ Sĩ Khải", "Thu thập Sentinel-5P qua NASA Harmony, FIRMS, Open-Meteo, ranh giới GADM; "
                                              "thí nghiệm cắt dữ liệu; đếm đối chiếu 7.987.247 điểm ảnh", "02, 03"],
            ["2", "2001230990", "Tống Văn Trọng", "Spark SQL, bảng ô–ngày 3,3 triệu dòng; tương quan có trễ, K-Means, GBT, "
                                                  "ngưỡng P95; khảo sát dữ liệu ban đầu", "00, 04, 05"],
            ["3", "2001230174", "Cao Hải Đăng", "Cụm HDFS 4 DataNode + YARN + Spark; lưu trữ Parquet, thí nghiệm định dạng, "
                                                "phân vùng, nhân bản; chạy cả pipeline một lệnh", "01, 03, tích hợp"],
            ["4", "2001230757", "Huỳnh Quang Sang", "Kafka, Spark Structured Streaming, cảnh báo P95, kiểm chéo stream–batch; "
                                                    "dashboard 8 màn, 11 test API", "06, 07"]]
    bang(sl, 0.8, 2.6, 18.4, [0.7, 1.9, 2.9, 10.4, 2.1], hang, 18, 1.25,
         canh_cot=[PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER])
    chu_thich(sl, 0.8, 9.15, 18.4, "Mỗi thành viên đóng góp 25%. Bảng chi tiết và việc giai đoạn cuối: báo cáo Word, "
                                    "docs/bao-cao/PHAN_CONG.md. Mỗi nhật ký giai đoạn (docs/nhat-ky/) ghi người làm.")
    return sl


def s_du_lieu():
    sl = B.slide_moi("Dữ liệu thu thập được (01/2024–12/2025)", "K", 50,
                     "Phần đầu tiên là dữ liệu. Nhóm thu thập bốn nguồn cho 731 ngày. Nguồn chính là Sentinel-5P: tải được "
                     "1.045 trên 1.050 quỹ đạo bay qua Việt Nam, 5 quỹ đạo thiếu chỉ chạm mép khung nên không có điểm ảnh; sau khi cắt chỉ "
                     "còn 488 MB nhưng có gần 8 triệu điểm ảnh có giá trị CO. FIRMS có 241.457 điểm cháy. Open-Meteo cho thời tiết theo giờ "
                     "tại 137 điểm lưới và CO mô hình CAMS chỉ để đối chiếu xu hướng. Ranh giới GADM dùng làm mặt nạ đất liền và vẽ bản đồ.")
    nguon = [("satellite", "Sentinel-5P TROPOMI CO · NetCDF (L2)",
              "1.045 / 1.050 quỹ đạo · 488 MB sau khi cắt · 7.987.247 điểm ảnh có giá trị CO"),
             ("flame", "NASA FIRMS · CSV",
              "241.457 điểm cháy (2024: 138.739; 2025: 102.718) · VIIRS S-NPP, NOAA-20, MODIS · 18,5 MB"),
             ("cloud", "Open-Meteo · JSON",
              "Thời tiết 137 điểm lưới 0,5° × 17.544 giờ = 2.403.528 dòng · CO mô hình CAMS 42 điểm, 736.848 dòng (đối chiếu)"),
             ("map", "GADM 4.1 · ranh giới",
              "Việt Nam và 63 tỉnh: mặt nạ đất liền (ô ≥ 50% đất liền), gán tỉnh, vùng, vẽ bản đồ")]
    for i, (ic, td, mt) in enumerate(nguon):
        the(sl, 0.8, 2.6 + i * 1.78, 12.2, 1.6, ic, td, mt, 17)
    hop(sl, 13.4, 2.6, 5.8, 6.94, XANH_DAM)
    chu(sl, 13.75, 2.85, 5.1, 0.5, "Tổng quan", 22, "FFFFFF", True)
    ds = [("731", "ngày, 01/01/2024–31/12/2025"), ("~0,64 GB", "dữ liệu thô tải về"),
          ("27,8 triệu", "dòng trong 8 bảng trên HDFS"), ("99,5%", "quỹ đạo CMR có file")]
    for i, (so, mt) in enumerate(ds):
        y = 3.5 + i * 1.5
        chu(sl, 13.75, y, 5.1, 0.7, so, 34, VANG, True)
        chu(sl, 13.75, y + 0.68, 5.1, 0.6, mt, 17, "FFFFFF")
    return sl


def s_thu_thap():
    sl = B.slide_moi("Thu thập: cắt dữ liệu ngay tại nguồn", "K", 50,
                     "Mỗi file Sentinel-5P là cả một vòng quỹ đạo toàn cầu, khoảng 226 MB, trong khi phần Việt Nam rất nhỏ. Nhóm thử ba cách "
                     "trên cùng ba quỹ đạo: cắt khung giữ mọi biến được 1,43 MB, cắt khung và chỉ lấy khoảng 11 biến cần dùng còn 0,30 MB, "
                     "tải nguyên file là 226 MB. Cả ba cho đúng cùng số điểm ảnh. Nhóm chọn cách B, nhỏ hơn tải nguyên file khoảng 750 lần. "
                     "Script tải theo tháng, 4 luồng song song; job nào kẹt quá 4 phút thì huỷ và lấy lẻ phần thiếu. 24 tháng tải trong "
                     "4.612 giây.")
    chuoi_buoc(sl, [("search", "Tìm quỹ đạo", "NASA CMR theo khung VN, ngày"),
                    ("scissors", "Cắt ở nguồn", "Harmony: khung VN + ~11 biến"),
                    ("download", "Tải theo tháng", "4 luồng, ghi danh sách theo dõi"),
                    ("timer", "Chống kẹt", "kẹt > 240 s: huỷ, lấy lẻ"),
                    ("check", "Đếm lại", "đối chiếu số quỹ đạo, số điểm ảnh")], 2.65, d=1.0, co_td=19, co_mt=16)
    rx, ry, rw, rh = anh(sl, HINH / "02-cat-s5p-dung-luong.png", 0.8, 4.95, 10.6, 4.3, canh="tren")
    chu_thich(sl, 0.8, ry + rh + 0.08, 10.6, "Thí nghiệm cat_s5p, 3 quỹ đạo 10–11/03/2024, trục log (nhật ký 02).")
    ds = [("A", "Cắt khung, giữ mọi biến", "1,43 MB · 33,7 s / quỹ đạo", NEN_THE, CHU),
          ("B", "Cắt khung + chỉ biến cần (chọn)", "0,30 MB · 22,3 s / quỹ đạo", XANH_DAM, "FFFFFF"),
          ("C", "Tải nguyên file toàn cầu", "226 MB · 8,1 s / quỹ đạo", NEN_THE, CHU)]
    for i, (k, td, so, nen, mau) in enumerate(ds):
        y = 4.95 + i * 1.47
        hop(sl, 11.7, y, 7.5, 1.3, nen)
        chu(sl, 11.9, y, 0.7, 1.3, k, 32, VANG if nen == XANH_DAM else XANH_DAM, True, anchor=MSO_ANCHOR.MIDDLE)
        chu(sl, 12.65, y + 0.15, 6.4, 0.5, td, 19, mau, True)
        chu(sl, 12.65, y + 0.68, 6.4, 0.5, so, 19, mau)
    return sl


def s_chat_luong():
    sl = B.slide_moi("Chất lượng dữ liệu: thô thật, phải tự lọc", "K", 50,
                     "Dữ liệu là mức L2: giá trị CO của từng điểm ảnh, từng lần quét, chưa gộp, chưa làm sạch. Trong khung Việt Nam hai năm "
                     "có 14,15 triệu điểm ảnh, chỉ 56,4 phần trăm có giá trị CO vì mây che, và 46,1 phần trăm dùng được với cờ chất lượng "
                     "qa lớn hơn 0,5. Cờ qa thực tế chỉ có bốn mức như hình: 0; 0,4; 0,7 và 1,0. Mức 0,7 chiếm gần ba phần tư, nên ngưỡng "
                     "0,5 giữ 81,6 phần trăm, còn nâng lên 0,7 thì chỉ còn 7,9 phần trăm, không đủ phủ. Nhóm giữ ngưỡng 0,5 như ESA khuyên.")
    anh(sl, HINH / "04-phan-bo-qa.png", 0.8, 2.6, 9.6, 5.4)
    chu_thich(sl, 0.8, 8.05, 9.6, "Phân bố qa_value trên 7.987.247 điểm ảnh có giá trị CO (nhật ký 04).")
    pheu = [("14.150.799", "điểm ảnh trong khung VN, 2 năm", XANH_DAM),
            ("7.987.247", "có giá trị CO (56,4%)", XANH),
            ("6.518.835", "qa > 0,5: dùng được (46,1%)", XANH_LA)]
    for i, (so, mt, nen) in enumerate(pheu):
        y = 2.6 + i * 1.12
        x, w = 10.9 + i * 0.4, 8.3 - i * 0.8   # phễu: hẹp dần, căn giữa
        hop(sl, x, y, w, 0.95, nen)
        chu(sl, x + 0.3, y, 3.0, 0.95, so, 26, "FFFFFF", True, anchor=MSO_ANCHOR.MIDDLE)
        chu(sl, x + 3.3, y, w - 3.5, 0.95, mt, 17, "FFFFFF", anchor=MSO_ANCHOR.MIDDLE)
    o_so(sl, 10.9, 6.15, 4.0, 1.75, "81,6%", "giữ lại với qa > 0,5", co_so=30)
    o_so(sl, 15.2, 6.15, 4.0, 1.75, "7,9%", "nếu nâng ngưỡng lên qa > 0,7", co_so=30, mau_so=CAM, thanh=CAM)
    ghi_chu_cam(sl, 0.8, 8.55, 18.4, 1.05, "Mây che: ",
                "trung bình chỉ 1.230 / 2.787 ô đất liền VN (44,1%) có CO dùng được mỗi ngày, ít nhất 33 ô. "
                "Vì vậy luôn báo độ phủ và gộp theo tháng, mùa khi cần.", 17)
    return sl


def s_5v():
    sl = B.slide_moi("Vì sao đây là bài toán Big Data: 5V đo được", "K", 50,
                     "Năm chữ V với số đo thật. Volume: nếu tải nguyên file thì khoảng 115 GB mỗi năm; cắt tại nguồn còn 488 MB cho hai năm, "
                     "chính việc cắt này là một bước xử lý dữ liệu lớn. Velocity: NASA phát file gần thực sau 43 đến 51 phút, hệ thống "
                     "xử lý tới 14.941 bản ghi mỗi giây. Variety: ba định dạng NetCDF, CSV, JSON, khác độ phân giải. Veracity: chỉ 46,1 "
                     "phần trăm điểm ảnh dùng được. Value: cảnh báo từng ô CO cao, bản đồ theo mùa, so sánh vùng. Tiếp theo, bạn Đăng "
                     "trình bày kiến trúc và phần lưu trữ phân tán.")
    v = [("db", "Volume", "~115 GB", "dữ liệu CO thô mỗi năm nếu tải nguyên file; cắt ở nguồn còn 488 MB cho 2 năm"),
         ("timer", "Velocity", "43–51 ph", "NASA phát file gần thực sau lúc chụp (đo 16–17/12); luồng xử lý tới 14.941 bản ghi/s"),
         ("layers", "Variety", "3 dạng", "NetCDF (vệ tinh), CSV (điểm cháy), JSON (thời tiết); 5,5×7 km so với 375 m"),
         ("shield", "Veracity", "46,1%", "điểm ảnh trong khung dùng được (qa > 0,5); mây che, cờ chất lượng"),
         ("target", "Value", "P95 / ô", "cảnh báo ô ~11 km vượt ngưỡng cùng tháng; bản đồ mùa, so vùng")]
    for i, (ic, ten, so, mt) in enumerate(v):
        x = 0.8 + i * 3.7
        hop(sl, x, 2.6, 3.45, 6.4, NEN_THE)
        icon_tron(sl, ic, x + 0.25, 2.85, 0.85)
        chu(sl, x + 1.2, 2.85, 2.2, 0.85, ten, 22, XANH_DAM, True, anchor=MSO_ANCHOR.MIDDLE)
        hop(sl, x + 0.25, 4.0, 2.95, 1.4, XANH_DAM)
        chu(sl, x + 0.25, 4.0, 2.95, 1.4, so, 30, "FFFFFF", True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        chu(sl, x + 0.25, 5.65, 2.95, 3.2, mt, 19, gian=1.08)
    chu_thich(sl, 0.8, 9.15, 18.4, "Nguồn số: nhật ký 00, 02, 06; ~115 GB/năm ≈ 226 MB/quỹ đạo × ~520 quỹ đạo qua VN mỗi năm (khảo sát 30/11/2026).")
    return sl


def s_kien_truc():
    sl = B.mau[9]
    doi = {"TextBox 2": "Kiến trúc hệ thống đã triển khai",
           "TextBox 6": "S5P OFFL", "TextBox 7": "NetCDF 2024–2025",
           "TextBox 14": "S5P NRTI thật", "TextBox 15": "NASA, hỏi mỗi 10 phút",
           "TextBox 19": "JSON thời tiết",
           "TextBox 23": "chay_tat_ca.sh: chạy cả pipeline một lệnh, tự kiểm số dòng (QD-010)",
           "TextBox 29": "Harmony: khung VN + 11 biến",
           "TextBox 33": "Chuyển đổi", "TextBox 34": "Spark: NetCDF → Parquet",
           "TextBox 39": "Parquet zstd, nhân bản 2",
           "TextBox 44": "YARN: SQL, K-Means, GBT, P95",
           "TextBox 46": "NHÁNH STREAMING (dữ liệu thật)",
           "TextBox 50": "file NRT mới vào Kafka; phát lại 03/2025 dự phòng",
           "TextBox 54": "topic co_vetinh_s5p, 3 partition",
           "TextBox 58": "lọc qa, gán ô 0,1°, so ngưỡng P95",
           "TextBox 61": "Cảnh báo", "TextBox 62": "ghi HDFS, topic, file cho app",
           "TextBox 70": "Bảng tổng hợp, ngưỡng P95, kết quả học máy trên HDFS",
           "TextBox 74": "Dashboard 9 màn (Starlette + JS), hình Matplotlib"}
    for ten, t in doi.items():
        dat_chu(shape_ten(sl, ten), t)
    B.dang_ky(sl, "Kiến trúc hệ thống đã triển khai", "Đ", 50,
              "Em là Đăng. Đây là kiến trúc đã chạy thật, hai nhánh như đề xuất. Nhánh batch: Harmony cắt khung Việt Nam và 11 biến, "
              "Spark chuyển NetCDF sang Parquet nén zstd trên HDFS, rồi Spark trên YARN chạy SQL, K-Means, GBT và tính ngưỡng P95. "
              "Thay cho Airflow, nhóm viết một script chạy cả pipeline bằng một lệnh và tự đếm lại số dòng. Nhánh streaming: producer "
              "hỏi NASA mỗi 10 phút, tải file Sentinel-5P gần thực mới và gửi vào Kafka, Spark Structured Streaming lọc, gán ô, so "
              "ngưỡng và ghi cảnh báo; chế độ phát lại tháng 3/2025 giữ làm dự phòng. "
              "Kết quả hai nhánh đều lên dashboard.")


def s_ha_tang():
    sl = B.slide_moi("Hạ tầng cụm: HDFS 4 DataNode + YARN + Spark", "Đ", 45,
                     "Cụm chạy trong WSL Ubuntu, giống bài thực hành tuần 2: một NameNode, một SecondaryNameNode, bốn DataNode, YARN với "
                     "ResourceManager và NodeManager, Spark 3.5.1 chạy trên YARN. Ảnh bên trái là lệnh kiểm tra chụp hôm 17/12: đủ 4 DataNode "
                     "sống, YARN đang chạy 3 container. Lúc đầu mỗi daemon Java tự lấy heap theo một phần tư RAM, khi job chạy chỉ còn 986 MB; "
                     "nhóm giới hạn heap từng daemon, còn 2.590 MB, không phải sửa cấu hình Windows. Đặt sẵn jar Spark trên HDFS rút thời gian "
                     "nộp job từ 32,3 xuống 24,3 giây.")
    rx, ry, rw, rh = anh(sl, MC / "cmd-01-kiem-tra-cum.png", 0.8, 2.6, 10.6, 6.6, canh="tren")
    chu_thich(sl, 0.8, ry + rh + 0.1, 10.6, "Cửa sổ CMD Windows, 17/12/2026: kiem_tra.sh in tiến trình Java, HDFS 4 DataNode sống, YARN RUNNING.")
    ds = [("server", "HDFS", "NameNode, SecondaryNameNode, 4 DataNode; thư mục /co_vetinh"),
          ("memory", "YARN", "NodeManager 4096 MB, 2 vcore; Spark 3.5.1 chạy trên YARN"),
          ("timer", "Nộp job nhanh hơn", "jar Spark đặt sẵn trên HDFS: SparkPi 32,3 → 24,3 s")]
    for i, (ic, td, mt) in enumerate(ds):
        the(sl, 11.8, 2.6 + i * 1.6, 7.4, 1.45, ic, td, mt, 16, co_td=19)
    o_so(sl, 11.8, 7.5, 7.4, 2.1, "986 → 2.590 MB",
         "RAM WSL còn dùng được khi job YARN chạy, sau khi giới hạn heap từng daemon (QD-007)", co_so=30, thanh=XANH_LA,
         mau_so=XANH_LA)
    return sl


def s_luu_tru():
    sl = B.slide_moi("Lưu trữ: chọn định dạng bằng số đo", "Đ", 45,
                     "Nhóm ghi cùng bảng CO năm 2024, hơn 4 triệu dòng, ra bảy định dạng và chạy ba truy vấn, mỗi truy vấn ba lần. CSV tốn "
                     "480 MB, Parquet nén zstd chỉ 92 MB, nhỏ hơn 5,2 lần và nhỏ hơn cả CSV gzip. Truy vấn chỉ cần hai cột trên Parquet nhanh "
                     "hơn CSV gzip 10,7 lần, vì Parquet lưu theo cột, chỉ đọc cột cần. Zstd ghi nhanh nhất, 3,3 giây, nên nhóm chốt Parquet "
                     "zstd cho mọi bảng sạch.")
    ds = [("5,2 lần", "Parquet zstd nhỏ hơn CSV: 480,1 → 92,1 MB (4.055.479 dòng năm 2024)"),
          ("10,7 lần", "truy vấn 2 cột nhanh hơn CSV gzip: 5,91 → 0,55 s"),
          ("3,3 s", "thời gian ghi Parquet zstd, nhanh nhất trong 7 cách (QD-008)")]
    for i, (so, mt) in enumerate(ds):
        o_so(sl, 0.8 + i * 6.2, 2.6, 5.8, 1.75, so, mt, co_so=30)
    anh(sl, HINH / "03-dinh-dang-dung-luong.png", 0.8, 4.65, 8.6, 4.75)
    anh(sl, HINH / "03-dinh-dang-truy-van.png", 9.7, 4.65, 9.5, 4.75)
    chu_thich(sl, 0.8, 9.5, 18.4, "Thí nghiệm dinh_dang, Spark trên YARN, mỗi truy vấn 3 lần sau 1 lần chạy nóng (nhật ký 03).")
    return sl


def s_phan_vung():
    sl = B.slide_moi("Phân vùng và nhân bản trên HDFS", "Đ", 45,
                     "Bảng chính s5p_co phân vùng theo ngày như đề xuất: 729 thư mục, lọc một ngày chỉ 0,22 giây. Cái giá là quét toàn bộ "
                     "hai năm chậm hơn theo tháng 4,3 lần vì nhiều file nhỏ, nhưng vẫn chỉ 2,47 giây, nên nhóm giữ theo ngày cho bảng chính "
                     "và theo tháng cho bảng dẫn xuất. Về nhân bản: với hệ số 1, tắt DataNode dn2 thì không đọc được bảng; hệ số 2 thì vẫn "
                     "đọc được. Bảng sạch dùng hệ số 2, vùng raw hệ số 1 vì tải lại được.")
    rx, ry, rw, rh = anh(sl, MC / "cmd-02-hdfs-co-vetinh.png", 0.8, 2.6, 10.8, 3.8, canh="tren")
    chu_thich(sl, 0.8, ry + rh + 0.08, 10.8, "CMD 17/12/2026: dung lượng từng bảng (1 bản / tính cả nhân bản), s5p_co có 729 thư mục ngày.")
    hang = [["Cách phân vùng", "Số file", "Quét 2 năm", "Lọc 1 ngày"],
            ["theo ngày (chọn cho s5p_co)", "729", "2,47 s", "0,22 s"],
            ["theo tháng", "24", "0,58 s", "0,31 s"],
            ["không phân vùng", "8", "0,60 s", "0,27 s"]]
    bang(sl, 0.8, 7.05, 10.8, [4.6, 1.6, 2.2, 2.2], hang, 17, 0.6,
         canh_cot=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
    chu(sl, 12.0, 2.6, 7.2, 0.5, "Nhân bản: tắt DataNode dn2", 22, XANH_DAM, True)
    nb = [("Hệ số 1", "110,7 MB", "không đọc được: Could not obtain block", CAM, NEN_CAM),
          ("Hệ số 2 (chọn)", "221,5 MB", "vẫn đọc được bình thường", XANH_LA, NEN_LA),
          ("Hệ số 3", "332,2 MB", "tốn đĩa gấp 3, chép 2,8 s", XANH_DAM, NEN_THE)]
    for i, (td, mb, kq, mau, nen) in enumerate(nb):
        y = 3.3 + i * 1.55
        hop(sl, 12.0, y, 7.2, 1.38, nen)
        hop(sl, 12.0, y, 0.12, 1.38, mau, hinh=MSO_SHAPE.RECTANGLE)
        chu(sl, 12.35, y + 0.12, 3.2, 0.5, td, 19, mau, True)
        chu(sl, 15.6, y + 0.12, 3.4, 0.5, mb, 19, CHU, True, PP_ALIGN.RIGHT)
        chu(sl, 12.35, y + 0.68, 6.7, 0.6, kq, 17)
    chu(sl, 12.0, 8.05, 7.2, 1.5, "4 DataNode cùng một máy nên nhân bản ở đây để minh hoạ cơ chế chịu lỗi; "
                                  "bảng chính 180,2 MB thành 360,4 MB trên đĩa.", 16, CHU_PHU, gian=1.05)
    return sl


def s_batch():
    sl = B.slide_moi("Xử lý batch: từ điểm ảnh tới bảng ô–ngày", "T", 50,
                     "Em là Trọng, em trình bày phần xử lý batch và kết quả phân tích. Một job Spark đọc bảng s5p_co gần 8 triệu dòng, lọc qa lớn hơn 0,5 còn 6,5 triệu, gán "
                     "mỗi điểm ảnh vào ô lưới 0,1 độ rồi gộp theo ô và ngày. Điểm cháy được đếm trong vùng 3 nhân 3 ô quanh mỗi ô, thời "
                     "tiết lấy lúc 13 giờ Việt Nam, gần giờ vệ tinh bay qua. Kết quả là bảng o_ngay 3,3 triệu dòng. Nhóm kiểm tra bảo toàn: "
                     "tổng số điểm ảnh trong bảng ô–ngày đúng bằng số dòng sau khi lọc, không mất dòng nào.")
    chuoi_buoc(sl, [("db", "s5p_co", "7.987.247 điểm ảnh có giá trị CO"),
                    ("filter", "Lọc qa > 0,5", "còn 6.518.835 (81,6%)"),
                    ("grid", "Gán ô 0,1°", "gộp ô–ngày: TB, trung vị, độ lệch, gió"),
                    ("flame", "Ghép nguồn", "điểm cháy 3×3 ô, FRP; thời tiết 13:00 giờ VN"),
                    ("table", "o_ngay", "3.297.596 ô–ngày, 729 ngày")], 2.65, d=1.3, co_td=22, co_mt=18)
    ds = [("6.518.835 = 6.518.835", "tổng điểm ảnh trong o_ngay bằng số dòng sau lọc: không mất dữ liệu"),
          ("4.523 ô / ngày", "trung bình, 1,98 điểm ảnh mỗi ô; ô 0,1° xác nhận lại trên đủ 2 năm (QD-005)"),
          ("57–89 s", "thời gian job trên YARN; ghép thời tiết bằng khoá bằng nhau, không nội suy")]
    for i, (so, mt) in enumerate(ds):
        o_so(sl, 0.8 + i * 6.2, 5.95, 5.8, 2.2, so, mt, co_so=28, co_mt=18)
    chu(sl, 0.8, 8.55, 18.4, 0.9, [[("Spark SQL tổng hợp thêm: ", {"dam": True, "mau": XANH_DAM}),
                                   ("CO theo vùng × tháng, độ phủ theo ngày, tỉ lệ qa theo tháng; ghi /co_vetinh/output và "
                                    "phân vùng o_ngay theo tháng.", {})]], 18)
    return sl


def s_hieu_nang():
    sl = B.slide_moi("Hiệu năng Spark: cái tốn là số file ghi ra", "T", 45,
                     "Nhóm đo job tạo o_ngay với sáu cấu hình partition và bốn cấu hình executor. Bất ngờ lớn nhất: tắt AQE mà để mặc định "
                     "200 partition thì job mất 720 giây, gấp 8 lần khi bật AQE, vì mỗi task ghi file cho cả 24 tháng, tạo khoảng 4.800 "
                     "file nhỏ. Bật AQE thì Spark tự gộp partition. Về executor, 2 executor nhanh nhất, 56,9 giây; executor thứ ba lại chậm "
                     "hơn vì tranh RAM và CPU với chín tiến trình HDFS, YARN trên cùng máy. Mỗi cấu hình đo một lần nên chênh dưới 25 phần "
                     "trăm chưa đủ kết luận.")
    anh(sl, HINH / "04-shuffle-partitions.png", 0.8, 2.6, 9.2, 4.6)
    anh(sl, HINH / "04-so-executor.png", 10.2, 2.6, 9.0, 4.6)
    ds = [("719,8 → 89,0 s", "200 partition: tắt AQE so với bật AQE (mặc định Spark 3.5)"),
          ("56,9 s", "2 executor nhanh nhất; 1 executor 80,4 s; 3 executor 66,2 s"),
          ("~4.800 → 121", "file nhỏ khi tắt AQE (ước tính) so với số file thật khi bật")]
    for i, (so, mt) in enumerate(ds):
        o_so(sl, 0.8 + i * 6.2, 7.45, 5.8, 1.75, so, mt, co_so=26)
    chu_thich(sl, 0.8, 9.35, 18.4, "Thí nghiệm shuffle_partitions, so_executor (nhật ký 04): 1 lần mỗi cấu hình; cùng cấu hình chênh ±20–30% giữa các lần.")
    return sl


def s_co_vung_mua():
    sl = B.slide_moi("Kết quả: cột CO theo vùng và theo mùa", "T", 50,
                     "Bản đồ hai mùa cho thấy mùa khô cả nửa phía Bắc và vùng giáp Lào đậm màu, mùa mưa nhạt gần như đều. Bản đồ có đánh "
                     "dấu quần đảo Hoàng Sa và Trường Sa của Việt Nam. Theo bảng, vùng nào cũng có mùa khô cao hơn mùa mưa từ 1,44 đến 1,63 "
                     "lần; Hà Nội cao nhất cả hai mùa, Đồng bằng sông Cửu Long thấp nhất. Đỉnh rơi vào tháng 3–4, tháng 4/2024 Hà Nội lên "
                     "0,07 mol trên mét vuông.")
    anh(sl, HINH / "04-ban-do-co-mua.png", 0.8, 2.55, 10.6, 7.1)
    hang = [["Vùng", "Mùa khô", "Mùa mưa", "Khô / mưa"],
            ["Cả nước", "0,0430", "0,0288", "1,49"],
            ["Tây Bắc", "0,0488", "0,0304", "1,61"],
            ["Hà Nội", "0,0580", "0,0355", "1,63"],
            ["TP.HCM", "0,0404", "0,0273", "1,48"],
            ["ĐBSCL", "0,0379", "0,0263", "1,44"]]
    bang(sl, 11.8, 2.6, 7.4, [2.3, 1.7, 1.7, 1.7], hang, 18, 0.62, dam_cot0=True,
         canh_cot=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
    chu(sl, 11.8, 6.45, 7.4, 0.4, "Cột CO trung bình (mol/m²), ô ≥ 50% đất liền VN; khô T1–T4, mưa T6–T10.", 14, CHU_PHU)
    hop(sl, 11.8, 7.0, 7.4, 2.2, NEN_THE)
    chu(sl, 12.05, 7.15, 6.95, 2.0, ["• Đỉnh tháng 3–4 ở miền Bắc, đáy tháng 7–9",
                                     "• Tháng cao nhất: 04/2024, Hà Nội 0,0700",
                                     "• Hai năm cùng hình dạng theo mùa",
                                     "• Hà Nội cao quanh năm, không chỉ mùa đốt"], 18, gian=1.1, sau=4)
    return sl


def s_tuong_quan():
    sl = B.slide_moi("CO và điểm cháy: tương quan có độ trễ", "T", 45,
                     "Nhóm lấy độ lệch CO của mỗi ô–ngày so với trung bình cùng ô cùng tháng, rồi tính tương quan Pearson với số điểm cháy "
                     "trong 3 nhân 3 ô quanh, cùng ngày và trễ một, hai ngày. Hệ số đều dương nhưng nhỏ. Mạnh nhất là Tây Bắc mùa khô với "
                     "trễ hai ngày, 0,219: khói cần một đến hai ngày để làm cột CO quanh đó tăng rõ. Mùa mưa gần như bằng không, đúng với "
                     "cơ chế đốt sinh khối mùa khô.")
    ten = ["Tây Bắc, khô", "Hà Nội, khô", "Cả nước, khô", "TP.HCM, khô", "ĐBSCL, khô", "Cả nước, mưa"]
    gt = {"Cùng ngày": [0.112, 0.143, 0.083, 0.045, 0.057, 0.019],
          "Trễ 1 ngày": [0.196, 0.149, 0.125, 0.093, 0.063, 0.013],
          "Trễ 2 ngày": [0.219, 0.184, 0.130, 0.082, 0.058, 0.020]}
    cd = CategoryChartData()
    cd.categories = list(reversed(ten))
    for k, v in gt.items():
        cd.add_series(k, list(reversed(v)))
    gf = sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.8), Inches(2.5), Inches(11.4), Inches(7.2), cd)
    ch = gf.chart
    ch.font.size = Pt(16)
    ch.font.name = "Arial"
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.TOP
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(16)
    va = ch.value_axis
    va.visible = False
    va.has_major_gridlines = False
    va.maximum_scale = 0.26
    va.minimum_scale = 0
    ch.category_axis.tick_labels.font.size = Pt(16)
    ch.category_axis.format.line.color.rgb = rgb(VIEN)
    plot = ch.plots[0]
    plot.gap_width = 60
    plot.overlap = -10
    mau = ["9DB8DA", XANH, XANH_DAM]
    for s, m in zip(plot.series, mau):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = rgb(m)
        for i, v in enumerate(s.values):
            dl = s.points[i].data_label
            dl.has_text_frame = True
            dl.text_frame.text = f"{v:.3f}".replace(".", ",")
            r = dl.text_frame.paragraphs[0].runs[0]
            r.font.size = Pt(13)
            r.font.color.rgb = rgb(CHU)
            dl.position = XL_LABEL_POSITION.OUTSIDE_END
    o_so(sl, 12.6, 2.6, 6.6, 1.85, "r = 0,219", "Tây Bắc mùa khô, trễ 2 ngày (n = 48.076 ô–ngày)", co_so=30)
    o_so(sl, 12.6, 4.65, 6.6, 1.85, "0,07–0,10", "cả nước, cả năm (n = 896.628); mùa mưa gần 0", co_so=30)
    hop(sl, 12.6, 6.7, 6.6, 2.3, "FFFFFF", VIEN)
    chu(sl, 12.85, 6.85, 6.15, 2.05, [[("Cách tính", {"dam": True, "mau": XANH_DAM})],
                                      "Độ lệch CO = CO ô–ngày trừ trung bình cùng ô cùng tháng; điểm cháy = log(1 + số điểm "
                                      "cháy 3×3 ô); Pearson bằng Spark corr, ô ≥ 50% đất liền VN."], 16, gian=1.08, sau=4)
    chu_thich(sl, 0.8, 9.7, 11.4, "Thí nghiệm tuong_quan, lần chạy lại 11/12 (nhật ký 05).")
    return sl


def s_kmeans():
    sl = B.slide_moi("K-Means: Việt Nam chia hai cụm Bắc – Nam", "T", 40,
                     "Mỗi ô đất liền là một vector 12 giá trị CO theo tháng cộng mật độ điểm cháy, chuẩn hoá rồi chạy K-Means với k từ 2 "
                     "đến 8. Silhouette cao nhất ở k bằng 2, 0,717; Bisecting K-Means cũng cho 0,717. Bản đồ chia đôi đất nước quanh vĩ "
                     "tuyến 16: cụm phía Bắc lên đỉnh 0,059 tháng 3, cao hơn cụm phía Nam khoảng 40 phần trăm; tháng 7–8 hai cụm gần nhau.")
    anh(sl, HINH / "05-ban-do-cum.png", 0.8, 2.55, 6.2, 7.1)
    anh(sl, HINH / "05-ho-so-cum.png", 7.3, 2.55, 11.9, 3.6)
    hang = [["Cụm", "Số ô", "CO T3–T4", "CO T7–T8", "Cháy/năm/ô", "Ở đâu"],
            ["0", "1.850", "0,042 / 0,040", "0,025 / 0,026", "43,5", "Tây Nguyên, Nam Trung Bộ, Nam Bộ"],
            ["1", "1.376", "0,059 / 0,058", "0,029 / 0,031", "29,1", "Đồng bằng, trung du Bắc Bộ, Bắc Trung Bộ"]]
    bang(sl, 7.3, 6.3, 11.9, [0.8, 1.0, 1.9, 1.9, 1.6, 4.7], hang, 15, 0.6,
         canh_cot=[PP_ALIGN.CENTER] * 5 + [PP_ALIGN.LEFT])
    hop(sl, 7.3, 8.5, 11.9, 1.15, NEN_THE, tron=4000)
    hop(sl, 7.3, 8.5, 0.12, 1.15, XANH_DAM, hinh=MSO_SHAPE.RECTANGLE)
    chu(sl, 7.65, 8.5, 11.4, 1.15, [[("k = 2 · silhouette 0,717   ", {"dam": True, "mau": XANH_DAM, "co": 24}),
                                    ("k = 3: 0,594 · k = 4: 0,452 · k ≥ 5: 0,36–0,39; 3.226 ô, 13 đặc trưng", {})]], 16,
        anchor=MSO_ANCHOR.MIDDLE)
    return sl


def s_hoi_quy():
    sl = B.slide_moi("Hồi quy GBT và ngưỡng P95: phát hiện trung thực", "T", 50,
                     "Mô hình GBT ước lượng CO ô–ngày, huấn luyện năm 2024, kiểm tra cả năm 2025, so với hai mốc. GBT chỉ giảm sai số 1,3 "
                     "phần trăm so với mốc khí hậu ô–tháng; đặc trưng quan trọng nhất chính là khí hậu ô–tháng, 0,57, còn các đặc trưng "
                     "điểm cháy đều dưới 0,015. Ngưỡng P95 cũng vậy: ô–ngày vượt ngưỡng có cháy gần 48,1 phần trăm so với 43,1 phần trăm ở "
                     "ô thường. Nhóm không chỉnh số mà trình bày đây là phát hiện: mùa và vị trí giải thích phần lớn cột CO, điểm cháy tại "
                     "chỗ chỉ giải thích phần nhỏ; có thể do khói từ ngoài khung như Lào, Myanmar, chưa kiểm chứng.")
    hang = [["Mô hình (test = cả năm 2025)", "RMSE", "MAE", "R²"],
            ["Khí hậu ô–tháng 2024 (mốc)", "0,00709", "0,00535", "0,500"],
            ["Linear Regression", "0,00708", "0,00536", "0,502"],
            ["GBT, 40 cây, sâu 6", "0,00700", "0,00530", "0,512"]]
    bang(sl, 0.8, 2.6, 9.6, [4.6, 1.7, 1.7, 1.6], hang, 17, 0.62, to_hang={3: "DCEAF7"},
         canh_cot=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
    chu(sl, 0.8, 5.2, 9.6, 0.4, "Train 144.764 ô–ngày (mẫu 30% của 2024) · test 472.969 ô–ngày 2025 · đơn vị mol/m²", 14, CHU_PHU)
    o_so(sl, 0.8, 5.8, 4.6, 1.75, "−1,3%", "RMSE của GBT so với mốc khí hậu (mục tiêu ≥ 10%: không đạt)", co_so=30,
         mau_so=CAM, thanh=CAM)
    o_so(sl, 5.8, 5.8, 4.6, 1.75, "0,57", "độ quan trọng của khí hậu ô–tháng; điểm cháy < 0,015", co_so=30)
    anh(sl, HINH / "05-nguong-chay.png", 10.8, 2.6, 8.4, 4.95)
    chu_thich(sl, 10.8, 7.6, 8.4, "Ô–ngày vượt P95 ô–tháng có cháy gần (3×3 ô, 0–2 ngày): 48,1% so với 43,1%.")
    ghi_chu_cam(sl, 0.8, 8.15, 18.4, 1.45, "Phát hiện: ",
                "mùa và vị trí giải thích phần lớn cột CO; điểm cháy tại chỗ chỉ giải thích phần nhỏ. Hướng cải thiện: "
                "điểm cháy vùng rộng (Lào, Campuchia), trễ 3–5 ngày, hướng gió.", 17)
    return sl


def s_du_bao():
    sl = B.slide_moi("Dự báo cột CO: chọn tầm bằng ACC ≥ 0,6, ra ngày mai", "T", 55,
                     "Mô hình GĐ05 chỉ ước lượng CO cùng ngày nên chưa dự báo được. Nhóm làm thêm dự báo từng ô: mỗi tầm một mô hình "
                     "HistGradientBoosting, chỉ dùng thứ đã biết hôm nay, train 2024, test cả năm 2025. Dự báo bao nhiêu ngày thì nhóm không đặt tay: "
                     "trước khi chạy, nhóm đặt tiêu chí là một tầm chỉ được giữ nếu tương quan độ lệch ACC từ 0,6 trở lên, mốc ECMWF dùng cho tầm dự báo "
                     "còn kỹ năng, và chắc chắn hơn mốc tốt nhất, tức cận dưới khoảng tin cậy 95 phần trăm của skill score lớn hơn 0. Thử từ 1 tới 7 ngày: "
                     "ngày mai ACC 0,65, skill score 0,25; sang ngày thứ hai ACC chỉ còn 0,50, dưới ngưỡng; từ ngày thứ năm mô hình thua cả khí hậu. "
                     "Nên hệ thống chỉ dự báo ngày mai. Dự báo chạy lại sau mỗi lượt bay thật.")
    anh(sl, HINH / "10-tam-du-bao.png", 0.8, 2.55, 10.0, 3.75)
    chu_thich(sl, 0.8, 6.3, 10.0, "Test 2025, 443.412 ô–ngày; nền xanh = tầm đạt cả hai tiêu chí. Hình: docs/hinh/10-tam-du-bao.png.")
    o_so(sl, 0.8, 6.75, 3.2, 1.35, "ACC 0,65", "ngày mai (CI 0,61–0,69); +2 ngày 0,50", co_so=22, co_mt=13)
    o_so(sl, 4.2, 6.75, 3.2, 1.35, "SS 0,25", "so với mốc tốt nhất (CI 0,21–0,29)", co_so=22, co_mt=13)
    o_so(sl, 7.6, 6.75, 3.2, 1.35, "1,5–3,1%", "ô–ngày vượt P95 được dự báo trúng", co_so=22, co_mt=13, mau_so=CAM, thanh=CAM)
    anh(sl, MC / "app-du-bao.png", 11.2, 2.55, 8.0, 5.15)
    chu_thich(sl, 11.2, 7.75, 8.0, "Dashboard → Dự báo, khối \"Vì sao 1 ngày\" (chụp 18/12/2026).")
    ghi_chu_cam(sl, 0.8, 8.3, 18.4, 1.3, "Chạy thật mốc 18/12 (QD-012): ", DU_BAO_THAT, 16)
    return sl


def s_streaming():
    sl = B.slide_moi("Streaming gần thực: Kafka + Structured Streaming", "S", 50,
                     "Em là Sang, em trình bày nhánh streaming. Producer cứ 10 phút hỏi NASA, thấy file Sentinel-5P gần thực mới thì tải "
                     "về, tách từng điểm ảnh trong khung Việt Nam thành một bản ghi JSON và gửi vào Kafka; lúc bật thì nạp bù ba ngày gần "
                     "nhất. Spark Structured Streaming chạy trên YARN đọc topic, mỗi micro-batch lọc qa, gán ô 0,1 độ, gộp theo quỹ đạo và "
                     "ô, so với ngưỡng P95 cùng ô cùng tháng từ batch, chỉ cảnh báo ô có ít nhất một nửa là đất liền Việt Nam. Lượt bay "
                     "ngày 16 và 17/12, NASA mất 43 đến 51 phút để phát file, hệ thống chỉ thêm khoảng 40 giây. Lượt 18/12 nhận trực tiếp: NASA tới sau 14 giờ 44 mới "
                     "cho tìm thấy file và máy chủ tải lỗi ba lần, nên tổng trễ hơn hai giờ, nhưng phần của hệ thống vẫn chỉ 51 giây. Tháng 12 năm nay khoảng "
                     "30 phần trăm ô vượt ngưỡng; nhóm đã so bản gần thực với bản OFFL cùng quỹ đạo, khớp 0,999, nên đây là CO năm nay "
                     "cao hơn chứ không phải lỗi nguồn.")
    chuoi_buoc(sl, [("satellite", "NASA CMR", "file S5P NRTI mới, hỏi mỗi 10 phút; nạp bù 3 ngày"),
                    ("download", "Producer", "tải, cắt khung VN, mỗi điểm ảnh một bản ghi JSON"),
                    ("send", "Kafka", "topic co_vetinh_s5p, 3 partition"),
                    ("zap", "Spark SS", "trên YARN; foreachBatch: lọc qa, gán ô, so P95 ô–tháng"),
                    ("bell", "Cảnh báo", "ô ≥ 50% đất liền VN → HDFS, topic, dashboard")], 2.65, d=1.15, co_td=21,
               co_mt=17, mau_cuoi=CAM)
    ds = [("42–51 phút", "trễ NASA theo dấu CMR (lượt 16–18/12); 18/12 thực tế tìm được sau 14:44"),
          ("40–51 giây", "trễ xử lý: tải được file → cảnh báo (18/12 nhận trực tiếp: 51 s)"),
          ("~30%", "ô đất liền vượt P95 tháng 12/2026; NRTI khớp OFFL r = 0,999")]
    for i, (so, mt) in enumerate(ds):
        o_so(sl, 0.8 + i * 6.2, 5.85, 5.8, 1.75, so, mt, co_so=26)
    ghi_chu_cam(sl, 0.8, 7.95, 18.4, 1.65, "Hai chế độ (QD-011): ",
                "dữ liệu thật là chế độ chính; vệ tinh qua VN mỗi ngày một lượt (chụp khoảng 12:45–14:30), dashboard hiện lượt gần nhất "
                "và giờ dự kiến lượt kế tiếp. Phát lại 03/2025 (QD-009) dùng để đo thông lượng và kiểm chéo với batch (slide sau).", 17)
    return sl


def s_so_do_stream():
    sl = B.slide_moi("Streaming khi phát lại: độ trễ, thông lượng, kiểm chéo", "S", 50,
                     "Để đo thông lượng và kiểm độ đúng, nhóm dùng chế độ phát lại. Ba cấu hình cùng phát lại 389.396 bản ghi, cả ba lần consumer nhận đủ, không mất bản ghi nào. Trigger 5 giây cho độ "
                     "trễ trung bình 5,3 giây; trigger 30 giây thì 21 giây vì dữ liệu phải chờ cả chu kỳ. Đẩy producer lên tối đa được "
                     "14.941 bản ghi mỗi giây, Spark vẫn theo kịp với độ trễ 7 giây. Để chắc kết quả đúng, nhóm tính lại cảnh báo bằng "
                     "batch trên cùng dữ liệu: 100 phần trăm cảnh báo batch có trong stream, 99,65 phần trăm cảnh báo stream được batch xác "
                     "nhận; 6 cảnh báo thừa do một quỹ đạo bị chia sang hai micro-batch.")
    hang = [["Cấu hình", "Gửi = nhận", "Producer", "Trễ TB", "p95 max", "Xử lý / batch"],
            ["trigger 5 s", "389.396", "5.000/s", "5,3 s", "12,6 s", "2,6 s"],
            ["trigger 30 s", "389.396", "5.000/s", "21,0 s", "35,7 s", "5,3 s"],
            ["trigger 5 s, tối đa", "389.396", "14.941/s", "7,0 s", "15,5 s", "4,4 s"]]
    bang(sl, 0.8, 2.6, 10.6, [2.9, 1.7, 1.6, 1.3, 1.4, 1.7], hang, 17, 0.65,
         canh_cot=[PP_ALIGN.LEFT] + [PP_ALIGN.CENTER] * 5)
    chu(sl, 0.8, 5.3, 10.6, 0.4, "Phát lại 03/2025, mỗi cấu hình 1 lần (nhật ký 06, thí nghiệm trước khi áp mặt nạ đất liền).", 14, CHU_PHU)
    anh(sl, HINH / "06-do-tre.png", 11.8, 2.6, 7.4, 4.3)
    ds = [("100%", "cảnh báo batch có trong stream (1.709 / 1.709)", XANH_LA),
          ("99,65%", "cảnh báo stream được batch xác nhận (1.709 / 1.715)", XANH_LA),
          ("0", "bản ghi mất ở cả 3 cấu hình (389.396 / 389.396)", XANH_DAM)]
    chu(sl, 0.8, 6.0, 10.6, 0.5, "Kiểm chéo stream với batch (03/2025, ô đất liền VN)", 20, XANH_DAM, True)
    for i, (so, mt, m) in enumerate(ds):
        o_so(sl, 0.8 + i * 3.6, 6.6, 3.4, 2.3, so, mt, co_so=30, mau_so=m, thanh=m)
    o_so(sl, 11.8, 7.2, 7.4, 1.7, "4,9 s", "độ trễ TB lần phát lại có mặt nạ VN (p95 lớn nhất 10,8 s)", co_so=30)
    return sl


def s_dashboard():
    sl = B.slide_moi("Dashboard: 9 màn, đọc thẳng kết quả Spark", "S", 40,
                     "Dashboard viết bằng Starlette và JavaScript thuần, đọc thẳng các bảng Parquet mà Spark xuất ra và file số đo. Có chín "
                     "màn: tổng quan, bản đồ CO, xu hướng, CO và điểm cháy, phân tích và học máy, gần thời gian thực, dự báo ngày mai, "
                     "hệ thống Big Data và nhật ký. Bên trái là bản đồ lưới 0,1 độ, có Hoàng Sa và Trường Sa. Bên phải là màn gần thời gian thực ở chế độ dữ liệu "
                     "thật: giờ chụp của lượt bay gần nhất, bản đồ cột CO lượt bay đó, ô vượt ngưỡng viền đỏ, điểm cháy 24 giờ, độ trễ và giờ "
                     "dự kiến của lượt kế tiếp. Nút ở góc chuyển sang chế độ phát lại.")
    man = ["Tổng quan", "Bản đồ CO", "TP.HCM & xu hướng", "CO & điểm cháy", "Phân tích & ML", "Gần thời gian thực",
           "Dự báo", "Hệ thống Big Data", "Nhật ký"]
    x = 0.8
    for m in man:
        w = 0.32 + 0.135 * len(m)
        hop(sl, x, 2.55, w, 0.5, NEN_THE, VIEN, tron=50000)
        chu(sl, x, 2.55, w, 0.5, m, 15, XANH_DAM, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        x += w + 0.15
    anh(sl, MC / "app-ban-do.png", 0.8, 3.3, 9.6, 6.25)
    anh(sl, MC / "app-du-lieu-that.png", 10.7, 3.3, 8.5, 6.25)
    chu_thich(sl, 0.8, 9.6, 18.4, "Ảnh chụp 17–18/12/2026, http://127.0.0.1:8765 (Starlette + Uvicorn + PyArrow, JavaScript, Canvas). 15 test API đạt.")
    return sl


def s_chay_lai():
    sl = B.slide_moi("Tái lập: chạy lại cả pipeline bằng một lệnh", "Đ", 40,
                     "Thay cho Airflow, nhóm viết chay_tat_ca.sh chạy từ dữ liệu thô tới bảng cho app: đưa lên HDFS, chuyển Parquet, nhân "
                     "bản, tạo ô–ngày, phân tích, xuất cho app, rồi đếm lại số dòng tám bảng và so với lần chạy chuẩn. Lần chạy đủ mất 28,2 "
                     "phút, cả tám bảng khớp tuyệt đối. Ảnh bên trái chụp hôm 17/12: bước kiểm tra đếm 27,8 triệu dòng, chữ KHOP ở mọi bảng. "
                     "Bước lâu nhất là phân tích học máy, 10 phút; nhân bản đứng thứ hai vì HDFS chép bù hơn 750 file nhỏ.")
    rx, ry, rw, rh = anh(sl, MC / "cmd-04-kiem-so-dong.png", 0.8, 2.6, 10.4, 3.6, canh="tren")
    chu_thich(sl, 0.8, ry + rh + 0.08, 10.4, "CMD 17/12/2026: chay_tat_ca.sh --bo-qua-tai --giai-doan kt, 8/8 bảng KHOP.")
    ds = [("28,2 phút", "chạy lại đủ bộ từ dữ liệu thô (11/12)"), ("8 / 8", "bảng khớp số dòng tuyệt đối"),
          ("27.839.319", "dòng được đếm lại")]
    for i, (so, mt) in enumerate(ds):
        o_so(sl, 0.8 + i * 3.55, 7.0, 3.35, 2.0, so, mt, co_so=26)
    anh(sl, HINH / "06-chay-lai-toan-bo.png", 11.5, 2.6, 7.7, 7.0)
    return sl


def s_thay_doi():
    sl = B.slide_moi("Thay đổi so với đề xuất", "Đ", 45,
                     "Có sáu chỗ làm khác slide đề xuất, chỗ nào cũng có file quyết định ghi lý do và số đo. Giữ cột qa và lọc trong Spark "
                     "để đổi ngưỡng không phải tải lại. Cắt thêm biến ở nguồn nên giữ được cả 24 tháng file gốc ở vùng raw. Nén zstd thay "
                     "snappy. Hai chỗ đề xuất ghi là dự kiến: streaming có thêm chế độ phát lại bên cạnh dữ liệu gần thực thật, và điều phối "
                     "bằng script thay Airflow để tiết kiệm RAM. Tiếp theo, bạn Trọng trình bày phần xử lý và kết quả phân tích.")
    hang = [["Đề xuất", "Đã làm", "Quyết định", "Vì sao"],
            ["Lọc qa > 0,5 lúc tiền xử lý", "Giữ cột qa, lọc bằng Spark", "QD-004", "đo được tỉ lệ dùng được; đổi ngưỡng không tải lại"],
            ["Harmony cắt khung VN", "Cắt khung + chỉ ~11 biến", "QD-006", "1,43 → 0,30 MB mỗi quỹ đạo"],
            ["Giữ vài tháng .nc ở raw", "Giữ cả 24 tháng (488 MB)", "GĐ03", "nhỏ nhờ cắt biến; chạy lại được từ thô"],
            ["Parquet (mặc định snappy)", "Parquet zstd, nhân bản 2", "QD-008", "92,1 MB, ghi 3,3 s, truy vấn nhanh nhất"],
            ["Producer hỏi file NRT thật (dự kiến)", "Có; thêm phát lại 03/2025", "QD-009, 011", "NRT 1–2 file/ngày: phát lại để đo, kiểm chéo"],
            ["Airflow điều phối (dự kiến)", "chay_tat_ca.sh một lệnh", "QD-010", "không tốn thêm RAM; 28,2 phút, tự kiểm số dòng"]]
    bang(sl, 0.8, 2.6, 18.4, [4.6, 4.2, 2.0, 7.6], hang, 17, 0.92,
         canh_cot=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    chu_thich(sl, 0.8, 9.2, 18.4, "Toàn văn các quyết định: docs/quyet-dinh/QD-001 … QD-011 (mỗi file: chọn gì, so với gì, vì sao, khi nào xem lại).")
    return sl


def s_han_che():
    sl = B.slide_moi("Hạn chế và hướng phát triển", "S", 45,
                     "Về hạn chế: ngưỡng P95 tính từ 2024–2025 nên tháng 12/2026 có khoảng 30 phần trăm ô vượt; cụm chạy trên một máy nên "
                     "bốn DataNode chủ yếu minh hoạ cơ chế; thí nghiệm hiệu năng mới đo một lần mỗi cấu hình; học máy khiêm tốn, dự báo chỉ đạt tiêu chí cho ngày mai; và mây che "
                     "làm trung bình chỉ 44 phần trăm ô đất liền có dữ liệu mỗi ngày. Hướng phát triển gần nhất là ngưỡng cập nhật theo năm "
                     "và đưa dữ liệu thật vào batch hằng ngày; tiếp theo là điểm cháy qua API, điểm cháy vùng rộng hơn và một mô hình "
                     "riêng để báo trước ô vượt ngưỡng, cửa sổ theo thời gian quét và cụm nhiều máy thật.")
    hc = ["Ngưỡng P95 2024–2025: tháng 12/2026 ~30% ô đất liền vượt",
          "Cụm trên một máy: 4 DataNode minh hoạ nhân bản, chưa tăng tốc thật",
          "Thí nghiệm hiệu năng 1 lần mỗi cấu hình; chênh < 25% chưa kết luận",
          "Học máy khiêm tốn: GBT cùng ngày −1,3%; dự báo chỉ đạt tiêu chí cho ngày mai (+2 ngày ACC 0,50)",
          "Gộp theo micro-batch có thể chia đôi quỹ đạo (6 cảnh báo thừa)",
          "Mây che: TB 44,1% ô đất liền có CO mỗi ngày"]
    pt = ["Ngưỡng cập nhật theo năm; dữ liệu thật đã nhận đưa vào batch hằng ngày",
          "Điểm cháy qua API FIRMS nhiều lần trong ngày (hiện: file 24 giờ)",
          "Điểm cháy vùng rộng (Lào, Campuchia), trễ 3–5 ngày; mô hình riêng báo trước ô vượt P95",
          "Cửa sổ theo thời gian quét + watermark thay cho gộp theo batch",
          "Cụm nhiều máy thật; Airflow khi có batch chạy hằng ngày"]
    for k, (td, ds, mau, nen, ic) in enumerate([("Hạn chế", hc, CAM, NEN_CAM, "alert"),
                                                 ("Hướng phát triển", pt, XANH_LA, NEN_LA, "line")]):
        x = 0.8 + k * 9.4
        hop(sl, x, 2.6, 9.0, 7.0, nen)
        icon_tron(sl, ic, x + 0.3, 2.8, 0.85, mau)
        chu(sl, x + 1.35, 2.8, 7.4, 0.85, td, 26, mau, True, anchor=MSO_ANCHOR.MIDDLE)
        chu(sl, x + 0.4, 3.95, 8.3, 5.5, ["• " + d for d in ds], 20, gian=1.05, sau=12)
    return sl


def s_doi_chieu():
    sl = B.slide_moi("Đối chiếu tiêu chí môn và kết luận", "S", 40,
                     "Em xin tổng kết bằng sáu tiêu chí chấm của môn. Mỗi tiêu chí đều có minh chứng chạy thật: HDFS bốn DataNode và Spark "
                     "trên YARN cho lưu trữ, xử lý phân tán; Spark SQL, tương quan, K-Means, GBT, P95, Structured Streaming và dự báo ngày mai cho "
                     "mô hình xử lý; bản đồ, biểu đồ và dashboard cho trực quan. Ba câu hỏi ban đầu đều có câu trả lời bằng số, toàn bộ chạy lại được "
                     "bằng một lệnh, và mọi số trong báo cáo tra được về file số đo.")
    hang = [["Tiêu chí", "Điểm", "Minh chứng"],
            ["Tính ứng dụng", "1", "Cột CO thật trên VN 2 năm; cảnh báo ô vượt P95"],
            ["Lưu trữ, xử lý phân tán", "2", "HDFS 4 DataNode, nhân bản 2, Parquet; Spark on YARN"],
            ["Mô hình xử lý", "2,5", "Spark SQL, tương quan, K-Means, GBT, P95, Streaming, dự báo ngày mai"],
            ["Trực quan hoá", "2,5", "43 hình từ số đo, bản đồ có HS–TS, dashboard 9 màn"],
            ["Trình bày báo cáo", "1", "Word, slide, demo; nhật ký 10 giai đoạn"],
            ["Phân công nhóm", "1", "Bảng phân công; nhật ký ghi người làm"]]
    bang(sl, 0.8, 2.6, 11.6, [3.4, 0.9, 7.3], hang, 17, 0.98,
         canh_cot=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    kl = [("check", "3 câu hỏi có câu trả lời bằng số"), ("flow", "Chạy lại cả pipeline một lệnh, 28,2 phút"),
          ("bar", "6.870 số đo, mọi số tra được về metrics/so_do.jsonl"),
          ("filetext", "12 quyết định ghi lý do, 10 nhật ký giai đoạn")]
    for i, (ic, t) in enumerate(kl):
        y = 2.6 + i * 1.78
        hop(sl, 12.8, y, 6.4, 1.6, NEN_THE)
        icon_tron(sl, ic, 13.0, y + 0.35, 0.9)
        chu(sl, 14.15, y, 4.9, 1.6, t, 18, CHU, True, anchor=MSO_ANCHOR.MIDDLE)
    return sl


def s_demo():
    sl = B.slide_moi("Demo chạy thật", "S", 20,
                     "Phần cuối là demo trên máy, em sẽ chạy theo năm bước trên slide. Nếu máy có sự cố, nhóm có ảnh chụp chạy thật hôm "
                     "17/12 làm dự phòng.")
    chuoi_buoc(sl, [("server", "Bật", "demo_stream.sh bat_that: cụm, Kafka, consumer, producer thật (~2,5 phút)"),
                    ("send", "Trạng thái", "demo_stream.sh trang_thai: lượt bay thật, lượt kế tiếp"),
                    ("dashboard", "Dashboard", "127.0.0.1:8765 → Gần thời gian thực → Dữ liệu thật; Dự báo"),
                    ("zap", "Spark UI", "8088/proxy/<application_id>/ → Structured Streaming"),
                    ("check", "Tắt", "demo_stream.sh tat; tat.sh (~25 s)")], 2.9, d=1.25, co_td=22, co_mt=17)
    ghi_chu_cam(sl, 0.8, 6.6, 18.4, 1.3, "Dự phòng: ",
                "ảnh chụp chạy thật 17/12/2026 trong docs/hinh/minh-chung/ (HDFS, YARN, Spark UI, dashboard, CMD).", 18)
    chu_thich(sl, 0.8, 8.1, 18.4, "Dữ liệu thật của NASA (QD-011). Dự phòng không cần mạng: demo_stream.sh bat, phát lại 03/2025 (QD-009).")
    return sl


def s_cam_on():
    sl = B.mau[19]
    B.dang_ky(sl, "Cảm ơn, hỏi và đáp", "S", 15,
              "Nhóm em xin cảm ơn thầy và các bạn đã lắng nghe. Nhóm sẵn sàng trả lời câu hỏi.")


# dự báo thật chạy trên dữ liệu NRTI (pipeline/du_bao/chay_nrt.py), số lấy từ nhật ký 10 mục (c)
DU_BAO_THAT = ("dự báo 12:38 (trước lượt bay 12:53) cho 18/12: RMSE 0,00427 trên 439 ô, giữ CO gần nhất 0,00611. Lần 20:24 (sau khi chọn tầm, "
               "chỉ ngày mai) cho 19/12: cả nước 0,0437, Hà Nội 0,0563 mol/m²; 959/2.787 ô vượt P95.")
DU_BAO_VI_SAO = ("Nhóm đặt tiêu chí trước khi chạy: một tầm chỉ giữ nếu ACC (tương quan giữa độ lệch dự báo và độ lệch thật so với khí hậu) "
                 "từ 0,6 trở lên, mốc ECMWF dùng để đo tầm dự báo còn kỹ năng, và chắc chắn hơn mốc tốt nhất (cận dưới khoảng tin cậy 95% của "
                 "skill score > 0, bootstrap theo ngày). Thử 1–7 ngày trên cả năm 2025: ngày mai ACC 0,65, SS 0,25 (0,21–0,29); +2 ngày ACC chỉ "
                 "0,50 vì độ lệch CO tắt nhanh (tự tương quan 0,64 sau 1 ngày, 0,49 sau 3 ngày); từ +5 ngày mô hình thua cả khí hậu. Nên chỉ "
                 "dự báo ngày mai (QD-012, hình 10-tam-du-bao).")
DU_BAO_HOI_DAP = ("Trên test cả năm 2025, RMSE ngày mai 0,00492 mol/m², thấp hơn mốc tốt nhất 13,4%, ACC 0,65. "
                  "Số test hơi lạc quan vì lúc test dùng thời tiết đo thay dự báo; bỏ hẳn thời tiết thì sai số ngày mai "
                  "chỉ tăng 1,5%, nên phần lạc quan không quá mức đó. Mô hình kéo về mức trung bình nên báo trước ô vượt P95 rất kém "
                  "(trúng 1,5–3,1%). Mọi dự báo phát ra đều được lưu; lần kiểm đầu: dự báo phát 12:38 cho 18/12 có RMSE 0,00427 trên 439 ô "
                  "đo được, giữ CO gần nhất 0,00611; một ngày nên chỉ là một điểm kiểm tra (QD-012).")

# mỗi người nói liền một lượt: Khải → Đăng → Trọng → Sang
THU_TU = [s_bia, s_noi_dung, s_bai_toan, s_phan_cong, s_du_lieu, s_thu_thap, s_chat_luong, s_5v,          # Khải
          s_kien_truc, s_ha_tang, s_luu_tru, s_phan_vung, s_chay_lai, s_thay_doi,                          # Đăng
          s_batch, s_hieu_nang, s_co_vung_mua, s_tuong_quan, s_kmeans, s_hoi_quy, s_du_bao, s_ket_qua_chinh,  # Trọng
          s_streaming, s_so_do_stream, s_dashboard, s_han_che, s_doi_chieu, s_demo, s_cam_on]              # Sang

# ============================ KỊCH BẢN ============================

DEMO = [
    ("Trước buổi (Đăng, 15 phút trước giờ)", "—",
     "Đóng ứng dụng nặng. PowerShell: `wsl -d Ubuntu-22.04`, rồi `cd /mnt/f/HK1_Nam04/TH_BigData` và "
     "`bash pipeline/infra/demo_stream.sh bat_that` (~2,5 phút: bật HDFS, YARN, Kafka, consumer, producer dữ liệu thật; nạp bù 3 ngày "
     "chạy nền thêm 3–4 phút). Mở sẵn http://localhost:9870 và "
     "http://localhost:8088. Cửa sổ PowerShell khác: `powershell -ExecutionPolicy Bypass -File .\\app\\chay.ps1` "
     "(mở http://127.0.0.1:8765)."),
    ("1. HDFS", "45 s",
     "Mở http://localhost:9870 → tab Datanodes: 4 nút In service. Utilities → Browse the file system → `/co_vetinh/s5p_co`: "
     "729 thư mục `date=…`. Nói: dữ liệu lưu phân tán, bảng sạch nhân bản 2."),
    ("2. Luồng dữ liệu thật", "30 s",
     "Ubuntu: `bash pipeline/infra/demo_stream.sh trang_thai`: chế độ `nrt`, lần hỏi NASA gần nhất, lượt bay thật gần nhất (giờ chụp, "
     "số điểm ảnh, cảnh báo), lượt kế tiếp dự kiến. Nói: producer cứ 10 phút hỏi NASA, file mới thì tải và gửi Kafka."),
    ("3. YARN", "20 s",
     "Mở http://localhost:8088: ứng dụng `co_vetinh_stream_canh_bao` RUNNING."),
    ("4. Dashboard, Gần thời gian thực → Dữ liệu thật", "90 s",
     "http://127.0.0.1:8765 → Gần thời gian thực, nút **Dữ liệu thật** ở góc phải. Chỉ: giờ chụp của lượt bay gần nhất (giờ VN), bản đồ "
     "cột CO lượt bay đó, viền đỏ là ô đất liền vượt P95, chấm vàng là điểm cháy FIRMS 24 giờ; bảng cảnh báo; trễ NASA ~45 phút và trễ "
     "xử lý ~40 giây; dòng \"Lượt kế tiếp (ước tính)\". Đổi ô \"Lượt bay\" sang ngày trước. Nói rõ: tháng 12 năm nay ~30% ô vượt "
     "ngưỡng 2024–2025, bản gần thực khớp bản OFFL nên không phải lỗi nguồn."),
    ("5. Dự báo ngày mai", "30 s",
     "Dashboard → Dự báo. Chỉ: ngày mốc và giờ chạy (tự chạy lại sau mỗi lượt bay thật), bản đồ ô dự báo vượt P95 của ngày mai; "
     "khối **Vì sao 1 ngày**: ACC theo tầm 1–7 ngày, chỉ ngày mai trên vạch 0,6 (0,65; +2 ngày 0,50). Biểu đồ vùng: đường đo thật nối "
     "sang ngày dự báo. Bảng Dự báo so với thực tế: dự báo phát hôm trước so với lượt bay đã đo."),
    ("6. Spark UI", "45 s",
     "Link in ở dòng cuối `bat_that` (không dùng localhost:4040) → tab Structured Streaming: các micro-batch khi lượt bay vào (vài chục "
     "nghìn bản ghi một lúc), thời gian mỗi batch."),
    ("7. Kết quả batch trên dashboard", "60 s",
     "Màn Bản đồ CO (kéo thanh thời gian, bật Điểm cháy FIRMS; chỉ Hoàng Sa, Trường Sa; nút \"Dữ liệu thật\" xem các ngày gần thực), "
     "màn Phân tích & ML (cụm, hồi quy, P95)."),
    ("8. Phát lại (nếu còn thời gian)", "60 s",
     "Ubuntu: `bash pipeline/infra/demo_stream.sh bat` (~35 s, tự dừng chế độ thật). Dashboard chọn **Phát lại**: độ trễ ~10 s, "
     "thông lượng, kiểm chéo 100% / 99,65%. Nói: giờ quét là của tháng 03/2025."),
    ("Sau buổi", "25 s", "`bash pipeline/infra/demo_stream.sh tat` rồi `bash pipeline/infra/tat.sh`; Ctrl+C cửa sổ app."),
]

DU_PHONG = [
    "Producer hoặc consumer chết (`trang_thai` báo `tắt`): `demo_stream.sh tat` rồi `bat_that` lại; xem `/tmp/co_vetinh_nrt_producer.log`, "
    "`/tmp/co_vetinh_demo_consumer.log`.",
    "Mất mạng hoặc NASA lỗi: dữ liệu thật đã nạp vẫn xem được trên dashboard; cần luồng chạy thì chuyển "
    "`bash pipeline/infra/demo_stream.sh bat` (phát lại, không cần mạng).",
    "Lượt bay của chính ngày demo có trên NASA khoảng 13:35–14:30; demo buổi sáng thì lượt mới nhất là của hôm trước, vẫn là dữ liệu thật.",
    "Dashboard báo \"Demo streaming đang tắt\" dù luồng chạy: đồng hồ WSL chạy nhanh hơn Windows vài chục giây; app đã cho phép lệch tới "
    "120 s (sửa 17/12). Nếu vẫn báo tắt, bấm Làm mới; cảnh báo vẫn hiện trong bảng.",
    "Máy chậm, thiếu RAM: đóng trình duyệt nhiều tab; khi luồng chạy WSL chỉ còn ~0,4 GB trống (đo 17/12).",
    "Máy hỏng hẳn: mở ảnh chạy thật 17/12 trong `docs/hinh/minh-chung/`: `hdfs-datanode.png`, `hdfs-co-vetinh.png`, "
    "`yarn-ung-dung.png`, `spark-streaming-chi-tiet.png`, `app-streaming.png`, `cmd-01…04*.png`. App vẫn chạy không cần cụm "
    "(đọc `data/app/`), chỉ màn Gần thời gian thực không có lô mới.",
]

HOI_DAP = [
    ("Dữ liệu này có phải đã được xử lý sẵn không?",
     "Là mức L2 của ESA/Copernicus: giá trị cột CO cho từng điểm ảnh, từng lần quét; mức dưới chỉ là phổ ánh sáng. Dữ liệu còn nguyên "
     "điểm thiếu, giá trị fill, cờ qa: trong 14.150.799 điểm ảnh trong khung chỉ 46,1% dùng được. Nhóm tự lọc, cắt khung, gộp lưới, ghép nguồn bằng Spark."),
    ("Sao gọi là gần thực mà không phải thời gian thực?",
     "Vệ tinh bay qua Việt Nam mỗi ngày một lần, quanh 13:30. NASA phát file gần thực sau 42–51 phút theo dấu thời gian CMR (lượt 16–18/12). "
     "Hệ thống chỉ thêm 40–51 s từ lúc tải được file (tải ~30 s, Kafka, Spark), cộng tối đa 10 phút chờ lần hỏi kế tiếp. Lượt nhận trực "
     "tiếp 18/12 chậm hơn hai giờ vì NASA: tới sau 14:44 CMR mới trả về file, rồi máy chủ tải lỗi HTTP 502 ba vòng; phần hệ thống vẫn 51 s."),
    ("Streaming đang chạy dữ liệu cũ à?",
     "Không, chế độ chính là dữ liệu thật (QD-011): producer hỏi NASA CMR mỗi 10 phút, tải file Sentinel-5P NRTI mới, lúc bật nạp bù 3 ngày. "
     "Chế độ phát lại 03/2025 (QD-009) giữ làm dự phòng và để đo thông lượng, kiểm chéo với batch (100% / 99,65%)."),
    ("Sao tháng 12 nhiều ô vượt ngưỡng vậy (~30%)?",
     "Ngưỡng P95 tính từ 2024–2025. Nhóm so cùng một quỹ đạo ngày 12/12 giữa bản gần thực và bản OFFL: khớp r = 0,999, lệch −0,09%, "
     "số ô vượt 277 so với 265. Vậy cột CO tháng 12/2026 cao hơn hai năm trước, không phải lỗi nguồn. Hướng sửa: ngưỡng cập nhật theo năm."),
    ("qa_value là gì, sao chọn 0,5?",
     "Cờ chất lượng 0–1 của từng điểm ảnh (mây, điều kiện đo). Thực tế chỉ có 4 mức 0; 0,4; 0,7; 1,0. ESA khuyên dùng > 0,5; nâng lên 0,7 "
     "chỉ còn 7,9% dữ liệu (chỉ giữ mức 1,0), không đủ phủ."),
    ("Sao GBT chỉ hơn mốc 1,3%?",
     "Khí hậu ô–tháng đã giải thích 50% (R² 0,500); đặc trưng tại chỗ (cháy, thời tiết) thêm rất ít. Giả thuyết: khói vận chuyển xa từ "
     "ngoài khung (Lào, Myanmar) chưa có trong đặc trưng. Nhóm báo đúng số, không chỉnh."),
    ("Sao K-Means chỉ 2 cụm?",
     "Chọn theo silhouette trên k = 2…8: k = 2 cao nhất 0,717 (k = 3: 0,594; k = 4: 0,452). Dữ liệu chia Bắc–Nam rất rõ; tách nhỏ hơn "
     "thì cụm kém tách."),
    ("Tương quan 0,2 có ý nghĩa không?",
     "Yếu nhưng dương và ổn định: Tây Bắc mùa khô n = 48.076 ô–ngày, tăng theo trễ 1–2 ngày; mùa mưa gần 0. Khớp cơ chế đốt sinh khối mùa khô."),
    ("Sao không dùng MySQL hay MongoDB?",
     "Bài toán là quét và tổng hợp hàng triệu dòng, không cập nhật từng dòng. Parquet lưu theo cột trên HDFS: 92,1 MB so với CSV 480,1 MB, "
     "truy vấn 2 cột 0,55 s; Spark đọc trực tiếp, chia task song song."),
    ("Sao không dùng Airflow như đề xuất?",
     "QD-010: dữ liệu lịch sử xử lý một lần, không có lịch chạy hằng ngày; Airflow thêm tiến trình nền khi WSL chỉ còn ~2,6 GB lúc Spark "
     "chạy. Script một lệnh 28,2 phút, tự đếm số dòng 8 bảng."),
    ("4 DataNode trên một máy có ý nghĩa gì?",
     "Minh hoạ cơ chế của HDFS: chia block, nhân bản, chịu lỗi. Thí nghiệm: hệ số 1 tắt dn2 thì \"Could not obtain block\", hệ số 2 vẫn "
     "đọc được. Không tăng tốc thật vì chung ổ đĩa, đã ghi ở phần hạn chế."),
    ("Dữ liệu có đủ lớn để gọi là Big Data?",
     "Thô nếu tải nguyên file ~115 GB/năm (226 MB/quỹ đạo); cắt ở nguồn còn 488 MB/2 năm, cắt chính là một bước xử lý dữ liệu lớn. "
     "8 bảng trên HDFS 27,8 triệu dòng; 3 định dạng; luồng tới 14.941 bản ghi/s; chỉ 46,1% điểm ảnh dùng được."),
    ("Sao Spark chỉ nhanh hơn Python 1,4 lần?",
     "Dữ liệu cỡ vài trăm MB: Python một tiến trình xử lý chỉ 34,5 s nhưng mất 183 s đưa 729 thư mục lên HDFS. Spark ghi song song thẳng "
     "lên HDFS, lợi dần khi dữ liệu tăng (1 tháng thì Python còn nhanh hơn)."),
    ("Kết quả stream và batch có khớp nhau không?",
     "Kiểm chéo 03/2025: 1.709 cảnh báo batch đều có trong stream (100%); stream có 1.715, 6 thừa do một quỹ đạo bị chia sang 2 "
     "micro-batch (99,65%). Hướng sửa: cửa sổ theo thời gian quét + watermark."),
    ("Sao chọn lưới 0,1°?",
     "Đo 3 mức trên 2 năm: 0,05° chỉ 1,01 điểm ảnh/ô, 98,7% ô chỉ 1 điểm; 0,1° có 1,98 điểm/ô, 25,9% ô 1 điểm; 0,25° chỉ 1.147 ô/ngày, quá thô (QD-005)."),
    ("Vì sao dự báo 1 ngày?",
     DU_BAO_VI_SAO),
    ("Dự báo ngày mai tin được tới đâu?",
     DU_BAO_HOI_DAP),
    ("Bản đồ có Hoàng Sa, Trường Sa không?",
     "Mọi bản đồ (hình báo cáo và dashboard) đều đánh dấu QĐ. Hoàng Sa, QĐ. Trường Sa (Việt Nam). Khung dữ liệu lon 102,1–109,5 chưa "
     "phủ tới hai quần đảo nên đánh dấu vị trí."),
]


def viet_kich_ban():
    tong = {}
    dong = ["# Kịch bản thuyết trình và demo", "",
            "File này do `pipeline/tools/tao_slide_bao_cao.py` sinh ra cùng lúc với slide "
            "`docs/bao-cao/Nhom4_Slide_BaoCao_BigData_CO.pptx`. Lời nói dưới đây cũng nằm trong phần ghi chú (Notes) của từng slide.",
            "Sửa lời thì sửa trong script rồi chạy lại.", "",
            "Giả định thời lượng: khoảng 20 phút nói + 6 phút demo (QD môn không ghi thời lượng; hỏi lại giảng viên nếu khác).", "",
            "## 1. Lịch nói", "", "| Slide | Tiêu đề | Người nói | Giây |", "|---|---|---|---|"]
    for i, (td, ai, giay, _) in enumerate(B.loi, 1):
        dong.append(f"| {i} | {td} | {NGUOI[ai]} | {giay} |")
        tong[ai] = tong.get(ai, 0) + giay
    demo_giay = sum(int(g.split()[0]) for _, g, _ in DEMO if g[0].isdigit())
    dong += ["", "| Người | Thời gian nói | Ghi chú |", "|---|---|---|"]
    for ai in "TKĐS":
        ghi = f"+ demo ~{demo_giay // 60} phút {demo_giay % 60} giây" if ai == "S" else ""
        dong.append(f"| {NGUOI[ai]} | {tong[ai] // 60} phút {tong[ai] % 60:02d} giây | {ghi} |")
    t = sum(tong.values())
    dong += [f"| **Tổng** | **{t // 60} phút {t % 60:02d} giây** | + demo |", "",
             "## 2. Lời nói từng slide", ""]
    for i, (td, ai, giay, loi) in enumerate(B.loi, 1):
        dong += [f"**Slide {i} · {td}** · {NGUOI[ai]} · ~{giay} s", "", loi, ""]
    dong += ["## 3. Demo (Sang điều khiển, Đăng hỗ trợ)", "",
             "Lệnh lấy từ `docs/HUONG_DAN_DEMO.md`. Lệnh `bash` gõ trong cửa sổ Ubuntu đã `cd /mnt/f/HK1_Nam04/TH_BigData`.", "",
             "| Bước | Thời lượng | Làm gì, nói gì |", "|---|---|---|"]
    for b, g, n in DEMO:
        dong.append(f"| {b} | {g} | {n} |")
    dong += ["", f"Tổng các bước trình diễn: khoảng {demo_giay // 60} phút {demo_giay % 60} giây.", "",
             "### Phương án dự phòng", ""] + [f"- {x}" for x in DU_PHONG]
    dong += ["", "## 4. Câu hỏi thầy có thể hỏi", "",
             "Người trả lời: câu về dữ liệu, mô hình (Trọng, Khải); hạ tầng, lưu trữ (Đăng); luồng, dashboard (Sang).", ""]
    for i, (h, d) in enumerate(HOI_DAP, 1):
        dong += [f"**{i}. {h}**", "", d, ""]
    KICH_BAN.write_text("\n".join(dong), encoding="utf-8")
    return tong, demo_giay


# ============================ LẮP RÁP ============================

def sap_xep_va_xoa(giu):
    """Giữ đúng các slide trong `giu` theo thứ tự đó, xoá slide mẫu còn lại."""
    prs = B.prs
    lst = prs.slides._sldIdLst
    theo_part = {}
    for sid in list(lst):
        theo_part[prs.part.related_part(sid.rId)] = sid
    giu_part = [s.part for s in giu]
    for part, sid in list(theo_part.items()):
        if part not in giu_part:
            lst.remove(sid)
            prs.part.drop_rel(sid.rId)
    for part in giu_part:
        sid = theo_part[part]
        lst.remove(sid)
        lst.append(sid)


def so_trang_tat_ca():
    for i, sl in enumerate(B.thu_tu, 1):
        cu = [s for s in sl.shapes if s.has_text_frame and s.text_frame.text.strip().isdigit()
              and abs(Emu(s.left).inches - 18.45) < 0.05 and abs(Emu(s.top).inches - 10.05) < 0.05]
        if cu:
            dat_chu(cu[0], str(i))
        else:
            so_trang(sl, i)


def xuat_office(pptx, pdf=None, png_dir=None):
    import win32com.client  # noqa: PLC0415
    app = win32com.client.Dispatch("PowerPoint.Application")
    pres = app.Presentations.Open(str(pptx), True, False, False)
    try:
        if pdf:
            pres.SaveAs(str(pdf), 32)
        if png_dir:
            Path(png_dir).mkdir(parents=True, exist_ok=True)
            for i in range(1, pres.Slides.Count + 1):
                pres.Slides(i).Export(str(Path(png_dir) / f"slide-{i:02d}.png"), "PNG", 1600, 900)
    finally:
        pres.Close()


def main():
    global B
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--png", help="thư mục ghi ảnh PNG từng slide")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    B = Bo()
    for f in THU_TU:
        f()
    sap_xep_va_xoa(B.thu_tu)
    so_trang_tat_ca()
    RA.parent.mkdir(parents=True, exist_ok=True)
    B.prs.save(str(RA))
    tong, demo = viet_kich_ban()
    print(f"Đã ghi {RA} ({len(B.thu_tu)} slide) và {KICH_BAN}")
    for ai in "TKĐS":
        print(f"  {NGUOI[ai]}: {tong[ai]} s")
    print(f"  tổng nói {sum(tong.values())} s, demo {demo} s")
    if a.pdf or a.png:
        xuat_office(RA, RA.with_suffix(".pdf") if a.pdf else None, a.png)
        print("Đã xuất", "PDF" if a.pdf else "", "PNG" if a.png else "")


if __name__ == "__main__":
    main()
