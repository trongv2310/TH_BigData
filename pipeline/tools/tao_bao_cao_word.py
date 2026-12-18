"""
GĐ08: dựng báo cáo Word của đồ án từ nhật ký, QD, hình đã vẽ và ảnh minh chứng.

    python pipeline/tools/tao_bao_cao_word.py            # ghi docx, rồi nhờ Word cập nhật mục lục và xuất PDF
    python pipeline/tools/tao_bao_cao_word.py --khong-pdf

Sửa câu chữ hay số liệu thì sửa ở đây rồi chạy lại; không sửa tay file .docx (lần dựng sau sẽ ghi đè).
Mọi số lấy từ docs/nhat-ky/00–06 và metrics/so_do.jsonl.

Trình bày theo file mẫu báo cáo của khoa (biến môi trường MAU_WORD, mặc định CNTT-KLCN233.docx ở thư mục KLCN, nằm ngoài repo):
mở mẫu, giữ styles, đánh số đa cấp, khung bìa, lề và số trang; xoá nội dung của mẫu rồi đổ nội dung đồ án vào bằng style của mẫu.
"""
import argparse
import copy
import os
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image

GOC = Path(__file__).resolve().parents[2]
HINH = GOC / "docs" / "hinh"
# dự báo chạy trên dữ liệu thật (nhật ký 10 mục (c)); điền sau lần chạy mốc 18/12
DU_BAO_THAT_BC2 = ("Lần đối chiếu đầu tiên với số đo thật: dự báo phát lúc 12:38 ngày 18/12 (mốc 17/12, trước khi vệ tinh bay qua lúc 12:53) cho ngày "
                   "18/12, so trên 439 ô đất liền có số đo của lượt 47568, có RMSE 0,00427 mol/m², lệch trung bình +0,00061; giữ CO đo gần nhất trên "
                   "cùng các ô có RMSE 0,00611. Trung bình 439 ô: dự báo 0,0454, đo 0,0448. Một ngày và một phần lượt bay nên chỉ là một điểm kiểm tra, "
                   "nhưng khớp với số test 2025. Sau khi lượt 18/12 về (15:48), dự báo tự chạy lại: cả nước 19/20/21/12 là 0,0440 / 0,0438 / 0,0441 mol/m². "
                   "Sau khi chọn tầm (tối 18/12) hệ thống chỉ dự báo ngày mai: lần chạy 20:24 cho 19/12 ra cả nước 0,0437, Hà Nội 0,0563, "
                   "TP.HCM 0,0430, Tây Bắc 0,0439, ĐBSCL 0,0411 mol/m²; 959/2.787 ô vượt P95.")
DU_BAO_THAT_BC = ("Chạy trên dữ liệu thật (`pipeline/du_bao/chay_nrt.py`, tự chạy lại sau mỗi lượt bay khi bật `demo_stream.sh bat_that`): "
                  "lần chạy 14:47 ngày 18/12/2026 (khi còn dự báo 3 tầm) lấy mốc 18/12, CO gần nhất là lượt bay 17/12 vì lượt 18/12 lúc 14:45 NASA chưa phát; "
                  "118 điểm cháy FIRMS 24 giờ trong Việt Nam; thời tiết dự báo Open-Meteo cho 137 điểm. Cột CO trung bình cả nước dự báo cho "
                  "19, 20, 21/12 là 0,0439 / 0,0440 / 0,0439 mol/m² (đo ngày 17/12: 0,0421); Hà Nội 0,0570 / 0,0567 / 0,0577; TP.HCM "
                  "0,0430 / 0,0432 / 0,0430; Tây Bắc 0,0435 / 0,0437 / 0,0437; ĐBSCL 0,0417 / 0,0418 / 0,0411. Khoảng 1.050–1.170 trên 2.787 "
                  "ô dự báo vượt P95, phù hợp với việc tháng 12/2026 đang có ~30% ô vượt (mục 4.6). Mỗi lần chạy lưu một file riêng, không "
                  "ghi đè, để khi ngày đích có lượt bay thì so được dự báo với số đo; dashboard có màn Dự báo cho phần này.")
MC = HINH / "minh-chung"
RA = GOC / "docs" / "bao-cao" / "Nhom7_BaoCao_DoAn_BigData_CO.docx"

TEN_DE_TAI = ("XÂY DỰNG HỆ THỐNG BIG DATA GIÁM SÁT KHÍ CO VÀ ĐIỂM CHÁY TRÊN LÃNH THỔ VIỆT NAM "
              "THEO THỜI GIAN GẦN THỰC TỪ DỮ LIỆU VỆ TINH")
NHOM = [("Hồ Sĩ Khải", "2001230365"), ("Tống Văn Trọng", "2001230990"),
        ("Cao Hải Đăng", "2001230174"), ("Huỳnh Quang Sang", "2001230757")]
MAU = Path(os.environ.get("MAU_WORD", r"F:\HK1_Nam04\KLCN\BAO_CAO_WORD\BaoCaoKLCN\CNTT-KLCN233.docx"))
RONG_CHU = 9071                      # bề rộng vùng chữ của mẫu (dxa): A4, lề trái 3 cm, phải 2 cm

doc = Document(str(MAU))
chuong = 0
dem_hinh = 0
dem_bang = 0
SECT = {}                            # kiểu section của mẫu: dau (số La Mã từ i, có chân trang), roman, c1 (số từ 1), thuong
section_mo = None                    # kiểu của section đang viết, đóng lại khi sang tiêu đề cấp 1 kế tiếp


# ---------------------------------------------------------------- nền mẫu
def chu_cua(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


def nen_mau():
    """Giữ hai trang bìa của mẫu, lấy các kiểu section của mẫu, xoá phần còn lại của thân mẫu."""
    than = doc.element.body
    con = list(than.iterchildren())
    ngat = [i for i, el in enumerate(con) if el.tag == qn("w:p") and el.find(qn("w:pPr") + "/" + qn("w:sectPr")) is not None]

    def sect(i):
        return copy.deepcopy(con[i].find(qn("w:pPr") + "/" + qn("w:sectPr")))
    # thứ tự section của mẫu: bìa chính, bìa phụ, lời cảm ơn (La Mã từ i, có chân trang), các trang đầu (La Mã),
    # chương 1 (số Ả Rập từ 1), các chương sau (đánh tiếp)
    SECT["dau"] = sect(ngat[2])
    SECT["roman"] = sect(ngat[3])
    SECT["c1"] = sect(ngat[9])
    SECT["thuong"] = sect(ngat[10])
    for el in con[ngat[1] + 1:]:
        if el.tag != qn("w:sectPr"):
            than.remove(el)
    than.replace(than.find(qn("w:sectPr")), copy.deepcopy(SECT["thuong"]))
    sua_bia(con[:ngat[0] + 1])
    sua_bia(con[ngat[0] + 1:ngat[1] + 1])
    cp = doc.core_properties
    cp.author = cp.last_modified_by = "Nhóm 7 - 14DHTH05"
    cp.title = TEN_DE_TAI
    cp.subject = "Báo cáo đồ án môn Thực hành Big Data"
    cp.keywords = cp.comments = cp.category = ""
    cp.revision = 1


def dat_chu(p, *manh):
    """Ghi lần lượt các mảnh chữ vào các run có w:t của đoạn p (giữ định dạng run của mẫu), run thừa để trống."""
    runs = [r for r in p.iter(qn("w:r")) if r.find(qn("w:t")) is not None]
    for i, r in enumerate(runs):
        t = r.find(qn("w:t"))
        t.text = manh[i] if i < len(manh) else ""
        t.set(qn("xml:space"), "preserve")


def sua_bia(ds):
    """Thay chữ trên bìa mẫu bằng thông tin đồ án; giữ khung, logo, cỡ chữ và vị trí của mẫu."""
    sv = []
    for el in ds:
        if el.tag != qn("w:p"):
            continue
        t = chu_cua(el)
        if t == "KHÓA LUẬN CỬ NHÂN":
            dat_chu(el, "BÁO CÁO ĐỒ ÁN MÔN")
        elif t == "ĐỊNH HƯỚNG TÍCH HỢP":
            dat_chu(el, "THỰC HÀNH BIG DATA")
        elif t.startswith("ĐỀ TÀI:"):
            dat_chu(el, "ĐỀ TÀI: ", TEN_DE_TAI)
            sau = el.getnext()       # đề tài đồ án dài hơn đề tài mẫu một dòng: bớt một dòng trống để bìa vẫn một trang
            if sau is not None and sau.tag == qn("w:p") and not chu_cua(sau):
                sau.getparent().remove(sau)
        elif t.startswith("Giảng viên hướng dẫn"):
            dat_chu(el, "Giảng viên hướng dẫn", ": ", "Trương Trung Tín")
            lop = copy.deepcopy(el)
            dat_chu(lop, "Lớp", ": ", "14DHTH05 - Nhóm 7")
            el.addnext(lop)
        elif t.startswith("TP."):
            dat_chu(el, "TP.  Hồ Chí Minh, tháng 12  -  2026")
        elif re.match(r"\d{10} ", t):
            sv.append(el)
    while len(sv) < len(NHOM):
        moi = copy.deepcopy(sv[-1])
        sv[-1].addnext(moi)
        sv.append(moi)
    for el, (ten, mssv) in zip(sv, NHOM):
        dat_chu(el, f"{mssv} ", "-", f" {ten}")


def het_section():
    """Đóng section đang viết bằng một đoạn mang sectPr của mẫu (Word sang trang mới, đổi kiểu số trang nếu cần)."""
    global section_mo
    if section_mo is None:
        return
    p = doc.add_paragraph(style="word")
    p.paragraph_format.first_line_indent = Cm(0)
    p._p.get_or_add_pPr().append(copy.deepcopy(SECT[section_mo]))
    section_mo = None


def ket_thuc():
    """Section cuối dùng sectPr của thân tài liệu; bỏ ảnh của mẫu không còn dùng để file không mang theo ảnh khoá luận mẫu."""
    global section_mo
    than = doc.element.body
    than.replace(than.find(qn("w:sectPr")), copy.deepcopy(SECT[section_mo]))
    section_mo = None
    dung = set(re.findall(r'r:(?:embed|id|link)="(rId\d+)"', doc.element.xml))
    for rid, rel in list(doc.part.rels.items()):
        if (rel.reltype.endswith("/image") or rel.reltype.endswith("/hyperlink")) and rid not in dung:
            doc.part.rels.pop(rid)


# ---------------------------------------------------------------- đoạn, tiêu đề, hình, bảng theo style của mẫu
def truong(p, ma_truong, chu_cho=""):
    """Chèn một trường Word (TOC, PAGE...) vào đoạn p."""
    r = p.add_run()
    for loai, noi_dung in (("begin", None), ("instr", ma_truong), ("separate", None), ("text", chu_cho), ("end", None)):
        if loai == "instr":
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = noi_dung
            r._r.append(e)
        elif loai == "text":
            e = OxmlElement("w:t")
            e.text = noi_dung
            r._r.append(e)
        else:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), loai)
            if loai == "begin":
                e.set(qn("w:dirty"), "true")
            r._r.append(e)
    return p


def doan(chu="", dam=False, nghieng=False, can=WD_ALIGN_PARAGRAPH.JUSTIFY, co=None, thut=True, sau=None):
    """Đoạn thân bài: style `word` của mẫu (TNR 13, giãn 1,5 dòng, thụt đầu dòng 1 cm, căn đều)."""
    p = doc.add_paragraph(style="word")
    if can != WD_ALIGN_PARAGRAPH.JUSTIFY:
        p.alignment = can
    if not thut or can != WD_ALIGN_PARAGRAPH.JUSTIFY:
        p.paragraph_format.first_line_indent = Cm(0)
    them_chu(p, chu, dam, nghieng, co)
    if sau is not None:
        p.paragraph_format.space_after = Pt(sau)
    return p


def them_chu(p, chu, dam=False, nghieng=False, co=None):
    """**đậm** và `mã` trong chuỗi."""
    for manh in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", chu):
        if not manh:
            continue
        if manh.startswith("**"):
            r = p.add_run(manh[2:-2])
            r.bold = True
        elif manh.startswith("`"):
            r = p.add_run(manh[1:-1])
            r.font.name = "Consolas"
            r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), "Consolas")
            r.font.size = Pt(11)
        else:
            r = p.add_run(manh)
            r.bold = dam or None
        if nghieng:
            r.italic = True
        if co:
            r.font.size = Pt(co)


def gach(chu, cap=0):
    """Gạch đầu dòng: style `-` của mẫu, cấp 2 là `c3`."""
    p = doc.add_paragraph(style="-" if cap == 0 else "c3")
    p.paragraph_format.keep_with_next = False
    them_chu(p, chu)
    return p


def so_thu_tu(so, chu):
    """Danh sách đánh số viết tay, thân bài style `word`."""
    p = doc.add_paragraph(style="word")
    p.paragraph_format.left_indent = Cm(1.6)
    p.paragraph_format.first_line_indent = Cm(-0.6)
    them_chu(p, f"{so}. {chu}")


def tieu_de_1(ten, kieu, co_so):
    """Tiêu đề cấp 1 mở một section mới như mẫu; co_so=True thì Word tự đánh "CHƯƠNG n." theo danh sách đa cấp của mẫu."""
    global section_mo
    het_section()
    section_mo = kieu
    p = doc.add_paragraph(ten, style="Heading 1")
    p.paragraph_format.keep_with_next = True
    if not co_so:                    # như các tiêu đề không số của mẫu: bỏ đánh số (numId 0), cỡ 16, thụt trái 0,5 cm
        ppr = p._p.get_or_add_pPr()
        num = OxmlElement("w:numPr")
        for ten_th, gt in (("w:ilvl", "0"), ("w:numId", "0")):
            e = OxmlElement(ten_th)
            e.set(qn("w:val"), gt)
            num.append(e)
        ppr.insert(1 if ppr.find(qn("w:pStyle")) is not None else 0, num)
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.first_line_indent = Cm(0)
        p.runs[0].font.size = Pt(16)
    return p


def tieu_de_chuong(ten):
    global chuong, dem_hinh, dem_bang
    chuong += 1
    dem_hinh = dem_bang = 0
    tieu_de_1(ten.upper(), "c1" if chuong == 1 else "thuong", True)


def muc(ten, cap=2):
    """Heading 2–3 của mẫu; số "1.1." / "1.1.1." do danh sách đa cấp của mẫu tự đánh nên bỏ số gõ tay."""
    p = doc.add_paragraph(re.sub(r"^\d+(\.\d+)*\.\s*", "", ten), style=f"Heading {cap}")
    p.paragraph_format.keep_with_next = True


def hinh(duong_dan, chu_thich, rong=15.5, cao_toi_da=11.5, nguon=None):
    """Ảnh trong đoạn style `anh`, chú thích dưới ảnh style `image`: "Hình c.n: ..." như mẫu."""
    global dem_hinh
    dem_hinh += 1
    w, h = Image.open(duong_dan).size
    rong = min(rong, cao_toi_da * w / h)
    p = doc.add_paragraph(style="anh")
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.left_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(duong_dan), width=Cm(rong))
    nhan = f"{chuong}.{dem_hinh}" if chuong else f"{dem_hinh}"
    c = doc.add_paragraph(style="image")
    c.paragraph_format.space_after = Pt(6)
    c.add_run(f"Hình {nhan}: {chu_thich}")
    if nguon:
        r = c.add_run(f" (Nguồn: {nguon})")
        r.font.size = Pt(11)
    return nhan


def doan_o(p, can=WD_ALIGN_PARAGRAPH.LEFT):
    """Đoạn trong ô bảng như mẫu: style `word`, không thụt, giãn 1,1 dòng."""
    p.style = doc.styles["word"]
    p.alignment = can
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.line_spacing = 1.1
    pf.space_before = pf.space_after = Pt(1)


def bang(tieu_de, cot, dong, rong=None, co=11, can_so=True):
    """Chú thích trên bảng style `table`: "Bảng c.n: ..."; bảng TableGrid, hàng tiêu đề in đậm, lặp lại khi sang trang."""
    global dem_bang
    nhan = None
    if tieu_de:                      # tieu_de=None: bảng không đánh số (ví dụ bảng viết tắt)
        dem_bang += 1
        nhan = f"{chuong}.{dem_bang}" if chuong else f"{dem_bang}"
        c = doc.add_paragraph(style="table")
        c.paragraph_format.keep_with_next = True
        c.add_run(f"Bảng {nhan}: {tieu_de}")
    t = doc.add_table(rows=1, cols=len(cot))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, ten in enumerate(cot):
        o = t.rows[0].cells[i]
        o.text = ""
        r = o.paragraphs[0].add_run(ten)
        r.bold = True
        r.font.size = Pt(co)
        doan_o(o.paragraphs[0], WD_ALIGN_PARAGRAPH.CENTER)
        o.paragraphs[0].paragraph_format.keep_with_next = True
    for d in dong:
        hang = t.add_row().cells
        for i, gt in enumerate(d):
            o = hang[i]
            o.text = ""
            p = o.paragraphs[0]
            them_chu(p, str(gt), co=co)
            la_so = can_so and i > 0 and str(gt).replace(".", "").replace(",", "").replace(" ", "").replace("%", "") \
                .replace("−", "").replace("-", "").replace("/", "").replace("×", "").replace("s", "").isdigit()
            doan_o(p, WD_ALIGN_PARAGRAPH.CENTER if la_so else WD_ALIGN_PARAGRAPH.LEFT)
    for hang in t.rows:
        for o in hang.cells:
            va = OxmlElement("w:vAlign")
            va.set(qn("w:val"), "center")
            o._tc.get_or_add_tcPr().append(va)
    # nhắc Word lặp hàng tiêu đề khi bảng sang trang
    trpr = t.rows[0]._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader")
    e.set(qn("w:val"), "true")
    trpr.append(e)
    if rong:
        for hang in t.rows:
            for i, w in enumerate(rong):
                hang.cells[i].width = Cm(w)
    doc.add_paragraph(style="word").paragraph_format.space_after = Pt(4)
    return nhan


def to_nen(o, mau):
    tcpr = o._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), mau)
    tcpr.append(shd)


def ma_nguon(chu, tieu_de=None):
    if tieu_de:
        p = doc.add_paragraph(style="word")
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(tieu_de)
        r.italic = True
        r.font.size = Pt(11)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    o = t.rows[0].cells[0]
    to_nen(o, "F3F4F6")
    o.text = ""
    dau = True
    for dong_ma in chu.strip("\n").splitlines():
        p = o.paragraphs[0] if dau else o.add_paragraph()
        dau = False
        p.style = doc.styles["Ma nguon"]
        r = p.add_run(dong_ma if dong_ma else " ")
        r.font.name = "Consolas"
        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), "Consolas")
    doc.add_paragraph(style="word").paragraph_format.space_after = Pt(4)


def cai_dat_kieu():
    """Chỉ thêm style khối mã (mẫu không có); mọi style khác dùng nguyên của mẫu."""
    ma = doc.styles.add_style("Ma nguon", 1)
    ma.base_style = doc.styles["word"]
    ma.font.name = "Consolas"
    ma.font.size = Pt(8)
    rf = ma.element.get_or_add_rPr().get_or_add_rFonts()
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(k), "Consolas")
    pf = ma.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    pf.left_indent = Cm(0.3)
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT


def tieu_de_khong_so(ten, kieu="thuong"):
    """Tiêu đề cấp 1 không đánh số chương (lời cảm ơn, mục lục, tài liệu, phụ lục...)."""
    return tieu_de_1(ten, kieu, False)


# ---------------------------------------------------------------- phần đầu
def phan_dau():
    tieu_de_khong_so("LỜI CẢM ƠN", "dau")
    doan("Nhóm 7 xin cảm ơn thầy Trương Trung Tín đã hướng dẫn môn Thực hành Big Data, từ các buổi dựng Spark Standalone, Hadoop HDFS và YARN "
         "đến góp ý cho đề xuất đồ án. Những bài thực hành đó là nền để nhóm tự dựng được cụm xử lý cho dữ liệu vệ tinh trong đồ án này.")
    doan("Nhóm cũng cảm ơn NASA (Earthdata, GES DISC, Harmony, FIRMS), chương trình Copernicus của Liên minh châu Âu và Cơ quan Vũ trụ châu Âu (ESA), "
         "dự án Open-Meteo và GADM đã công bố miễn phí dữ liệu mà đồ án sử dụng.")
    doan("Báo cáo chắc chắn còn thiếu sót. Nhóm mong nhận được góp ý của thầy để hoàn thiện hơn.")
    doan("Nhóm 7 · Lớp 14DHTH05", dam=True, can=WD_ALIGN_PARAGRAPH.RIGHT).paragraph_format.space_before = Pt(6)

    tieu_de_khong_so("NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN", "roman")
    for _ in range(18):             # dòng chấm để ghi nhận xét: một tab có dấu chấm dẫn chạy hết bề rộng chữ
        p = doc.add_paragraph(style="word")
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.tab_stops.add_tab_stop(Pt(RONG_CHU / 20 - 1), 2, 1)   # tab phải, dẫn bằng dấu chấm
        p.add_run("\t")
    doan("TP. Hồ Chí Minh, ngày ..... tháng ..... năm 2026", nghieng=True,
         can=WD_ALIGN_PARAGRAPH.RIGHT).paragraph_format.space_before = Pt(6)
    doan("Giảng viên hướng dẫn", dam=True, can=WD_ALIGN_PARAGRAPH.CENTER).paragraph_format.left_indent = Cm(9)

    def doan_muc_luc():
        """Đoạn chứa trường TOC: dấu đoạn còn lại sau danh sách để rất nhỏ, khỏi tràn sang trang trắng."""
        p = doc.add_paragraph(style="word")
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        rpr = OxmlElement("w:rPr")
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), "2")
        rpr.append(sz)
        p._p.get_or_add_pPr().append(rpr)
        return p

    # trường mục lục và danh mục giống hệt mẫu
    tieu_de_khong_so("MỤC LỤC", "roman")
    truong(doan_muc_luc(), 'TOC \\o "2-4" \\h \\z \\t "Heading 1,1"', "Nhấn F9 hoặc chạy lại script để cập nhật mục lục.")

    tieu_de_khong_so("DANH MỤC CÁC KÝ HIỆU VÀ CHỮ VIẾT TẮT", "roman")
    tat = [
        ("AQE", "Adaptive Query Execution: Spark tự điều chỉnh kế hoạch chạy (gộp partition nhỏ) lúc đang chạy"),
        ("CMR", "Common Metadata Repository: kho metadata của NASA, dùng để tìm file theo thời gian và khung toạ độ"),
        ("CO", "Carbon monoxide: khí cacbon monoxit"),
        ("FIRMS", "Fire Information for Resource Management System: hệ thống điểm cháy của NASA"),
        ("FRP", "Fire Radiative Power: công suất bức xạ của đám cháy (MW), thể hiện cường độ cháy"),
        ("GBT", "Gradient-Boosted Trees: mô hình cây tăng cường"),
        ("GĐ", "Giai đoạn của đồ án (GĐ00–GĐ08)"),
        ("HDFS", "Hadoop Distributed File System: hệ thống tệp phân tán của Hadoop"),
        ("L2", "Level 2: mức sản phẩm vệ tinh cho giá trị vật lý từng điểm ảnh, từng lần đo"),
        ("NRT", "Near Real-Time: bản dữ liệu vệ tinh ra nhanh, trễ khoảng 1 giờ"),
        ("OFFL", "Offline: bản dữ liệu vệ tinh chuẩn, ra sau 1–2 ngày"),
        ("P95", "Phân vị thứ 95"),
        ("QD", "Quyết định kỹ thuật của nhóm, lưu ở docs/quyet-dinh/"),
        ("RMSE", "Root Mean Square Error: căn bậc hai sai số bình phương trung bình"),
        ("S5P", "Vệ tinh Sentinel-5 Precursor, mang thiết bị TROPOMI"),
        ("TROPOMI", "TROPOspheric Monitoring Instrument: phổ kế trên Sentinel-5P"),
        ("WSL", "Windows Subsystem for Linux: chạy Ubuntu trong Windows"),
        ("YARN", "Yet Another Resource Negotiator: bộ quản lý tài nguyên của Hadoop"),
    ]
    # ba cột như mẫu: viết tắt, tiếng Anh, tiếng Việt ("-" khi không có tên tiếng Anh)
    bang(None, ["Từ viết tắt", "Tiếng Anh", "Tiếng Việt"],
         [(a, *(b.split(": ", 1) if ": " in b else ("-", b))) for a, b in tat], rong=[2.4, 6.0, 7.6], co=12, can_so=False)

    tieu_de_khong_so("DANH MỤC HÌNH ẢNH", "roman")
    truong(doan_muc_luc(), 'TOC \\h \\z \\t "image,1"', "Nhấn F9 để cập nhật.")
    tieu_de_khong_so("DANH MỤC BẢNG BIỂU", "roman")
    truong(doan_muc_luc(), 'TOC \\h \\z \\t "table,1"', "Nhấn F9 để cập nhật.")


# ---------------------------------------------------------------- chương 1
def chuong_1():
    tieu_de_chuong("Tổng quan đề tài")
    muc("1.1. Bối cảnh và lý do chọn đề tài")
    doan("Cacbon monoxit (CO) sinh ra khi nhiên liệu cháy không hoàn toàn: giao thông, công nghiệp, đun nấu và đặc biệt là đốt sinh khối "
         "(đốt rơm rạ, đốt nương, cháy rừng). Ở Việt Nam, mùa khô từ tháng 1 đến tháng 4 trùng với mùa đốt ở vùng núi phía Bắc và Đồng bằng "
         "sông Cửu Long. Trạm quan trắc mặt đất chỉ đo tại một điểm và tập trung ở đô thị, nên khó thấy bức tranh cả nước, nhất là vùng núi xa.")
    doan("Vệ tinh Sentinel-5P của chương trình Copernicus mang phổ kế TROPOMI, mỗi ngày bay qua Việt Nam khoảng 13:30 giờ địa phương và đo "
         "**cột CO** (tổng lượng CO trong cả cột khí từ mặt đất lên đỉnh khí quyển, đơn vị mol/m²) cho từng điểm ảnh khoảng 7 × 5,5 km. "
         "NASA FIRMS phát hiện điểm cháy từ vệ tinh VIIRS và MODIS. Ghép hai nguồn này với thời tiết cho phép theo dõi CO theo vùng, theo mùa "
         "và liên hệ với cháy. Lưu ý: vệ tinh đo cả cột khí, không phải nồng độ sát mặt đất, nên đồ án không gọi kết quả là \"chất lượng không khí\".")
    doan("Ở môn lý thuyết, nhóm từng gặp vấn đề dữ liệu CO đã được người khác tổng hợp sẵn, không còn gì để xử lý. Vì vậy với đồ án này nhóm "
         "chọn dữ liệu mức thấp nhất còn dùng được (L2, từng điểm ảnh, còn nguyên cờ chất lượng) và kiểm tra khả thi trước khi chốt đề tài "
         "(ngày 30/11/2026, thư mục `data_check/`).")

    muc("1.2. Mục tiêu và câu hỏi cần trả lời")
    doan("Đồ án xây dựng một hệ thống Big Data gom dữ liệu CO vệ tinh, điểm cháy và thời tiết trên Việt Nam, lưu và xử lý phân tán bằng "
         "Hadoop HDFS và Apache Spark, có nhánh xử lý luồng bằng Kafka và Spark Structured Streaming, và có dashboard để xem kết quả. "
         "Hệ thống phải trả lời ba câu hỏi đặt ra ở đề xuất:")
    so_thu_tu(1, "CO trên Việt Nam thay đổi theo vùng và theo mùa ra sao?")
    so_thu_tu(2, "Điểm cháy FIRMS liên hệ thế nào với CO tăng (cùng ngày, trễ 1–2 ngày)?")
    so_thu_tu(3, "Có cảnh báo được ô lưới có CO cao bất thường theo thời gian gần thực không?")
    doan("Mục tiêu kỹ thuật: thu thập ba định dạng (NetCDF, CSV, JSON) từ ba nguồn; lưu trên HDFS dạng Parquet phân vùng theo ngày; "
         "phân tích bằng Spark SQL và MLlib (phân cụm, hồi quy, phát hiện bất thường); luồng gần thực cảnh báo ô vượt ngưỡng; trực quan bằng "
         "bản đồ, biểu đồ và dashboard. Mọi con số trong báo cáo là số đo thật (lưu ở `metrics/so_do.jsonl`) hoặc ước lượng có ghi căn cứ.")

    muc("1.3. Dữ liệu sử dụng")
    doan("Đồ án dùng ba nguồn chính và một nguồn phụ, đều miễn phí. Phạm vi thời gian: 01/01/2024–31/12/2025 (731 ngày) cho nhánh batch. "
         "Phạm vi không gian: khung kinh độ 102,1–109,5, vĩ độ 8,2–23,4 bao phần đất liền Việt Nam.")
    bang("Các nguồn dữ liệu", ["Nguồn", "Nội dung", "Định dạng", "Cách lấy", "Đã thu thập"], [
        ("Sentinel-5P TROPOMI CO L2 (bản OFFL)", "cột CO, qa_value, toạ độ, gió ECMWF 10 m cho từng điểm ảnh",
         "NetCDF/HDF5", "NASA CMR tìm file, NASA Harmony cắt khung VN và biến", "1.045/1.050 quỹ đạo, 488 MB, 7.987.247 điểm ảnh có giá trị"),
        ("NASA FIRMS", "điểm cháy VIIRS S-NPP, NOAA-20, MODIS: toạ độ, giờ, FRP, độ tin cậy", "CSV",
         "file năm theo quốc gia, công khai", "6 file, 241.457 điểm cháy"),
        ("Open-Meteo", "nhiệt độ, độ ẩm, mưa, mây, gió theo giờ", "JSON", "API lịch sử, không cần khoá",
         "137 điểm lưới 0,5°, 2.403.528 dòng"),
        ("Open-Meteo CAMS", "CO mô hình (µg/m³), chỉ dùng đối chiếu xu hướng", "JSON", "API chất lượng không khí",
         "42 điểm lưới 1°, 736.848 dòng"),
        ("GADM 4.1", "ranh giới Việt Nam và 63 tỉnh (trước sáp nhập 07/2025)", "Shapefile", "tải zip", "2 file, 324 KB"),
    ], rong=[3.2, 4.0, 1.9, 3.4, 3.5], co=10)
    doan("Sentinel-5P có hai bản sản phẩm CO cùng mức L2 do hệ thống xử lý chính thức của ESA tạo ra: bản **NRT** ra sau khoảng 0,9 giờ, "
         "mỗi file quét 5 phút (13–35 MB), dùng cho nhánh gần thực; bản **OFFL** ra sau 1–2 ngày, mỗi file là cả một vòng quỹ đạo (khoảng 226 MB), "
         "là bản chuẩn cho phân tích lịch sử. Đồ án dùng OFFL cho 2 năm lịch sử.")
    bang("Các mức sản phẩm dữ liệu vệ tinh và mức đồ án sử dụng", ["Mức", "Nội dung", "Dùng trong đồ án"], [
        ("L0", "tín hiệu thô truyền từ vệ tinh về trạm mặt đất", "không (không công bố)"),
        ("L1B", "phổ ánh sáng đã hiệu chuẩn", "không (cần thuật toán vật lý chuyên ngành)"),
        ("**L2**", "giá trị CO của từng điểm ảnh, từng lần đo, kèm cờ chất lượng qa_value", "**có: nguồn chính**"),
        ("L3", "đã gộp lưới, trung bình ngày, tháng", "không: nhóm tự làm bước này bằng Spark"),
        ("L4", "đầu ra mô hình (ví dụ CAMS)", "chỉ đối chiếu xu hướng"),
    ], rong=[1.6, 8.4, 6.0], can_so=False)
    doan("Dữ liệu L2 chưa được làm sạch, chưa gộp, chưa tính trung bình: còn điểm ảnh không có giá trị (mây che), giá trị điền (fill), "
         "và cờ `qa_value` từ 0 đến 1. Toàn bộ khâu lọc, gộp lưới, ghép nguồn, tổng hợp do nhóm làm bằng Spark. Đây là điểm khác với dữ liệu "
         "đã tổng hợp sẵn.")

    muc("1.4. Phạm vi và giới hạn")
    gach("Không gian: khung toạ độ phủ đất liền Việt Nam; thống kê vùng chỉ tính ô lưới có ít nhất 50% diện tích là đất liền Việt Nam. "
         "Các bản đồ trong báo cáo đều thể hiện quần đảo Hoàng Sa và Trường Sa của Việt Nam.")
    gach("Thời gian: lịch sử 2 năm 2024–2025 cho nhánh batch. Nhánh streaming chạy **dữ liệu thật**: file Sentinel-5P NRT mà NASA vừa phát, "
         "nạp bù 3 ngày gần nhất khi bật (QD-011); chế độ **phát lại** file tháng 03/2025 giữ làm dự phòng và để đo thông lượng, kiểm chéo (QD-009).")
    gach("Lưới phân tích 0,1° (khoảng 11 km), chọn bằng đo thử ba mức 0,05°/0,1°/0,25° (QD-005).")
    gach("Cụm chạy trên một máy (WSL Ubuntu 22.04): HDFS 4 DataNode, YARN, Spark 3.5.1, Kafka 4.1.2. Bốn DataNode cùng một ổ đĩa nên "
         "nhân bản chỉ minh hoạ cơ chế chịu lỗi, không tăng độ bền thật.")

    muc("1.5. Vì sao đây là bài toán Big Data")
    bang("Đặc trưng 5V của bài toán (số đo của đồ án)", ["Đặc trưng", "Thể hiện trong đồ án"], [
        ("Volume (khối lượng)", "khoảng 115 GB file CO toàn cầu mỗi năm đi qua Việt Nam (khảo sát 30/11/2026, khoảng 520 file/năm); "
         "cắt khung và biến tại nguồn còn 488 MB cho 2 năm; 27,8 triệu dòng trong 8 bảng trên HDFS"),
        ("Velocity (tốc độ)", "file NRT có trên NASA sau 43–51 phút kể từ lúc chụp (đo 16–17/12/2026); từ lúc thấy file tới khi có cảnh báo "
         "khoảng 40 giây; khi phát lại, nhánh streaming xử lý tới 14.941 bản ghi/giây, trễ trong hệ thống trung bình 5,3 giây"),
        ("Variety (đa dạng)", "NetCDF/HDF5 (vệ tinh), CSV (điểm cháy), JSON (thời tiết), Shapefile (ranh giới); độ phân giải khác nhau "
         "(điểm ảnh 7 × 5,5 km, điểm cháy 375 m, thời tiết 0,5°)"),
        ("Veracity (độ tin cậy)", "trong 14.150.799 điểm ảnh trong khung, chỉ 56,4% có giá trị CO và 46,1% đạt qa > 0,5; có ngày chỉ 4% dùng được"),
        ("Value (giá trị)", "bản đồ CO theo mùa, vùng; nhận diện vùng CO cao; bản đồ và cảnh báo ô vượt ngưỡng lịch sử P95 cho lượt bay của hôm nay"),
    ], rong=[3.6, 12.4], can_so=False)

    muc("1.6. Cấu trúc báo cáo")
    doan("Chương 2 trình bày cơ sở lý thuyết và công nghệ. Chương 3 mô tả thiết kế và triển khai từng tầng của hệ thống, kèm ảnh minh chứng "
         "chạy thật. Chương 4 trình bày kết quả phân tích, kết quả học máy, số đo hiệu năng và đối chiếu với đề xuất. Chương 5 kết luận và nêu "
         "hướng phát triển. Phụ lục có hướng dẫn chạy, cấu trúc thư mục và bảng phân công.")


# ---------------------------------------------------------------- chương 2
def chuong_2():
    tieu_de_chuong("Cơ sở lý thuyết và công nghệ")
    muc("2.1. Hadoop HDFS và YARN")
    doan("HDFS là hệ thống tệp phân tán của Hadoop. Tệp được chia thành các block (mặc định 128 MB), mỗi block lưu trên một hoặc nhiều "
         "DataNode theo hệ số nhân bản (replication). NameNode giữ metadata: cây thư mục, block nào nằm ở DataNode nào. Khi một DataNode "
         "tắt, block có bản sao ở DataNode khác vẫn đọc được. HDFS hợp với kiểu ghi một lần, đọc nhiều lần, quét tuần tự khối lớn, đúng kiểu "
         "dữ liệu lịch sử của đồ án.")
    doan("YARN quản lý tài nguyên của cụm. ResourceManager nhận yêu cầu và cấp container (một phần RAM và vCPU) trên các NodeManager. "
         "Mỗi ứng dụng Spark chạy trên YARN có một ApplicationMaster và các executor nằm trong container. Đồ án cấu hình NodeManager "
         "4.096 MB và 2 vCPU như bài thực hành tuần 2, chạy Spark ở chế độ `--master yarn`.")
    muc("2.2. Apache Spark, Spark SQL và định dạng Parquet")
    doan("Spark xử lý dữ liệu phân tán trong bộ nhớ. Chương trình (driver) mô tả phép biến đổi trên DataFrame; Spark lập kế hoạch thành "
         "các stage và task chạy song song trên executor. Thao tác cần gom dữ liệu theo khoá (groupBy, join) sinh ra bước shuffle, số partition "
         "của shuffle đặt bằng `spark.sql.shuffle.partitions` (mặc định 200). Từ Spark 3.x có **Adaptive Query Execution (AQE)**: lúc chạy, Spark "
         "xem kích thước thật của dữ liệu shuffle để gộp partition nhỏ, đổi kiểu join. Spark SQL cho phép viết truy vấn SQL trên DataFrame. "
         "MLlib cung cấp các thuật toán học máy chạy phân tán.")
    doan("Parquet là định dạng lưu theo cột: các giá trị của cùng một cột nằm cạnh nhau nên nén tốt, và truy vấn chỉ cần vài cột thì chỉ đọc "
         "các cột đó. Parquet lưu kèm thống kê min/max để bỏ qua khối không cần. Khi ghi bằng `partitionBy(\"date\")`, mỗi giá trị ngày thành một "
         "thư mục `date=YYYY-MM-DD`; truy vấn lọc theo ngày chỉ mở đúng thư mục đó (partition pruning). Đồ án so sánh Parquet với CSV và ORC "
         "và các kiểu nén snappy, gzip, zstd bằng số đo (mục 3.3).")
    muc("2.3. Apache Kafka và Spark Structured Streaming")
    doan("Kafka là hệ thống nhật ký phân tán: producer ghi bản ghi vào topic, mỗi topic chia thành partition, mỗi bản ghi có offset tăng dần. "
         "Consumer đọc theo offset nên đọc lại được từ đầu, và nhiều consumer đọc độc lập. Đồ án dùng Kafka 4.1.2 chế độ KRaft (không cần "
         "ZooKeeper), topic `co_vetinh_s5p` có 3 partition cho dữ liệu vào và topic `co_vetinh_canh_bao` cho cảnh báo ra.")
    doan("Spark Structured Streaming coi luồng dữ liệu là một bảng được nối thêm dòng liên tục và xử lý theo micro-batch: cứ mỗi chu kỳ "
         "trigger (ví dụ 5 giây), Spark lấy các bản ghi mới từ Kafka thành một DataFrame và chạy cùng logic như batch. Hàm `foreachBatch` cho "
         "phép trong mỗi micro-batch vừa gộp, so ngưỡng, vừa ghi kết quả ra nhiều nơi (HDFS, Kafka, file cho app). Checkpoint trên HDFS ghi "
         "lại offset đã xử lý để chạy tiếp khi khởi động lại.")
    muc("2.4. Phương pháp phân tích và học máy")
    gach("**Hệ số tương quan Pearson** r đo mức liên hệ tuyến tính giữa hai biến, từ −1 đến 1. Đồ án tính r giữa độ lệch CO của ô–ngày "
         "(so với trung bình cùng ô cùng tháng) và log(1 + số điểm cháy trong 3 × 3 ô quanh), ở cùng ngày, trễ 1 và trễ 2 ngày.")
    gach("**K-Means** chia các điểm thành k cụm sao cho tổng khoảng cách tới tâm cụm nhỏ nhất. Chọn k bằng **chỉ số silhouette** (−1 đến 1, "
         "càng cao càng tách rời). Đối chứng bằng Bisecting K-Means (chia đôi dần).")
    gach("**Hồi quy**: Linear Regression (tuyến tính) và **Gradient-Boosted Trees (GBT)**, mô hình cộng dồn nhiều cây quyết định, mỗi cây "
         "sửa phần sai của các cây trước nên bắt được quan hệ phi tuyến và tương tác giữa đặc trưng. Đánh giá bằng RMSE, MAE và R². "
         "Mốc so sánh là \"khí hậu ô–tháng\": lấy trung bình CO của chính ô đó trong cùng tháng năm trước.")
    gach("**HistGradientBoosting** (scikit-learn) cùng họ với GBT nhưng chia giá trị mỗi đặc trưng thành tối đa 255 bậc trước khi dựng cây nên "
         "huấn luyện nhanh, và tự xử lý giá trị thiếu (ô bị mây che). Đồ án dùng nó cho phần dự báo cột CO.")
    gach("**Phát hiện bất thường bằng phân vị**: ngưỡng P95 tính riêng cho từng ô lưới và từng tháng trong năm. Một ô–ngày có CO vượt P95 của "
         "chính nó là bất thường; vì ngưỡng tính theo nơi và mùa, vùng có nền CO cao (Hà Nội mùa khô) không bị cảnh báo liên tục.")
    muc("2.5. Cờ chất lượng qa_value của sản phẩm CO")
    doan("Mỗi điểm ảnh CO đi kèm `qa_value` từ 0 đến 1, lưu dạng số nguyên 0–100 nhân hệ số 0,01. Tài liệu sản phẩm khuyên dùng điểm ảnh "
         "có qa > 0,5. Khi soi dữ liệu thật, nhóm thấy qa chỉ nhận đúng 4 giá trị 0; 0,4; 0,7; 1,0 (mục 4.5), nên ngưỡng 0,5 thực chất giữ hai mức "
         "0,7 và 1,0. Đồ án giữ cột qa trong bảng Parquet và chỉ lọc khi phân tích (QD-004), để có thể đo lại tỉ lệ dùng được và thử ngưỡng khác "
         "mà không phải tải lại dữ liệu.")


# ---------------------------------------------------------------- chương 3
def chuong_3():
    tieu_de_chuong("Thiết kế và triển khai hệ thống")
    muc("3.1. Kiến trúc tổng thể")
    doan("Hệ thống theo kiến trúc hai nhánh (Lambda): nhánh batch xử lý 2 năm lịch sử, nhánh streaming xử lý dữ liệu mới theo micro-batch, "
         "hai nhánh dùng chung lưới ô 0,1° và ngưỡng P95 nên kết quả so được với nhau. Toàn bộ chạy trong WSL Ubuntu 22.04 trên Windows 11.")
    hinh(HINH / "luong-tong-thuc-te.png", "Luồng dữ liệu của hệ thống đã triển khai, kèm số đo thật ở từng chặng")
    bang("Thành phần và công nghệ", ["Tầng", "Công nghệ", "Vai trò trong đồ án"], [
        ("Thu thập", "Python 3 (requests, h5py), NASA CMR, Harmony", "tìm, cắt và tải file S5P; tải FIRMS, Open-Meteo, GADM"),
        ("Lưu trữ", "Hadoop HDFS 3.3.6 (1 NameNode, 4 DataNode), Parquet zstd", "vùng raw và các bảng đã làm sạch, phân vùng theo ngày/tháng"),
        ("Tài nguyên", "YARN (ResourceManager, NodeManager 4.096 MB, 2 vCPU)", "cấp container cho Spark"),
        ("Xử lý batch", "Apache Spark 3.5.1 (PySpark), Spark SQL, MLlib", "chuyển NetCDF → Parquet, gộp ô–ngày, phân tích, học máy"),
        ("Xử lý luồng", "Kafka 4.1.2 (KRaft), Spark Structured Streaming", "nhận điểm ảnh mới, so ngưỡng, ghi cảnh báo"),
        ("Điều phối", "Bash: `bat.sh`, `tat.sh`, `chay_tat_ca.sh`, `demo_stream.sh`", "bật/tắt cụm, chạy cả pipeline một lệnh, kiểm số dòng"),
        ("Trực quan", "Matplotlib, Cartopy; Starlette + Uvicorn + PyArrow; JavaScript, Canvas, SVG", "hình báo cáo; dashboard 9 màn"),
        ("Số đo", "JSONL `metrics/so_do.jsonl` (QD-002)", "mọi số đo, một nguồn cho nhật ký, báo cáo, dashboard"),
    ], rong=[2.4, 6.4, 7.2], co=10.5, can_so=False)
    doan("Cấu trúc thư mục trên HDFS (sau giai đoạn lưu trữ): `/co_vetinh/raw` (dữ liệu thô, nhân bản 1), `/co_vetinh/s5p_co` (bảng điểm ảnh "
         "CO theo ngày), `/co_vetinh/firms`, `/co_vetinh/weather`, `/co_vetinh/cams_co`, `/co_vetinh/o_ngay` (bảng ô–ngày đã ghép), "
         "`/co_vetinh/output` (bảng tổng hợp, ngưỡng P95), `/co_vetinh/stream` (dữ liệu và cảnh báo của luồng), `/co_vetinh/he_thong` (jar Spark).")

    muc("3.2. Thu thập dữ liệu")
    doan("Script `pipeline/thu_thap/tai_s5p.py` hỏi NASA CMR danh sách quỹ đạo đi qua khung Việt Nam theo tháng, rồi gửi job tới NASA Harmony "
         "(dịch vụ `l2-subsetter`) để máy chủ NASA cắt sẵn phần trong khung và chỉ giữ khoảng 11 biến cần dùng. Một job xử lý cả tháng; "
         "quỹ đạo nào bị kẹt quá 4 phút thì huỷ job và lấy lẻ. Danh sách theo dõi từng file giúp chạy lại không tải trùng. Token Earthdata đọc "
         "từ file ngoài thư mục dự án, không in và không đưa vào mã nguồn.")
    doan("Trước khi tải hết, nhóm thử ba cách lấy cùng 3 quỹ đạo ngày 10–11/03/2024 (bảng 3.2). Cách B nhỏ hơn tải nguyên file khoảng 750 lần "
         "mà giữ nguyên số điểm ảnh, nên được chọn (QD-006).")
    bang("Thí nghiệm cách lấy dữ liệu S5P (trung bình 3 quỹ đạo)", ["Phương án", "MB/quỹ đạo", "Giây/quỹ đạo", "Điểm ảnh có giá trị"], [
        ("A. Harmony cắt khung, giữ mọi biến", "1,43", "33,7", "2.666 / 1.789 / 441"),
        ("**B. Harmony cắt khung + chỉ biến cần (chọn)**", "**0,30**", "22,3", "2.666 / 1.789 / 441"),
        ("C. Tải nguyên file toàn cầu", "226", "8,1", "2.666 / 1.789 / 441"),
    ], rong=[7.0, 2.6, 2.6, 3.8])
    hinh(HINH / "02-cat-s5p-dung-luong.png", "Dung lượng mỗi quỹ đạo theo cách lấy (trục log)", cao_toi_da=6.5)
    bang("Kết quả thu thập 01/2024–12/2025", ["Nguồn", "File", "Dung lượng", "Bản ghi", "Thời gian tải"], [
        ("S5P CO OFFL/RPRO (cách B)", "1.045 / 1.050", "488 MB", "7.987.247 điểm ảnh có giá trị", "4.612 s"),
        ("FIRMS (3 vệ tinh × 2 năm)", "6", "18,5 MB", "241.457 (2024: 138.739; 2025: 102.718)", "108 s"),
        ("Open-Meteo thời tiết 0,5°", "137", "113,1 MB", "2.403.528 (137 × 17.544 giờ)", "4.078 s"),
        ("Open-Meteo CAMS CO 1°", "42", "17,6 MB", "736.848", "259 s"),
        ("GADM ranh giới", "2", "324 KB", "1 quốc gia + 63 tỉnh", ""),
    ], rong=[4.4, 2.2, 2.2, 5.0, 2.2], co=10.5)
    doan("Năm quỹ đạo thiếu (1.045/1.050 = 99,5%) là quỹ đạo chỉ chạm mép khung, Harmony báo không có dữ liệu sau khi cắt, không phải lỗi tải. "
         "Collection S5P bản 2 có cả file OFFL và RPRO (bản xử lý lại); nhóm đếm theo số quỹ đạo để chắc không trùng. Lưới thời tiết chọn ô "
         "0,5° có ít nhất 20% đất liền (137 điểm thay vì 189) để vừa hạn mức 10.000 lượt gọi/ngày của Open-Meteo. Để đối chiếu, nhóm đếm độc "
         "lập số điểm ảnh có giá trị bằng h5py trên Windows: 7.987.247, khớp tuyệt đối với số dòng trên HDFS ở bước sau.")
    hinh(HINH / "02-s5p-du-quy-dao.png", "Số quỹ đạo theo NASA CMR và số file tải được theo tháng", cao_toi_da=5.5)
    hinh(HINH / "02-firms-so-diem-chay.png", "Số điểm cháy FIRMS theo năm và vệ tinh", cao_toi_da=7)

    muc("3.3. Lưu trữ trên HDFS")
    muc("3.3.1. Dựng cụm", 3)
    doan("Cụm dùng lại Hadoop 3.3.6, PySpark 3.5.1 và Kafka có sẵn trong WSL (QD-001). Script `pipeline/infra/bat.sh` bật lần lượt NameNode, "
         "SecondaryNameNode, 4 DataNode, ResourceManager, NodeManager và chờ HDFS ra khỏi safe mode (đo được 45–55 giây). Đo RAM lúc job "
         "YARN chạy cho thấy WSL chỉ còn 986 MB vì mỗi tiến trình Java lấy heap mặc định theo 1/4 RAM; nhóm giới hạn heap từng daemon "
         "(NameNode 512 MB, DataNode 256 MB, ResourceManager 512 MB, NodeManager 384 MB) và WSL còn 2.590 MB (QD-007). Jar Spark được đặt sẵn "
         "trên HDFS (`spark.yarn.archive`) để mỗi lần nộp job không phải nén và tải lại 323 MB, bớt 8 giây (25%) mỗi job.")
    hinh(MC / "cmd-01-kiem-tra-cum.png", "Kiểm tra cụm khi demo streaming đang chạy: 13 tiến trình Java, 4 DataNode sống, YARN chạy 3 container "
         "(chụp ngày 17/12/2026)", cao_toi_da=8)
    hinh(MC / "hdfs-datanode.png", "Giao diện NameNode: 4 DataNode đang hoạt động (In service)", cao_toi_da=9)
    muc("3.3.2. Chuyển NetCDF sang Parquet", 3)
    doan("Dữ liệu thô được đưa lên vùng `/co_vetinh/raw`. Job Spark `chuyen_s5p_parquet.py` đọc file .nc bằng nguồn `binaryFile`, mỗi task "
         "mở file trong bộ nhớ bằng h5py (qua `mapInPandas`), lấy điểm ảnh trong khung có giá trị CO, rồi ghi Parquet phân vùng theo ngày. "
         "Giá trị fill và điểm ngoài khung bị bỏ; cột qa được giữ (QD-004).")
    ma_nguon('''tho = spark.read.format("binaryFile").load("hdfs:///co_vetinh/raw/s5p/*/*.nc")
bang = tho.select("path", "content").mapInPandas(chuyen, SCHEMA)   # mỗi task đọc .nc bằng h5py
(bang.repartition("date").write.mode("overwrite").partitionBy("date")
     .option("compression", "zstd").parquet("hdfs:///co_vetinh/s5p_co"))''',
             "Trích pipeline/jobs/chuyen_s5p_parquet.py: Spark đọc NetCDF từ HDFS và ghi Parquet theo ngày")
    bang("Chuyển NetCDF → Parquet: Python một tiến trình (A) so với Spark (B)", ["Dữ liệu", "A. Python 1 tiến trình", "B. Spark local[4]",
                                                                             "B. Spark YARN (2 executor)"], [
        ("01/2024 (42 file, 375.547 dòng)", "14,5 s", "11,3 s", "18,0 s"),
        ("2024 (521 file, 4.055.479 dòng)", "", "", "70,4 s"),
        ("2 năm (1.045 file, 7.987.247 dòng)", "217,5 s", "", "152,6 s"),
    ], rong=[5.6, 3.6, 3.0, 3.8])
    doan("Với một tháng, Python một tiến trình nhanh hơn vì Spark tốn thời gian khởi động YARN. Với 2 năm, Spark nhanh hơn 1,4 lần: phần thua "
         "của Python chủ yếu là bước `hdfs dfs -put` 729 thư mục nhỏ (183 s). Bảng `s5p_co` có **7.987.247 dòng**, đúng bằng số điểm ảnh đếm độc lập "
         "ở bước thu thập (lệch 0). FIRMS khớp tổng 6 file CSV; thời tiết đúng 137 × 17.544 giờ.")
    muc("3.3.3. Chọn định dạng, phân vùng và hệ số nhân bản", 3)
    doan("Nhóm ghi cùng bảng CO năm 2024 (4.055.479 dòng) bằng 7 cách rồi đo dung lượng, thời gian ghi và ba truy vấn: q1 đếm dòng theo tháng, "
         "q2 CO trung bình theo tháng (2 cột), q3 lọc một ngày. Mỗi truy vấn chạy 3 lần sau một lần chạy làm nóng.")
    bang("So sánh định dạng lưu (năm 2024, 4.055.479 dòng, Spark trên YARN)", ["Định dạng", "MB", "B/dòng", "Ghi (s)", "q1 (s)", "q2 (s)", "q3 (s)"], [
        ("CSV", "480,1", "124", "9,6", "2,92", "5,44", "3,04"),
        ("CSV gzip", "126,5", "33", "16,2", "3,36", "5,91", "3,52"),
        ("Parquet snappy", "110,7", "29", "4,0", "0,15", "0,57", "0,25"),
        ("Parquet gzip", "90,6", "23", "4,9", "0,15", "0,57", "0,25"),
        ("**Parquet zstd (chọn)**", "**92,1**", "24", "**3,3**", "**0,11**", "**0,55**", "**0,17**"),
        ("ORC snappy", "107,5", "28", "2,9", "0,17", "0,68", "0,21"),
        ("ORC zstd", "90,8", "23", "3,5", "0,21", "0,64", "0,26"),
    ], rong=[4.2, 1.8, 1.8, 1.8, 1.8, 1.8, 1.8])
    hinh(HINH / "03-dinh-dang-dung-luong.png", "Dung lượng bảng CO 2024 theo 7 định dạng", cao_toi_da=7.5)
    hinh(HINH / "03-dinh-dang-truy-van.png", "Thời gian ba truy vấn theo định dạng", cao_toi_da=6)
    doan("Parquet zstd nhỏ hơn CSV **5,2 lần** (480,1 → 92,1 MB), nhỏ hơn cả CSV nén gzip, và truy vấn 2 cột (q2) nhanh hơn CSV gzip 10,7 lần "
         "nhờ chỉ đọc các cột cần. Nén zstd không làm chậm khi ghi (3,3 s, nhanh nhất nhóm Parquet). Nhóm chọn Parquet zstd cho mọi bảng đã làm "
         "sạch (QD-008).")
    bang("So sánh cách phân vùng bảng s5p_co (2 năm, 7.987.247 dòng)", ["Cách", "Số file", "MB", "Ghi (s)", "Quét toàn bộ (s)",
                                                                       "Lọc 1 ngày (s)", "Lọc 1 tháng (s)"], [
        ("theo ngày (chọn)", "729", "180,2", "106,1", "2,47", "0,22", "0,21"),
        ("theo tháng", "24", "195,9", "22,9", "0,58", "0,31", "0,21"),
        ("không phân vùng", "8", "208,1", "19,9", "0,60", "0,27", "0,34"),
    ], rong=[3.4, 1.7, 1.7, 1.7, 2.7, 2.4, 2.4])
    doan("Phân vùng theo ngày quét toàn bộ chậm hơn theo tháng 4,3 lần vì có 729 file nhỏ (khoảng 0,25 MB/file), nhưng lọc một ngày nhanh nhất "
         "(0,22 s) và quét cả 2 năm vẫn chỉ 2,47 s. Nhóm giữ theo ngày cho `s5p_co` đúng như đề xuất, còn các bảng dẫn xuất (`weather`, `cams_co`, "
         "`o_ngay`) phân vùng theo tháng.")
    bang("Thí nghiệm hệ số nhân bản (bảng 2024 Parquet snappy 110,7 MB)", ["Hệ số", "MB trên đĩa", "Chép (s)", "Tắt DataNode dn2 rồi đọc"], [
        ("1", "110,7", "3,7", "lỗi Could not obtain block"),
        ("2", "221,5", "2,5", "vẫn đọc được"),
        ("3", "332,2", "2,8", ""),
    ], rong=[2.0, 3.2, 2.4, 6.4])
    doan("Hệ số 2 đủ để đọc được khi mất một DataNode, nên bảng sạch dùng nhân bản 2; vùng raw và thư mục thí nghiệm giữ 1 vì tải lại được.")
    hinh(MC / "cmd-02-hdfs-co-vetinh.png", "Dung lượng các thư mục trên HDFS (cột 1: một bản, cột 2: tính cả nhân bản) và các phân vùng "
         "ngày của s5p_co", cao_toi_da=6)
    hinh(HINH / "03-tho-va-parquet.png", "Dung lượng dữ liệu thô so với Parquet zstd theo nguồn", cao_toi_da=7)

    muc("3.4. Xử lý batch bằng Spark")
    doan("Job `pipeline/jobs/xu_ly_o_ngay.py` làm đúng nguyên tắc đã nêu trong đề xuất: gộp các nguồn về chung lưới ô và khung giờ rồi mới ghép. "
         "Các bước:")
    so_thu_tu(1, "CO: lọc qa > 0,5, gán ô 0,1° bằng phép chia lấy phần nguyên, gộp theo ô–ngày: trung bình, trung vị, độ lệch chuẩn, số điểm ảnh, "
              "gió ECMWF trung bình.")
    so_thu_tu(2, "Điểm cháy: gán cùng ô, gộp theo ngày giờ Việt Nam (số lần phát hiện, tổng FRP), rồi cộng số điểm cháy trong 3 × 3 ô quanh "
              "(khoảng 33 km) bằng cách nhân mỗi ô ra 9 ô lân cận.")
    so_thu_tu(3, "Thời tiết: ô 0,1° nằm trọn trong một ô 0,5° (lưới dựng cùng gốc), nên ghép bằng khoá bằng nhau, không cần nội suy; lấy giá trị "
              "lúc 06:00 UTC (13:00 giờ Việt Nam, gần giờ vệ tinh bay qua) và tổng mưa trong ngày.")
    so_thu_tu(4, "Ghép ba nguồn thành bảng `o_ngay` (phân vùng theo tháng), kèm bảng ô lưới `o_luoi` cho biết ô thuộc tỉnh, vùng nào và tỉ lệ "
              "đất liền Việt Nam (dựng từ GADM).")
    so_thu_tu(5, "Spark SQL tổng hợp CO theo vùng × tháng, độ phủ theo ngày, tỉ lệ điểm ảnh bị loại theo tháng; ghi `/co_vetinh/output/`.")
    ma_nguon('''def gan_o(df, buoc, cot_lat="lat", cot_lon="lon"):
    return (df.withColumn("o_lat", F.floor((F.col(cot_lat) - LAT0) / buoc).cast("int"))
              .withColumn("o_lon", F.floor((F.col(cot_lon) - LON0) / buoc).cast("int")))

co_o = (gan_o(s5p.where(F.col("qa") > 0.5), 0.1).withColumnRenamed("date", "ngay")
        .groupBy("ngay", "o_lat", "o_lon")
        .agg(F.avg("co").alias("co_tb"), F.percentile_approx("co", 0.5).alias("co_trung_vi"),
             F.stddev("co").alias("co_do_lech"), F.count(F.lit(1)).alias("so_diem_anh"), ...))
lech = F.array(*[F.lit(d) for d in (-1, 0, 1)])          # điểm cháy trong 3 x 3 ô quanh
chay_3x3 = (chay.withColumn("di", F.explode(lech)).withColumn("dj", F.explode(lech))
            .groupBy("ngay", (F.col("o_lat") + F.col("di")).alias("o_lat"),
                     (F.col("o_lon") + F.col("dj")).alias("o_lon"))
            .agg(F.sum("so_diem_chay").alias("so_diem_chay_3x3"), F.sum("tong_frp").alias("frp_3x3")))''',
             "Trích pipeline/jobs/xu_ly_o_ngay.py: gán ô lưới, gộp ô–ngày và đếm điểm cháy 3 × 3 ô")
    bang("Kiểm tra bảo toàn số liệu khi tạo o_ngay", ["Kiểm tra", "Giá trị", "Khớp"], [
        ("Dòng s5p_co (mọi điểm có giá trị CO)", "7.987.247", ""),
        ("Sau lọc qa > 0,5", "6.518.835 (81,6%)", ""),
        ("Tổng so_diem_anh trong o_ngay", "6.518.835", "bằng số sau lọc"),
        ("Số ô–ngày", "3.297.596 (729 ngày, 4.523 ô/ngày, 1,98 điểm ảnh/ô)", ""),
        ("Điểm cháy FIRMS trong khung", "241.457", ""),
        ("Điểm cháy rơi vào ô–ngày có CO", "162.259 (67,2%)", "bằng phép đếm độc lập"),
    ], rong=[6.2, 6.6, 3.2], can_so=False)
    doan("32,8% điểm cháy rơi vào ô–ngày bị mây che nên không có CO; các bước phân tích sau lấy điểm cháy từ bảng `firms` đầy đủ nên không mất "
         "dữ liệu. Job tạo `o_ngay` cho 2 năm chạy 57–89 giây trên YARN (133 giây nếu tính cả các bảng tổng hợp).")
    hinh(MC / "yarn-ung-dung.png", "Giao diện YARN: danh sách ứng dụng Spark đã chạy trên cụm (job batch FINISHED, consumer streaming RUNNING)",
         cao_toi_da=9)

    muc("3.5. Luồng gần thực với Kafka và Structured Streaming")
    doan("Nhánh streaming gồm ba phần, bật và tắt bằng một lệnh `pipeline/infra/demo_stream.sh bat_that|bat|tat` "
         "(`bat_that`: dữ liệu thật; `bat`: phát lại 03/2025):")
    gach("**Producer dữ liệu thật** (`pipeline/stream/producer_nrt.py`) cứ 10 phút hỏi NASA CMR tìm file Sentinel-5P L2 CO bản NRT giao khung "
         "Việt Nam, tải file mới bằng token Earthdata (Harmony chưa cắt được bản NRT nên tải nguyên file 15–35 MB, cắt khung khi đọc), mỗi điểm ảnh "
         "trong khung là một bản ghi JSON `{t, qd, lat, lon, co, qa, u, v, gui, nguon, gr, t_cmr, t_ph}` gửi vào topic `co_vetinh_s5p` "
         "(3 partition). `t_cmr` là lúc file có trên NASA, `t_ph` là lúc producer thấy file, `gui` là lúc gửi, để tách độ trễ của NASA và của hệ "
         "thống. Lúc bật, producer nạp bù các lượt bay 3 ngày gần nhất nên lúc nào cũng có dữ liệu thật để xem; nó nhớ file đã gửi để không gửi "
         "trùng, và tải điểm cháy FIRMS 24 giờ (file công khai) mỗi 30 phút.")
    gach("**Producer phát lại** (`pipeline/stream/producer_phat_lai.py`) gửi lại file tháng 03/2025 đã tải với nhịp đặt trước (1.000–14.941 "
         "bản ghi/giây), cùng schema, `nguon` = `phat_lai`. Hai chế độ dùng chung topic nên mỗi lúc chỉ chạy một.")
    gach("**Consumer** (`pipeline/stream/consumer_canh_bao.py`) là ứng dụng Spark Structured Streaming chạy trên YARN (2 executor). Mỗi "
         "micro-batch: lọc qa > 0,5, gán ô 0,1°, gộp theo quỹ đạo × ô, ghép ngưỡng P95 ô–tháng (bảng ~135 nghìn dòng, broadcast), giữ ô có ít nhất "
         "50% đất liền Việt Nam, ghi cảnh báo ra HDFS `/co_vetinh/stream/canh_bao`, topic `co_vetinh_canh_bao` và file cho dashboard.")
    gach("**Số đo**: mỗi micro-batch ghi số bản ghi, thời gian xử lý, độ trễ trung bình và P95 (từ lúc producer gửi tới lúc ghi xong cảnh báo); "
         "với dữ liệu thật ghi thêm trễ NASA (chụp → có trên NASA) và trễ hệ thống (có trên NASA → cảnh báo).")
    gach("**Bản đồ lượt bay**: với dữ liệu thật, consumer ghi thêm mọi ô quỹ đạo × ô (tổng CO, số điểm ảnh, ngưỡng) để dashboard vẽ cột CO của "
         "lượt bay gần nhất so với ngưỡng. Gom ngay trong consumer thay vì thêm một job Spark định kỳ, vì máy demo chỉ đủ RAM cho một ứng dụng "
         "streaming; ghi tổng và số điểm nên cộng dồn đúng khi một lượt bay rơi vào hai micro-batch.")
    doan("Vệ tinh qua Việt Nam mỗi ngày một lượt, chụp khoảng 12:45–14:30 giờ Việt Nam, nên dữ liệu thật thưa: 1–2 file mỗi ngày. Chế độ phát lại "
         "(QD-009) bù chỗ thưa này: luồng dày, lặp lại được, có đáp án batch để kiểm chéo. Phần sau Kafka giống hệt nhau ở hai chế độ.")
    ma_nguon('''def xu_ly(batch, batch_id):                      # chạy cho mỗi micro-batch
    d = batch.select(F.from_json(F.col("value").cast("string"), SCHEMA).alias("r")).select("r.*")
    o = (d.where("qa > 0.5")
         .withColumn("o_lat", F.floor((F.col("lat") - 8.2) / 0.1).cast("int"))
         .withColumn("o_lon", F.floor((F.col("lon") - 102.1) / 0.1).cast("int"))
         .groupBy("qd", "o_lat", "o_lon", "thang_trong_nam").agg(F.avg("co").alias("co_tb"), ...))
    vuot = o.join(nguong, ["o_lat", "o_lon", "thang_trong_nam"]).where(F.col("co_tb") > F.col("nguong"))
    cb = vuot.where("trong_vn")                    # chỉ ô có >= 50% đất liền Việt Nam
    cb.write.mode("append").parquet(f"{HDFS}/stream/canh_bao")   # + topic co_vetinh_canh_bao, file cho app

nguon = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", "localhost:9092")
         .option("subscribe", "co_vetinh_s5p").load())
q = (nguon.writeStream.foreachBatch(xu_ly).trigger(processingTime="5 seconds")
     .option("checkpointLocation", f"{HDFS}/stream/_checkpoint/...").start())''',
             "Trích rút gọn pipeline/stream/consumer_canh_bao.py")
    hinh(MC / "cmd-03-kafka-demo.png", "Topic co_vetinh_s5p có 3 partition; producer và consumer đang chạy, số cảnh báo đã ghi", cao_toi_da=5)
    hinh(MC / "spark-streaming-chi-tiet.png", "Spark UI của truy vấn streaming khi phát lại: tốc độ vào khoảng 1.000 bản ghi/giây, tốc độ xử lý "
         "và thời gian từng micro-batch", cao_toi_da=12)

    muc("3.6. Dashboard trực quan")
    doan("Dashboard (`app/`) dùng Starlette và Uvicorn phục vụ API và giao diện tĩnh trên cổng 8765; PyArrow đọc các bảng Parquet mà Spark đã "
         "xuất ra `data/app/` (28 mục, chỉ đọc cột cần). Giao diện viết bằng JavaScript thuần, bản đồ lưới vẽ bằng Canvas, biểu đồ bằng SVG, "
         "chạy không cần Internet (QD-app-01). Có 9 màn: Tổng quan, Bản đồ CO, TP.HCM và xu hướng, CO và điểm cháy, Phân tích và ML, Gần thời gian "
         "thực, Dự báo (mục 4.3.4), Hệ thống Big Data (mọi số đo trong `metrics/`), Nhật ký. Màn Gần thời gian thực có nút chọn **Dữ liệu thật / Phát lại**: chế độ thật hiện "
         "giờ chụp của lượt bay gần nhất, bản đồ cột CO lượt bay đó so với ngưỡng, cảnh báo, điểm cháy 24 giờ, độ trễ NASA và hệ thống, giờ dự kiến "
         "của lượt kế tiếp; màn Bản đồ CO có thêm bước xem các ngày dữ liệu thật. Bản đồ có Hoàng Sa và Trường Sa. Kiểm tra bằng 15 test API và "
         "Playwright trên 9 màn (màn Gần thời gian thực ở cả hai chế độ), hai chủ đề sáng/tối, hai kích thước màn hình.")
    hinh(MC / "app-ban-do.png", "Màn Bản đồ CO: lưới 0,1° theo ngày, lớp điểm cháy FIRMS", cao_toi_da=10)
    hinh(MC / "app-du-lieu-that.png", "Màn Gần thời gian thực, chế độ dữ liệu thật (chụp 18/12/2026): lượt bay nhận trực tiếp 18/12 lúc 12:53, bản đồ cột CO, "
         "ô vượt P95 viền đỏ, điểm cháy FIRMS 24 giờ, độ trễ NASA và hệ thống, lượt kế tiếp dự kiến", cao_toi_da=12)
    hinh(MC / "app-streaming.png", "Màn Gần thời gian thực khi phát lại 03/2025: cảnh báo mới theo tỉnh, mức vượt P95, kiểm chéo với batch",
         cao_toi_da=12)
    hinh(MC / "app-phan-tich.png", "Màn Phân tích và ML: tương quan có trễ, phân cụm, hồi quy, ngưỡng P95", cao_toi_da=12)

    muc("3.7. Chạy lại toàn bộ và kiểm tra tự động")
    doan("Script `pipeline/chay_tat_ca.sh` chạy cả pipeline bằng một lệnh, từ dữ liệu thô tới bảng cho dashboard, thay cho Airflow đã dự kiến ở "
         "đề xuất (QD-010). Mỗi bước tự đo thời gian; bước cuối đếm lại số dòng 8 bảng và so với lần chạy chuẩn. Lần chạy lại toàn bộ ngày "
         "11/12/2026 (không tải lại) mất **28,2 phút**, cả 8 bảng khớp tuyệt đối.")
    bang("Thời gian từng bước khi chạy lại toàn bộ pipeline", ["Bước", "Giây", "Bước", "Giây"], [
        ("bật cụm", "54,4", "o_ngay + tổng hợp", "95,0"),
        ("đưa .nc lên HDFS (8 luồng)", "65,0", "nhân bản o_ngay", "77,7"),
        ("đưa CSV/JSON/ô lưới lên HDFS", "25,7", "phân tích GĐ05", "597,7"),
        ("chuyển s5p_co", "198,8", "xuất cho app", "88,0"),
        ("chuyển FIRMS / thời tiết / CAMS", "32,8 / 32,0 / 28,1", "đếm số dòng", "32,6"),
        ("nhân bản 2 (3 bảng)", "363,2", "**tổng**", "**1.694 (28,2 phút)**"),
    ], rong=[4.6, 3.0, 4.6, 3.8])
    hinh(MC / "cmd-04-kiem-so-dong.png", "Bước kiểm tra chạy lại ngày 17/12/2026: 8 bảng trên HDFS khớp lần chạy chuẩn, tổng 27.839.319 dòng",
         cao_toi_da=6)


# ---------------------------------------------------------------- chương 4
def chuong_4():
    tieu_de_chuong("Kết quả và đánh giá")
    muc("4.1. CO theo vùng và theo mùa")
    doan("Câu hỏi 1 được trả lời bằng bảng `o_ngay` trên các ô có ít nhất 50% đất liền Việt Nam. Cột CO mùa khô (tháng 1–4) cao hơn mùa mưa "
         "(tháng 6–10) ở mọi vùng, từ 1,44 đến 1,63 lần. Hai năm có cùng hình dạng: đỉnh tháng 3–4 ở miền Bắc, đáy tháng 7–9.")
    bang("Cột CO trung bình theo vùng và mùa (mol/m²)", ["Vùng", "Mùa khô (T1–T4)", "Mùa mưa (T6–T10)", "Khô / mưa", "Tháng cao nhất",
                                                    "Điểm cháy trong ô–ngày có CO"], [
        ("Cả nước", "0,0430", "0,0288", "1,49", "04/2024: 0,0491", "154.938"),
        ("Tây Bắc", "0,0488", "0,0304", "1,61", "04/2024: 0,0623", "27.874"),
        ("Hà Nội", "0,0580", "0,0355", "1,63", "04/2024: 0,0700", "286"),
        ("TP.HCM", "0,0404", "0,0273", "1,48", "01/2024: 0,0452", "592"),
        ("ĐBSCL", "0,0379", "0,0263", "1,44", "01/2024: 0,0404", "27.536"),
    ], rong=[2.4, 2.6, 2.6, 1.8, 3.2, 3.4], co=10.5)
    hinh(HINH / "04-ban-do-co-mua.png", "Bản đồ cột CO trung bình mùa khô và mùa mưa trên lưới 0,1° (có quần đảo Hoàng Sa, Trường Sa)",
         cao_toi_da=11)
    hinh(HINH / "04-co-vung-thang.png", "Cột CO theo tháng và vùng, 01/2024–12/2025", cao_toi_da=7)
    hinh(HINH / "04-chay-vung-thang.png", "Số điểm cháy theo tháng và vùng", cao_toi_da=7)
    doan("Hà Nội cao nhất cả hai mùa, tức CO ở đây không chỉ do mùa đốt mà còn do nguồn đô thị và vị trí lòng chảo đồng bằng Bắc Bộ. "
         "Điểm cháy có hai đỉnh rõ: tháng 3–4/2024 (khoảng 23.000 lần phát hiện) và 3/2025 (khoảng 20.000); ĐBSCL lên sớm (tháng 3), Tây Bắc "
         "muộn hơn (tháng 4); Hà Nội và TP.HCM gần như không có.")

    muc("4.2. Tương quan giữa CO và điểm cháy")
    doan("Câu hỏi 2: nhóm tính tương quan Pearson giữa độ lệch CO (so với trung bình cùng ô cùng tháng, để bỏ ảnh hưởng mùa) và "
         "log(1 + số điểm cháy 3 × 3 ô), ở cùng ngày và trễ 1–2 ngày.")
    bang("Tương quan Pearson giữa độ lệch CO và điểm cháy 3 × 3 ô", ["Vùng, mùa", "Cùng ngày", "Trễ 1 ngày", "Trễ 2 ngày", "n ô–ngày"], [
        ("Cả nước, cả năm", "0,071", "0,093", "0,099", "896.628"),
        ("Cả nước, mùa khô", "0,083", "0,125", "0,130", "321.798"),
        ("Cả nước, mùa mưa", "0,019", "0,013", "0,020", "350.722"),
        ("Tây Bắc, mùa khô", "0,112", "0,196", "**0,219**", "48.076"),
        ("Hà Nội, mùa khô", "0,143", "0,149", "0,184", "2.006"),
        ("TP.HCM, mùa khô", "0,045", "0,093", "0,082", "2.682"),
        ("ĐBSCL, mùa khô", "0,057", "0,063", "0,058", "47.487"),
    ], rong=[4.6, 2.6, 2.6, 2.6, 3.0])
    hinh(HINH / "05-tuong-quan.png", "Tương quan theo vùng, mùa và độ trễ", cao_toi_da=12)
    doan("Tương quan dương nhưng yếu (0,07–0,22), rõ nhất ở Tây Bắc mùa khô và mạnh hơn khi trễ 2 ngày: khói cần 1–2 ngày tích tụ và lan ra "
         "trước khi cột CO ở ô 0,1° tăng rõ. Mùa mưa gần như không có tương quan. Hệ số nhỏ là hợp lý vì CO còn do giao thông, công nghiệp và do "
         "gió mang khói từ xa (kể cả từ Lào, Myanmar) mà điểm cháy tại chỗ không thể hiện. Lưu ý: nếu tính trên chuỗi trung bình cả nước theo ngày "
         "thì r cùng ngày lên tới 0,691, nhưng con số đó phần lớn do cả CO lẫn điểm cháy cùng theo mùa; kết quả chính là số trên ô–ngày đã trừ nền "
         "tháng.")

    muc("4.3. Phân cụm, hồi quy, ngưỡng cảnh báo và dự báo")
    muc("4.3.1. K-Means phân cụm ô lưới", 3)
    doan("Mỗi ô chạm đất liền (3.226 ô) được mô tả bằng 13 đặc trưng chuẩn hoá: 12 giá trị CO trung bình theo tháng và mật độ điểm cháy. "
         "Silhouette cao nhất ở **k = 2 (0,717)**, Bisecting K-Means ở k = 2 cũng 0,717; từ k = 3 trở đi giảm còn 0,36–0,59.")
    hinh(HINH / "05-silhouette.png", "Silhouette theo số cụm k", cao_toi_da=6.5)
    bang("Hai cụm K-Means", ["Cụm", "Số ô", "CO T3 / T4", "CO T7 / T8", "Điểm cháy/năm/ô", "Vị trí"], [
        ("0", "1.850", "0,042 / 0,040", "0,025 / 0,026", "43,5", "Tây Nguyên, Nam Trung Bộ, Nam Bộ, một phần vùng cao Tây Bắc"),
        ("1", "1.376", "0,059 / 0,058", "0,029 / 0,031", "29,1", "đồng bằng, trung du Bắc Bộ và Bắc Trung Bộ"),
    ], rong=[1.2, 1.6, 2.6, 2.6, 2.4, 5.6], co=10.5)
    hinh(HINH / "05-ban-do-cum.png", "Bản đồ hai cụm K-Means (có quần đảo Hoàng Sa, Trường Sa)", cao_toi_da=11)
    doan("Dữ liệu chia Bắc–Nam rất rõ ở khoảng vĩ tuyến 16: cụm phía Bắc lên đỉnh 0,059 mol/m² tháng 3, cao hơn cụm phía Nam khoảng 40%; "
         "tháng 7–8 hai cụm gần nhau. Kỳ vọng ban đầu là tách được 3 nhóm (núi phía Bắc, đồng bằng Bắc Bộ, phía Nam), nhưng muốn tách nhỏ hơn "
         "phải chấp nhận silhouette thấp hơn.")
    muc("4.3.2. Hồi quy ước lượng CO ô–ngày", 3)
    doan("Huấn luyện trên năm 2024 (mẫu 30%, 144.764 ô–ngày), kiểm tra trên cả năm 2025 (472.969 ô–ngày); chia theo thời gian để tránh ngày kề "
         "nhau rơi vào cả hai tập. Đặc trưng: điểm cháy (ô, 3 × 3, trễ 1–2 ngày), FRP, gió ECMWF, thời tiết, sin/cos tháng, toạ độ và khí hậu ô–tháng.")
    bang("Kết quả hồi quy trên tập kiểm tra năm 2025", ["Mô hình", "RMSE (mol/m²)", "MAE", "R²", "Huấn luyện (s)"], [
        ("Khí hậu ô–tháng 2024 (mốc)", "0,00709", "0,00535", "0,500", "0"),
        ("Linear Regression", "0,00708", "0,00536", "0,502", "2,2"),
        ("**GBT (40 cây, sâu 6)**", "**0,00700**", "**0,00530**", "**0,512**", "262,7"),
    ], rong=[5.2, 3.0, 2.4, 2.0, 3.4])
    hinh(HINH / "05-hoi-quy-rmse.png", "RMSE của ba mô hình", cao_toi_da=6)
    hinh(HINH / "05-dac-trung.png", "Độ quan trọng đặc trưng của GBT", cao_toi_da=8)
    doan("GBT chỉ giảm RMSE **1,3%** so với mốc khí hậu ô–tháng, thấp hơn nhiều so với kỳ vọng 10%. Độ quan trọng đặc trưng cho thấy khí hậu "
         "ô–tháng chiếm 0,57, mọi đặc trưng khác dưới 0,05 và các đặc trưng điểm cháy nằm cuối (dưới 0,015). Nghĩa là vị trí và mùa giải thích "
         "khoảng một nửa biến động CO, phần còn lại không nằm trong dữ liệu tại chỗ. Giả thuyết (chưa kiểm chứng): khí tượng quy mô lớn và khói "
         "vận chuyển xa. Nhóm trình bày kết quả này đúng như đo được, coi đây là một phát hiện.")
    muc("4.3.3. Ngưỡng P95 ô–tháng", 3)
    doan("Ngưỡng P95 tính cho 134.973 ô–tháng (ô–tháng dưới 10 quan sát dùng ngưỡng của vùng–tháng), lưu ở `/co_vetinh/output/nguong_p95` và "
         "dùng chung cho nhánh streaming. Trên ô đất liền, 29.489 ô–ngày vượt ngưỡng (3,3%); trong đó 48,1% có điểm cháy gần (3 × 3 ô, 0–2 ngày "
         "trước), so với 43,1% ở ô–ngày bình thường. Có cháy gần chỉ làm khả năng vượt ngưỡng tăng nhẹ (1,12 lần), vì điểm cháy 3 × 3 ô trong 3 "
         "ngày đã phủ gần nửa số ô–ngày mùa khô.")
    hinh(HINH / "05-nguong-chay.png", "Tỉ lệ có điểm cháy gần ở ô–ngày vượt P95 và ô–ngày bình thường", cao_toi_da=6.5)
    muc("4.3.4. Dự báo cột CO và chọn tầm dự báo", 3)
    doan("Hồi quy ở mục 4.3.2 dùng thời tiết của chính ngày cần ước lượng nên chưa dự báo được. Nhóm làm thêm (QD-012, nhật ký 10) bài toán dự báo: "
         "cột CO trung bình ô–ngày của ngày D+h, đánh giá h = 1…7, trên 2.787 ô có ít nhất 50% là đất liền Việt Nam, chỉ dùng thứ đã biết vào ngày D: CO đo gần "
         "nhất của ô trong 3 ngày (kèm số ngày đã cũ), độ lệch so với khí hậu ô–tháng, độ lệch trung bình 3 × 3 ô, vùng ~1° và cả nước, điểm cháy ngày D "
         "(ô, 3 × 3, vùng ~1°, cả nước), khí hậu ô–tháng của ngày D+h, mùa, toạ độ và thời tiết ngày D+h. Mỗi tầm một mô hình HistGradientBoosting "
         "(scikit-learn) học độ lệch so với khí hậu; dữ liệu vào là bản xuất của bảng `o_ngay` và `firms` trên HDFS. Train: ngày đích 2024; test: ngày đích "
         "cả năm 2025.")
    bang("RMSE dự báo trên test 2025 theo tầm (mol/m², 443.412 ô–ngày mỗi tầm)", ["Phương án", "Ngày mai", "+2 ngày", "+3 ngày"], [
        ("Khí hậu ô–tháng (mốc)", "0,00708", "0,00708", "0,00708"),
        ("Giữ CO đo gần nhất (mốc)", "0,00588", "0,00638", "0,00674"),
        ("Khí hậu + k × độ lệch hôm nay (mốc; k = 0,52 / 0,38 / 0,27)", "0,00568", "0,00612", "0,00638"),
        ("Mô hình, bỏ thời tiết D+h", "0,00500", "0,00591", "0,00647"),
        ("**Mô hình**", "**0,00492**", "**0,00585**", "**0,00624**"),
        ("Hơn mốc tốt nhất", "13,4%", "4,4%", "2,2%"),
        ("R² mô hình", "0,759", "0,659", "0,613"),
    ], rong=[7.6, 2.8, 2.8, 2.8], co=10.5)
    hinh(HINH / "10-rmse-theo-tam.png", "RMSE dự báo trên test 2025 theo tầm: ba mốc và mô hình (hgb), có và không có thời tiết", cao_toi_da=7)
    doan("Dự báo bao nhiêu ngày được chọn bằng tiêu chí đặt trước khi chạy (nhật ký 10 mục a2, QD-012). Một tầm h đạt khi (1) ACC, tức hệ số tương "
         "quan giữa độ lệch dự báo và độ lệch thật so với khí hậu ô–tháng, từ 0,6 trở lên: đây là mốc ECMWF dùng lâu năm để đo tầm dự báo còn kỹ năng "
         "(tầm mà ACC địa thế vị 500 hPa rơi xuống 60%); nhóm mượn quy ước này cho cột CO; và (2) cận dưới khoảng tin cậy 95% của skill score "
         "SS = 1 − MSE mô hình / MSE mốc tốt nhất lớn hơn 0, khoảng tin cậy lấy bằng bootstrap 2.000 lần theo ngày đích (lấy mẫu lại cả ngày vì các ô "
         "cùng ngày tương quan với nhau). Tầm dự báo N là h lớn nhất mà mọi tầm ngắn hơn đều đạt.")
    bang("Chọn tầm dự báo trên test 2025 (365 ngày đích, CI 95% bootstrap theo ngày)", ["Tầm", "ACC mô hình", "ACC giữ CO gần nhất", "SS so với mốc tốt nhất", "Đạt?"], [
        ("Ngày mai", "**0,653** (0,613–0,691)", "0,533", "**0,250** (0,205–0,290)", "**đạt**"),
        ("+2 ngày", "0,502 (0,450–0,548)", "0,445", "0,086 (0,032–0,141)", "ACC < 0,6"),
        ("+3 ngày", "0,430 (0,373–0,485)", "0,389", "0,044 (−0,010–0,095)", "không"),
        ("+4 ngày", "0,364 (0,299–0,425)", "0,356", "−0,014 (−0,079–0,045)", "không"),
        ("+5 ngày", "0,165", "0,331", "−0,245 (−0,341 đến −0,151)", "không"),
        ("+7 ngày", "0,049", "0,282", "−0,306 (−0,411 đến −0,220)", "không"),
    ], rong=[2.6, 3.8, 2.8, 4.2, 2.4], co=10.5)
    hinh(HINH / "10-tam-du-bao.png", "Căn cứ chọn tầm: ACC theo tầm với vạch 0,6 (trái) và skill score kèm CI 95% (phải); nền xanh là tầm đạt", cao_toi_da=6.5)
    doan("Kết quả N = 1: chỉ ngày mai đạt cả hai tiêu chí. Ở +2 ngày mô hình vẫn hơn mốc (cận dưới SS 0,032) nhưng ACC chỉ 0,50; từ +3 ngày khoảng tin "
         "cậy của SS chạm 0 và từ +5 ngày mô hình thua cả khí hậu. Lý do nằm ở dữ liệu: độ lệch CO của một ô tắt nhanh, tự tương quan còn 0,644 sau 1 ngày, "
         "0,567 sau 2 ngày, 0,487 sau 3 ngày và 0,326 sau 7 ngày. Hệ thống vì vậy chỉ dự báo ngày mai; mô hình và dashboard đọc tầm từ kết quả này, "
         "không đặt tay. Nếu tính ACC trên các ô của từng ngày rồi lấy trung bình thì số thấp hơn (0,41 ở ngày mai), nên khi trích phải nói rõ cách tính.")
    doan("Ở ngày mai mô hình hơn mốc tốt nhất rõ, các tầm xa hơn phần hơn giảm nhanh. Ba điểm cần nói rõ. Thứ nhất, lúc "
         "huấn luyện và test, thời tiết ngày D+h là số đo ERA5, lúc chạy thật là dự báo Open-Meteo; bỏ hẳn thời tiết thì RMSE ngày mai chỉ tăng 1,5% (+3 ngày "
         "3,8%), nên phần lạc quan do dùng số đo không vượt quá mức đó. Thứ hai, khí hậu ô–tháng của dòng train phải bỏ ±7 ngày quanh ngày đích; tính "
         "trong mẫu thì mô hình tin khí hậu quá mức và thua mốc \"giữ CO gần nhất\" 4,7% ở +3 ngày. Thứ ba, mô hình kéo dự báo về mức trung bình nên trên "
         "test chỉ dự báo trúng 1,5–3,1% số ô–ngày thật sự vượt P95: bản đồ ô dự báo vượt ngưỡng chỉ nên xem là tín hiệu tham khảo.")
    doan(DU_BAO_THAT_BC)
    doan(DU_BAO_THAT_BC2)

    muc("4.4. Hiệu năng lưu trữ và xử lý")
    doan("Ngoài các thí nghiệm định dạng, phân vùng, nhân bản ở mục 3.3, nhóm đo thời gian job Spark và ảnh hưởng của cấu hình. Các thí nghiệm "
         "này chạy 1 lần mỗi cấu hình (giới hạn thời gian); giữa các lần cùng cấu hình chênh tới 20–30% (cấu hình mặc định đo 3 lần: 78, 89, 92 s), "
         "nên chênh lệch dưới khoảng 25% chưa đủ để kết luận.")
    bang("Thời gian SparkPi: local và YARN (3 lần mỗi cách)", ["Cách chạy", "Thời gian (s)"], [
        ("local[4]", "11,5"), ("YARN, nạp jar mặc định", "32,3 (26,1–38,3)"), ("YARN, jar đặt sẵn trên HDFS (spark.yarn.archive)", "24,3 (23,0–26,9)"),
        ("YARN, jar sẵn + giới hạn heap daemon", "26,8 (25,3–27,6)"),
    ], rong=[10.0, 5.0])
    bang("Job tạo o_ngay theo số partition shuffle, AQE và số executor", ["Thí nghiệm", "Cấu hình", "Thời gian job (s)"], [
        ("shuffle partitions", "200, AQE bật (mặc định)", "89,0"),
        ("", "48, AQE bật", "78,8"),
        ("", "12, AQE bật", "84,5"),
        ("", "200, AQE tắt", "**719,8**"),
        ("", "48, AQE tắt", "127,2"),
        ("", "12, AQE tắt", "61,6"),
        ("số executor (640 MB/executor)", "1 executor", "80,4"),
        ("", "2 executor", "**56,9**"),
        ("", "3 executor", "66,2"),
        ("", "local[4] (không YARN)", "58,7"),
    ], rong=[5.4, 6.0, 4.0])
    hinh(HINH / "04-shuffle-partitions.png", "Thời gian job theo số partition shuffle, bật và tắt AQE", cao_toi_da=7)
    doan("Tắt AQE với 200 partition chậm gấp 8 lần vì job ghi `o_ngay` phân vùng theo 24 tháng: mỗi task giữ dữ liệu của mọi tháng nên sinh tới "
         "khoảng 4.800 file nhỏ; bật AQE thì Spark tự gộp và bảng thật chỉ có 121 file. Với dữ liệu cỡ vài trăm MB, cái tốn là **số file ghi ra**, "
         "không phải tính toán. Hai executor nhanh nhất; executor thứ ba lại chậm hơn vì tranh RAM, CPU với 9 tiến trình HDFS, YARN trên cùng máy.")
    hinh(HINH / "04-so-executor.png", "Thời gian job theo số executor", cao_toi_da=6)

    muc("4.5. Chất lượng dữ liệu")
    doan("Trên 2 năm có 14.150.799 điểm ảnh trong khung; 56,4% có giá trị CO (phần còn lại bị mây che hoặc lỗi đo), 46,1% đạt qa > 0,5. Trong số "
         "điểm có giá trị, qa > 0,5 giữ 81,6%, dao động 76,3–86,2% theo tháng.")
    bang("Phân bố qa_value và hai ngưỡng lọc", ["", "qa > 0,5", "qa > 0,7"], [
        ("Điểm ảnh giữ lại", "6.518.835 (81,6%)", "634.917 (7,9%)"),
        ("Ô–ngày", "3.297.596", "386.068"),
        ("Ngày có dữ liệu", "729", "650"),
    ], rong=[5.0, 5.0, 5.0])
    hinh(HINH / "04-phan-bo-qa.png", "Phân bố qa_value: chỉ có 4 mức 0 (0,9%), 0,4 (17,4%), 0,7 (73,7%), 1,0 (7,9%)", cao_toi_da=7)
    doan("Vì qa chỉ có 4 mức, \"qa > 0,7\" thực chất là \"qa = 1,0\" và chỉ còn 7,9% dữ liệu, không đủ phủ. Nhóm giữ ngưỡng 0,5 như tài liệu "
         "sản phẩm khuyên. Mỗi ngày trung bình 1.230 trên 2.787 ô đất liền (44,1%) có CO dùng được; ít nhất 33 ô, nhiều nhất 2.663 ô. Mùa mưa "
         "(tháng 6–9) độ phủ giảm còn khoảng 1.000–1.100 ô/ngày do mây; có ngày như 15/08/2025 chỉ 4% điểm ảnh dùng được. Vì vậy mọi bảng tổng "
         "hợp đều kèm số điểm ảnh và độ phủ.")
    hinh(HINH / "04-do-phu-ngay.png", "Số ô đất liền có CO dùng được theo ngày", cao_toi_da=6)

    muc("4.6. Kết quả nhánh streaming")
    doan("Câu hỏi 3, trên dữ liệu thật: bật `demo_stream.sh bat_that` lúc 00:55 ngày 18/12/2026 (lệnh mất 147 giây từ khi cụm tắt), producer nạp "
         "bù các lượt bay 3 ngày gần nhất mà NASA còn giữ, rồi nhận trực tiếp lượt 18/12. Số đo của từng lượt bay (nhật ký 09):")
    bang("Dữ liệu thật Sentinel-5P NRT theo lượt bay (16–17/12 nạp bù, 18/12 nhận trực tiếp)", ["Lượt bay (giờ VN)", "Granule", "Tải", "Điểm ảnh", "Cảnh báo",
                                                                 "Ô đất liền vượt P95", "Trễ NASA", "Trễ xử lý"], [
        ("16/12 13:27, QĐ 47540", "2", "41,9 MB", "23.336", "702", "30,4%", "50,5 phút", "42,8 s"),
        ("17/12 13:08, QĐ 47554", "2", "51,4 MB", "17.339", "722", "31,4%", "42,6 phút", "39,4 s"),
        ("18/12 12:53, QĐ 47568 (1 granule)", "1", "20,1 MB", "2.743", "127", "28,9%", "41,7 phút*", "51,0 s"),
    ], rong=[3.6, 1.4, 1.8, 1.8, 1.6, 2.2, 1.8, 1.8], co=10)
    doan("Từ lúc vệ tinh chụp tới lúc có cảnh báo, gần như toàn bộ thời gian là của NASA (43–51 phút); hệ thống thêm khoảng 40 giây, phần lớn là "
         "tải file. Lượt 18/12 là lượt nhận trực tiếp đầu tiên và cho thấy phía NASA có thể chậm hơn nhiều: (*) dấu thời gian CMR của granule là 13:36 "
         "nhưng lần hỏi lúc 14:44 vẫn chưa tìm thấy, sau đó máy chủ tải GES DISC báo lỗi HTTP 502 ba vòng hỏi liền; vòng 15:48 tải được và 51 giây "
         "sau có cảnh báo. Trễ hệ thống tính từ dấu CMR là 132 phút, nhưng phần của hệ thống chỉ khoảng 50 giây; lượt này mới có 1 trong 2 granule.")
    doan("Khoảng 30% ô đất liền vượt ngưỡng, cao hơn nhiều so với 5% của định nghĩa P95. Để biết có phải do bản NRT lệch bản OFFL (ngưỡng tính "
         "từ OFFL) hay không, nhóm so cùng quỹ đạo 47483 ngày 12/12/2026 ở cả hai bản: trên 6.638 ô chung, cột CO trung bình 0,04074 và 0,04073 "
         "mol/m², lệch trung vị −0,09%, tương quan r = 0,999; số ô đất liền vượt P95 là 277 và 265. Vậy tỉ lệ vượt cao là do cột CO tháng 12/2026 "
         "cao hơn tháng 12 của 2024–2025, không phải do nguồn dữ liệu.")
    doan("Thông lượng và độ đúng của phần sau Kafka đo bằng chế độ phát lại: mỗi cấu hình phát lại cùng 389.396 bản ghi của tháng 03/2025, chạy 1 lần.")
    bang("Số đo streaming theo cấu hình", ["Cấu hình", "Gửi / nhận", "Tốc độ producer", "Số batch", "Độ trễ TB", "p95 lớn nhất", "Xử lý 1 batch"], [
        ("trigger 5 s, 5.000 bản ghi/s", "389.396 / 389.396", "5.000/s", "17", "**5,3 s**", "12,6 s", "2,6 s"),
        ("trigger 30 s, 5.000 bản ghi/s", "389.396 / 389.396", "5.000/s", "4", "21,0 s", "35,7 s", "5,3 s"),
        ("trigger 5 s, producer tối đa", "389.396 / 389.396", "**14.941/s**", "5", "7,0 s", "15,5 s", "4,4 s"),
    ], rong=[3.8, 3.0, 2.2, 1.4, 1.8, 2.0, 1.8], co=10)
    hinh(HINH / "06-do-tre.png", "Độ trễ trong hệ thống theo chu kỳ trigger", cao_toi_da=7)
    doan("Không mất bản ghi nào ở cả ba lần. Trigger 5 giây cho độ trễ trung bình 5,3 giây mà mỗi batch chỉ tốn 2–3 giây xử lý; trigger 30 giây "
         "trễ gấp 4 lần vì dữ liệu phải chờ cả chu kỳ. Ở tốc độ tối đa, producer Python là chỗ chậm nhất (khoảng 14.900 bản ghi/giây), Spark vẫn theo "
         "kịp với độ trễ 7 giây. Tỉ lệ ô–quỹ đạo vượt ngưỡng 4,2%, gần với định nghĩa P95.")
    bang("Kiểm chéo cảnh báo của stream với batch (03/2025, trigger 5 s, chỉ ô đất liền Việt Nam)",
         ["Lần chạy", "Cảnh báo batch", "Cảnh báo stream", "Chung", "Khớp / batch", "Khớp / stream"], [
        ("trước khi có mặt nạ đất liền", "1.709", "1.713", "1.709", "100%", "99,77%"),
        ("có mặt nạ đất liền (hiện hành)", "1.709", "1.715", "1.709", "**100%**", "**99,65%**"),
    ], rong=[4.6, 2.2, 2.2, 1.8, 2.4, 2.4], co=10.5)
    doan("Mọi cảnh báo batch đều có trong stream; 6 cảnh báo stream thừa là các ô có quỹ đạo bị cắt sang 2 micro-batch (một nửa quỹ đạo vượt "
         "ngưỡng dù cả quỹ đạo thì không). Muốn khớp tuyệt đối cần cửa sổ theo thời gian quét (watermark) thay vì theo batch.")

    muc("4.7. Đối chiếu với tiêu chí môn học và với đề xuất")
    bang("Đối chiếu thang điểm phần app", ["Tiêu chí (điểm)", "Đồ án đáp ứng bằng", "Minh chứng"], [
        ("Tính ứng dụng (1)", "giám sát cột CO thật trên Việt Nam từ dữ liệu vệ tinh L2; trả lời 3 câu hỏi bằng số", "mục 4.1–4.3, 4.6"),
        ("Lưu trữ, xử lý phân tán (2)", "HDFS 4 DataNode, nhân bản 2, Parquet zstd theo ngày; Spark on YARN; thí nghiệm định dạng, phân vùng, nhân bản, "
         "executor, AQE", "mục 3.3, 4.4"),
        ("Mô hình xử lý (2,5)", "Spark SQL; K-Means và Bisecting K-Means; Linear Regression, GBT; ngưỡng P95; Kafka + Structured Streaming; "
         "dự báo ngày mai (tầm chọn theo tiêu chí) chạy trên dữ liệu thật", "mục 3.4, 3.5, 4.2, 4.3, 4.6"),
        ("Trực quan hoá (2,5)", "bản đồ có Hoàng Sa, Trường Sa; biểu đồ từ số đo; dashboard 9 màn tự cập nhật cảnh báo và dự báo", "mục 3.6, chương 4"),
        ("Trình bày báo cáo (1)", "báo cáo này, slide, demo", ""),
        ("Phân công nhóm (1)", "bảng phân công theo đề xuất kèm việc thật đã làm", "phụ lục C"),
    ], rong=[3.6, 8.4, 4.0], co=10.5, can_so=False)
    doan("Những chỗ làm khác đề xuất đều có ghi quyết định kèm lý do và số đo trong `docs/quyet-dinh/`:")
    bang("Thay đổi so với đề xuất", ["Đề xuất", "Thực tế", "Lý do", "QD"], [
        ("lọc qa > 0,5 lúc tiền xử lý", "giữ cột qa, lọc trong Spark", "đo lại được tỉ lệ dùng được, thử ngưỡng khác không cần tải lại", "004"),
        ("Harmony cắt khung Việt Nam", "cắt khung và chỉ lấy ~11 biến", "nhỏ hơn 4,8 lần (0,30 so với 1,43 MB/quỹ đạo)", "006"),
        ("giữ vài tháng .nc ở vùng raw", "giữ cả 24 tháng (488 MB)", "đã cắt biến nên đủ chỗ", "006"),
        ("Parquet (chưa chọn kiểu nén)", "Parquet zstd, nhân bản 2", "nhỏ hơn CSV 5,2 lần, truy vấn nhanh nhất", "008"),
        ("producer hỏi file NRT và FIRMS NRT mới", "làm đúng; thêm chế độ phát lại 03/2025; FIRMS lấy file 24 giờ công khai thay API",
         "dữ liệu thật chỉ 1–2 file/ngày, không đủ để đo thông lượng; không có khoá API FIRMS", "009, 011"),
        ("Airflow điều phối batch (dự kiến)", "script `chay_tat_ca.sh`", "không có việc chạy theo lịch; tiết kiệm RAM", "010"),
        ("dự báo theo vùng (hướng phát triển)", "dự báo từng ô cho ngày mai, tầm chọn bằng ACC ≥ 0,6 và skill score; huấn luyện bằng scikit-learn trên bản xuất batch",
         "chủ đề tài hỏi dự báo ngày mai; cụm đang chạy streaming thật nên không chạy thêm job MLlib", "012"),
    ], rong=[4.0, 4.2, 6.2, 1.6], co=10.5, can_so=False)


# ---------------------------------------------------------------- chương 5 + phụ lục
def chuong_5():
    tieu_de_chuong("Kết luận và hướng phát triển")
    muc("5.1. Kết quả đạt được")
    gach("Thu thập được 2 năm dữ liệu vệ tinh thô mức L2 cho riêng Việt Nam: 1.045/1.050 quỹ đạo Sentinel-5P (7.987.247 điểm ảnh), 241.457 điểm "
         "cháy, 2,4 triệu dòng thời tiết. Cắt khung và biến tại nguồn giảm dung lượng tải khoảng 750 lần.")
    gach("Dựng cụm HDFS 4 DataNode, YARN, Spark, Kafka; lưu 8 bảng Parquet zstd (27,8 triệu dòng) và chọn cấu hình lưu trữ bằng thí nghiệm có "
         "đối chứng. Toàn bộ pipeline chạy lại bằng một lệnh trong 28,2 phút, kết quả khớp tuyệt đối.")
    gach("Trả lời ba câu hỏi: (1) cột CO mùa khô cao hơn mùa mưa 1,49 lần, cao nhất Hà Nội và miền Bắc; (2) CO liên hệ dương nhưng yếu với điểm "
         "cháy, rõ nhất ở Tây Bắc mùa khô khi trễ 2 ngày (r = 0,219); (3) luồng Kafka + Structured Streaming chạy trên dữ liệu thật của NASA, cảnh báo ô vượt "
         "P95 khoảng 40 giây sau khi file có trên NASA (NASA mất 43–51 phút kể từ lúc chụp); khi phát lại, trễ trong hệ thống khoảng 5 giây và "
         "khớp batch 100% / 99,65%.")
    gach("Dự báo cột CO từng ô cho ngày mai, chạy lại sau mỗi lượt bay thật; tầm 1 ngày chọn bằng tiêu chí đặt trước (ACC ≥ 0,6 và skill score "
         "chắc chắn trên 0): trên test 2025 ACC 0,65, sai số thấp hơn mốc tốt nhất 13,4%.")
    gach("Dashboard 9 màn đọc trực tiếp kết quả và mọi số đo của đồ án.")
    muc("5.2. Hạn chế")
    gach("Ngưỡng P95 tính từ 2024–2025: tháng 12/2026 khoảng 30% ô đất liền vượt ngưỡng, nên cảnh báo nhiều hơn ý nghĩa \"5% cao nhất\".")
    gach("Dữ liệu thật chỉ 1–2 file mỗi ngày quanh 13:30; ngoài khung giờ đó dashboard hiện lượt bay gần nhất và giờ dự kiến của lượt kế tiếp.")
    gach("Học máy cải thiện ít so với mốc khí hậu (GBT cùng ngày −1,3% RMSE); điểm cháy tại chỗ chỉ giải thích phần nhỏ biến động CO. Dự báo "
         "chỉ đạt tiêu chí cho ngày mai (+2 ngày ACC 0,50) và gần như không báo trước được ô vượt P95 (1,5–3,1%); lúc huấn luyện thời tiết là số đo nên sai số thật có thể "
         "lớn hơn số test.")
    gach("Cụm chạy trên một máy, bốn DataNode chung một ổ đĩa: nhân bản chỉ minh hoạ cơ chế; các thí nghiệm hiệu năng chỉ chạy 1 lần mỗi cấu hình.")
    gach("Gộp theo micro-batch có thể chia đôi một quỹ đạo (6 cảnh báo thừa trên 1.715).")
    gach("Ranh giới tỉnh dùng GADM 4.1 (63 tỉnh, trước khi sáp nhập từ 01/07/2025).")
    muc("5.3. Hướng phát triển")
    gach("Ngưỡng cập nhật theo năm hoặc theo cửa sổ trượt; đưa dữ liệu thật đã nhận vào batch hằng ngày (khi đó dùng Airflow cho phần chạy bù); "
         "điểm cháy qua API FIRMS nhiều lần trong ngày.")
    gach("Mở rộng đặc trưng: điểm cháy vùng rộng hơn (Lào, Campuchia, Myanmar, ngược hướng gió), trễ 3–5 ngày, gió hướng về ô. Dự báo ngày mai "
         "đã có (mục 4.3.4); bước tiếp là huấn luyện bằng thời tiết dự báo đã lưu (Historical Forecast) thay số đo, một mô hình phân loại riêng để "
         "báo trước ô vượt P95, và huấn luyện lại khi đủ năm 2026.")
    gach("Dùng cửa sổ theo thời gian quét (watermark) trong Structured Streaming để gộp đúng cả quỹ đạo.")
    gach("Chạy cụm trên nhiều máy thật để đo khả năng mở rộng; ghi trực tiếp hệ số nhân bản 2 khi Spark ghi để bỏ bước `setrep` (441 s).")


def tai_lieu():
    tieu_de_khong_so("TÀI LIỆU THAM KHẢO")
    ds = [
        "Trương Trung Tín (2026). Bài giảng Thực hành Big Data: Spark Standalone, Hadoop HDFS, YARN và Spark on YARN. Trường Đại học Công Thương TP. HCM.",
        "Shvachko, K., Kuang, H., Radia, S., Chansler, R. (2010). The Hadoop Distributed File System. IEEE 26th Symposium on Mass Storage Systems and Technologies (MSST).",
        "Zaharia, M. et al. (2016). Apache Spark: A Unified Engine for Big Data Processing. Communications of the ACM, 59(11), 56–65.",
        "Armbrust, M. et al. (2018). Structured Streaming: A Declarative API for Real-Time Applications in Apache Spark. Proceedings of ACM SIGMOD 2018.",
        "Kreps, J., Narkhede, N., Rao, J. (2011). Kafka: a Distributed Messaging System for Log Processing. NetDB Workshop.",
        "The Apache Software Foundation. Apache Hadoop 3.3.6 Documentation. https://hadoop.apache.org/docs/r3.3.6/",
        "The Apache Software Foundation. Apache Spark 3.5.1 Documentation (Spark SQL, MLlib, Structured Streaming Programming Guide). https://spark.apache.org/docs/3.5.1/",
        "The Apache Software Foundation. Apache Kafka Documentation. https://kafka.apache.org/documentation/",
        "The Apache Software Foundation. Apache Parquet Documentation. https://parquet.apache.org/docs/",
        "Landgraf, J. et al. (2016). Carbon monoxide total column retrievals from TROPOMI shortwave infrared measurements. Atmospheric Measurement Techniques, 9, 4955–4975.",
        "NASA GES DISC. Sentinel-5P TROPOMI Carbon Monoxide CO Column 1-Orbit L2 (S5P_L2__CO_____HiR), phiên bản 2 và bản NRT. https://disc.gsfc.nasa.gov/",
        "NASA Earthdata. Harmony: Earth data transformation services. https://harmony.earthdata.nasa.gov/",
        "NASA. Fire Information for Resource Management System (FIRMS). https://firms.modaps.eosdis.nasa.gov/",
        "Schroeder, W., Oliva, P., Giglio, L., Csiszar, I. A. (2014). The New VIIRS 375 m active fire detection data product. Remote Sensing of Environment, 143, 85–96.",
        "Open-Meteo. Historical Weather API và Air Quality API. https://open-meteo.com/",
        "GADM. Database of Global Administrative Areas, phiên bản 4.1. https://gadm.org/",
        "Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. Annals of Statistics, 29(5), 1189–1232.",
        "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, 20, 53–65.",
    ]
    for i, d in enumerate(ds, 1):
        p = doc.add_paragraph(style="word")
        p.paragraph_format.left_indent = Cm(1)
        p.paragraph_format.first_line_indent = Cm(-1)
        p.paragraph_format.space_after = Pt(4)
        p.add_run(f"[{i}]\t{d}")


def phu_luc():
    global chuong, dem_hinh, dem_bang
    tieu_de_khong_so("PHỤ LỤC A. HƯỚNG DẪN CÀI ĐẶT VÀ CHẠY")
    chuong, dem_hinh, dem_bang = "A", 0, 0
    doan("Hướng dẫn đầy đủ (kể cả cài trên máy khác và đóng gói mã nguồn) ở `docs/bao-cao/HUONG_DAN_CHAY.md`; hướng dẫn demo trên máy đã cài sẵn "
         "ở `docs/HUONG_DAN_DEMO.md`. Tóm tắt:")
    bang("Phần mềm cần có", ["Thành phần", "Phiên bản đã dùng", "Ghi chú"], [
        ("Windows 11 + WSL2 Ubuntu", "22.04.5", "chạy cụm"),
        ("Java", "OpenJDK 8 (Hadoop), 17 (Kafka)", "trong WSL"),
        ("Hadoop", "3.3.6", "HDFS + YARN, 4 DataNode"),
        ("PySpark", "3.5.1 (+ gói spark-sql-kafka-0-10_2.12 3.5.1)", "pip trong WSL"),
        ("Kafka", "2.13-4.1.2, chế độ KRaft", "trong WSL"),
        ("Python (WSL)", "3.10 + h5py, pyarrow, pandas, kafka-python", "job Spark, producer"),
        ("Python (Windows)", "3.12+ + starlette, uvicorn, pyarrow, matplotlib, cartopy", "dashboard, vẽ hình"),
    ], rong=[4.2, 7.4, 4.4], co=10.5, can_so=False)
    bang("Các lệnh chạy chính", ["Việc", "Lệnh (trong WSL, tại thư mục đồ án)"], [
        ("Bật cụm HDFS + YARN", "`bash pipeline/infra/bat.sh`"),
        ("Tải dữ liệu (cần token Earthdata)", "`python3 pipeline/thu_thap/tai_s5p.py --tu 2024-01 --den 2025-12`; `tai_firms.py`; `tai_open_meteo.py`"),
        ("Chạy cả pipeline (đã có dữ liệu)", "`bash pipeline/chay_tat_ca.sh --bo-qua-tai`"),
        ("Bản ngắn để trình diễn", "`bash pipeline/chay_tat_ca.sh --bo-qua-tai --giai-doan 04,app,kt`"),
        ("Bật / xem / tắt streaming", "`bash pipeline/infra/demo_stream.sh bat` · `trang_thai` · `tat`"),
        ("Dự báo (PowerShell)", "`py -3.13 pipeline/du_bao/huan_luyen.py` (đánh giá 1–7 ngày, chọn tầm, ~4 phút) · `py -3.13 pipeline/du_bao/chay_nrt.py` "
         "(chạy trên dữ liệu thật; `bat_that` tự gọi sau mỗi lượt bay)"),
        ("Mở dashboard (PowerShell)", "`powershell -ExecutionPolicy Bypass -File .\\app\\chay.ps1` rồi mở http://127.0.0.1:8765"),
        ("Tắt cụm", "`bash pipeline/infra/tat.sh`"),
    ], rong=[4.6, 11.4], co=10.5, can_so=False)
    doan("Giao diện web: HDFS http://localhost:9870, YARN http://localhost:8088, Spark UI của luồng http://localhost:8088/proxy/<application_id>/.")

    tieu_de_khong_so("PHỤ LỤC B. CẤU TRÚC THƯ MỤC ĐỒ ÁN")
    chuong, dem_hinh, dem_bang = "B", 0, 0
    bang("Thư mục chính", ["Đường dẫn", "Nội dung"], [
        ("`pipeline/thu_thap/`", "tải S5P qua Harmony, FIRMS, Open-Meteo; thí nghiệm cắt A/B/C"),
        ("`pipeline/infra/`", "bật/tắt cụm, cấu hình YARN, nộp job Spark, demo và thí nghiệm streaming"),
        ("`pipeline/jobs/`", "job Spark: chuyển Parquet, o_ngay, phân tích GĐ05, kiểm tra số dòng, kiểm chéo stream, xuất cho app"),
        ("`pipeline/stream/`", "producer dữ liệu thật (NRT), producer phát lại, consumer Structured Streaming"),
        ("`pipeline/du_bao/`", "dự báo: đặc trưng, huấn luyện và chọn tầm trên bản xuất batch, chạy trên dữ liệu thật sau mỗi lượt bay"),
        ("`pipeline/tools/`", "ghi và vẽ số đo, kiểm kê dữ liệu, vẽ kết quả, chụp minh chứng, dựng báo cáo và slide"),
        ("`pipeline/chay_tat_ca.sh`", "chạy cả pipeline một lệnh"),
        ("`app/`", "dashboard: API Starlette (`main.py`, `sources.py`), giao diện `web/`, test `tests/`"),
        ("`metrics/so_do.jsonl`", "mọi số đo của đồ án"),
        ("`docs/nhat-ky/`, `docs/quyet-dinh/`", "nhật ký từng giai đoạn, quyết định kỹ thuật QD-001 đến QD-012"),
        ("`docs/hinh/`", "hình vẽ từ số đo; `minh-chung/` ảnh chụp lúc chạy thật"),
        ("`data/raw/`, `data/app/`", "dữ liệu tải về (không nộp kèm), dữ liệu xuất cho dashboard"),
    ], rong=[5.2, 10.8], co=10.5, can_so=False)
    hinh(MC / "hdfs-co-vetinh.png", "Thư mục /co_vetinh trên HDFS xem qua giao diện NameNode", cao_toi_da=9)

    tieu_de_khong_so("PHỤ LỤC C. BẢNG PHÂN CÔNG")
    chuong, dem_hinh, dem_bang = "C", 0, 0
    bang("Phân công thành viên", ["STT", "MSSV", "Họ tên", "Phụ trách", "Việc đã làm", "Tỉ lệ"], [
        ("1", "2001230365", "Hồ Sĩ Khải", "thu thập; chuẩn hoá và kiểm tra dữ liệu",
         "GĐ02 thu thập S5P qua Harmony, FIRMS, Open-Meteo, GADM; thí nghiệm cắt A/B/C; đếm độc lập điểm ảnh; GĐ03 chuyển Parquet", "25%"),
        ("2", "2001230990", "Tống Văn Trọng", "Spark SQL, phân tích không gian–thời gian, K-Means, hồi quy, ngưỡng cảnh báo",
         "khảo sát dữ liệu ban đầu; GĐ04 bảng o_ngay, tổng hợp vùng × tháng, thí nghiệm AQE; GĐ05 tương quan, K-Means, GBT, P95", "25%"),
        ("3", "2001230174", "Cao Hải Đăng", "hạ tầng HDFS–YARN–Spark, tích hợp hệ thống",
         "GĐ01 dựng cụm, giới hạn heap; GĐ03 thí nghiệm định dạng, phân vùng, nhân bản; chạy cả pipeline một lệnh", "25%"),
        ("4", "2001230757", "Huỳnh Quang Sang", "Kafka, Structured Streaming, API, bản đồ, dashboard",
         "GĐ06 producer, consumer, thí nghiệm trigger, kiểm chéo với batch; GĐ07 dashboard 8 màn, 11 test API", "25%"),
    ], rong=[1.0, 2.2, 2.6, 3.6, 5.4, 1.2], co=10, can_so=False)
    doan("Việc chung: kế hoạch, quy ước số đo, nghiệm thu chéo, báo cáo và slide. Chia việc giai đoạn cuối ở `docs/bao-cao/PHAN_CONG.md`.")


# ---------------------------------------------------------------- cập nhật trường và xuất PDF bằng Word
def cap_nhat_bang_word(docx, xuat_pdf=True):
    import pythoncom  # noqa: F401
    import win32com.client as win32
    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        d = word.Documents.Open(str(docx))
        for _ in range(2):            # lần 2 để số trang trong mục lục đúng sau khi mục lục đã chiếm chỗ
            d.Fields.Update()
            for i in range(1, d.TablesOfContents.Count + 1):
                d.TablesOfContents(i).Update()
        so_trang = d.ComputeStatistics(2)
        d.Save()
        if xuat_pdf:
            d.ExportAsFixedFormat(str(docx.with_suffix(".pdf")), 17)
        d.Close(False)
        return so_trang
    finally:
        word.Quit()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--khong-pdf", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    nen_mau()
    cai_dat_kieu()
    phan_dau()
    chuong_1()
    chuong_2()
    chuong_3()
    chuong_4()
    chuong_5()
    tai_lieu()
    phu_luc()
    ket_thuc()
    RA.parent.mkdir(parents=True, exist_ok=True)
    doc.save(RA)
    print(f"Đã ghi {RA}")
    try:
        n = cap_nhat_bang_word(RA, not a.khong_pdf)
        print(f"Word cập nhật mục lục: {n} trang" + ("" if a.khong_pdf else f"; PDF {RA.with_suffix('.pdf')}"))
    except Exception as e:  # noqa: BLE001
        print(f"Không gọi được Word để cập nhật mục lục ({e}); mở file và nhấn Ctrl+A, F9.")


if __name__ == "__main__":
    main()
