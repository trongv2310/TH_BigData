"""
Sinh một trang HTML tự chứa docs/tong-hop.html để chủ đồ án xem nhanh: sơ đồ luồng, tiến độ các giai đoạn,
và với mỗi giai đoạn đã làm: chốt hướng gì, so sánh phương án, kỳ vọng, kết quả thật (đạt hay không), hình.
Nội dung lấy thẳng từ nhật ký docs/nhat-ky/NN-*.md (phần a, d, e và phần bổ sung g nếu có), ảnh nhúng base64, không dùng CDN.

    python pipeline/tools/xuat_trang_tong_hop.py
Chạy lại sau mỗi giai đoạn.
"""
import base64
import datetime as dt
import html
import re
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
DOCS = GOC / "docs"
GIAI_DOAN = [
    ("00", "Khảo sát, kế hoạch", "Đọc đề xuất, kiểm kê dữ liệu và máy, lập kế hoạch."),
    ("01", "Môi trường", "Dựng cụm HDFS + YARN + Spark để chạy phân tán."),
    ("02", "Thu thập", "Tải dữ liệu vệ tinh CO, điểm cháy, thời tiết 2024–2025."),
    ("03", "Lưu trữ", "Đổi NetCDF sang Parquet, cất lên HDFS."),
    ("04", "Xử lý batch", "Spark lọc, gộp về lưới ô, ghép các nguồn."),
    ("05", "Phân tích, học máy", "Tương quan, phân cụm, hồi quy, ngưỡng bất thường."),
    ("06", "Streaming", "Nhận file vệ tinh mới, cảnh báo gần thực."),
    ("07", "Dashboard", "Bản đồ, biểu đồ, xem mọi số đo."),
    ("08", "Báo cáo, demo", "Word, PPT, demo."),
]


# ---------- markdown tối giản: đủ cho nhật ký (đoạn, danh sách, bảng, ảnh, đậm, code) ----------
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    return t


def danh_gia(o):
    s = o.strip().lower()
    if s.startswith("đạt một phần") or s.startswith("một phần"):
        return f'<span class="nhan nhan-vua">{html.escape(o.strip())}</span>'
    if s.startswith("không") or s.startswith("chưa"):
        return f'<span class="nhan nhan-khong">{html.escape(o.strip())}</span>'
    if s.startswith("đạt"):
        return f'<span class="nhan nhan-dat">{html.escape(o.strip())}</span>'
    return inline(o)


def bang(dong):
    hang = [[c.strip() for c in d.strip().strip("|").split("|")] for d in dong if not re.match(r"^\|[\s:|-]+\|$", d.strip())]
    if not hang:
        return ""
    cot_dg = [i for i, c in enumerate(hang[0]) if c.lower().startswith("đạt")]
    ra = ['<div class="cuon"><table><thead><tr>'] + [f"<th>{inline(c)}</th>" for c in hang[0]] + ["</tr></thead><tbody>"]
    for h in hang[1:]:
        ra.append("<tr>" + "".join(f"<td>{danh_gia(c) if i in cot_dg else inline(c)}</td>" for i, c in enumerate(h)) + "</tr>")
    return "".join(ra) + "</tbody></table></div>"


def md(text):
    ra, dong = [], text.splitlines()
    i = 0
    while i < len(dong):
        d = dong[i]
        if not d.strip():
            i += 1
        elif d.lstrip().startswith("|"):
            khoi = []
            while i < len(dong) and dong[i].lstrip().startswith("|"):
                khoi.append(dong[i]); i += 1
            ra.append(bang(khoi))
        elif re.match(r"^\s*[-*] ", d):
            ra.append("<ul>")
            while i < len(dong) and re.match(r"^\s*([-*] |  )", dong[i]) and dong[i].strip():
                if re.match(r"^\s*[-*] ", dong[i]):
                    muc = re.sub(r"^\s*[-*] ", "", dong[i])
                    ra.append(f"<li>{inline(muc)}")
                else:
                    ra[-1] += " " + inline(dong[i].strip())
                i += 1
            ra.append("</ul>")
        elif d.startswith("```"):
            i += 1
            khoi = []
            while i < len(dong) and not dong[i].startswith("```"):
                khoi.append(dong[i]); i += 1
            i += 1
            ra.append(f"<pre>{html.escape(chr(10).join(khoi))}</pre>")
        elif d.startswith("!["):
            i += 1
        elif d.startswith("#"):
            ra.append(f"<h4>{inline(d.lstrip('#').strip())}</h4>"); i += 1
        else:
            khoi = []
            while i < len(dong) and dong[i].strip() and not re.match(r"^\s*([-*] |\||#|!\[|```)", dong[i]):
                khoi.append(dong[i].strip()); i += 1
            ra.append(f"<p>{inline(' '.join(khoi))}</p>")
    return "\n".join(ra)


# ---------- đọc nhật ký ----------
def tach_muc(text):
    """{'a': ..., 'b': ..., ...} theo tiêu đề '## (x) ...'; phần chữ sau (x) để ở khoá 'x_tieu_de'."""
    muc, hien, buf = {}, None, []
    for d in text.splitlines():
        m = re.match(r"^## \(([a-g])\)\s*(.*)$", d)
        if m:
            if hien:
                muc[hien] = "\n".join(buf)
            hien, buf = m.group(1), []
            muc[hien + "_tieu_de"] = m.group(2).strip()
        elif hien:
            buf.append(d)
    if hien:
        muc[hien] = "\n".join(buf)
    return muc


def tach_nhan_dam(text):
    """Tách phần (a) theo các đoạn mở đầu bằng **Nhãn.** -> {nhãn: nội dung}."""
    ra, hien, buf = {}, "_", []
    for d in text.splitlines():
        m = re.match(r"^\*\*([^*]+?)\.?\*\*\s*(.*)$", d)
        if m:
            ra[hien] = "\n".join(buf)
            hien, buf = m.group(1).strip().rstrip("."), [m.group(2)]
        else:
            buf.append(d)
    ra[hien] = "\n".join(buf)
    return ra


def lay(ds, *tien_to):
    for k, v in ds.items():
        if any(k.lower().startswith(t) for t in tien_to):
            return v
    return ""


def anh_nhung(path):
    p = (DOCS / "nhat-ky" / path).resolve() if not Path(path).is_absolute() else Path(path)
    if not p.exists():
        return ""
    loai = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{loai};base64,{base64.b64encode(p.read_bytes()).decode()}"


def doc_nhat_ky():
    ra = {}
    for f in sorted((DOCS / "nhat-ky").glob("[0-9][0-9]-*.md")):
        text = f.read_text(encoding="utf-8")
        muc = tach_muc(text)
        dau = text.split("\n## ", 1)[0]
        xong = re.search(r"Xong:\s*(\d{4}-\d{2}-\d{2})", dau)
        anh = []
        for chu, duong in re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", muc.get("d", "") + "\n" + muc.get("g", "")):
            src = anh_nhung(duong)
            if src:
                anh.append((chu, src))
        ra[f.name[:2]] = {"file": f.name, "xong": xong.group(1) if xong else None, "muc": muc, "anh": anh,
                          "tieu_de": re.sub(r"^#\s*", "", dau.splitlines()[0])}
    return ra


# ---------- HTML ----------
CSS = """
:root{--nen:#f9f9f7;--the:#fcfcfb;--chu:#0b0b0b;--phu:#52514e;--mo:#898781;--vien:#e1e0d9;--nhan:#2a78d6;
--dat:#0a7d0a;--dat-nen:#e3f4e3;--vua:#8a5a00;--vua-nen:#fdf1d6;--khong:#b42323;--khong-nen:#fbe4e4;--code:#f0efec}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--nen:#0d0d0d;--the:#1a1a19;--chu:#f0efec;--phu:#c3c2b7;
--mo:#898781;--vien:#2c2c2a;--nhan:#3987e5;--dat:#5fd35f;--dat-nen:#163016;--vua:#f2c14e;--vua-nen:#3a2e10;--khong:#f07a7a;
--khong-nen:#3a1616;--code:#2c2c2a}}
*{box-sizing:border-box}body{margin:0;background:var(--nen);color:var(--chu);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1100px;margin:0 auto;padding:24px 16px 64px}h1{font-size:26px;margin:0 0 4px}h2{font-size:20px;margin:36px 0 12px}
h3{font-size:17px;margin:0}h4{font-size:15px;margin:14px 0 6px}.phu{color:var(--phu)}.mo{color:var(--mo);font-size:13px}
.the{background:var(--the);border:1px solid var(--vien);border-radius:12px;padding:16px 18px;margin:12px 0}
.so-do img{width:100%;height:auto;border-radius:8px;display:block}
.tien-do{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px}
.gd{background:var(--the);border:1px solid var(--vien);border-radius:10px;padding:10px 12px;text-decoration:none;color:inherit}
.gd b{display:block}.gd .mo{display:block;margin-top:2px}
.trang-thai{display:inline-block;font-size:12px;padding:1px 8px;border-radius:999px;margin-top:6px}
.tt-xong{background:var(--dat-nen);color:var(--dat)}.tt-dang{background:var(--vua-nen);color:var(--vua)}.tt-chua{background:var(--code);color:var(--mo)}
.khoi{display:grid;grid-template-columns:150px 1fr;gap:6px 18px;margin-top:14px;border-top:1px solid var(--vien);padding-top:12px}
.khoi>.nhan-khoi{font-weight:600;color:var(--nhan)}.khoi>div{min-width:0}
.khoi p{margin:0 0 8px}ul{margin:0 0 8px;padding-left:20px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:4px 0 10px}th,td{border-bottom:1px solid var(--vien);padding:6px 8px;text-align:left;vertical-align:top}
th{color:var(--phu);font-weight:600}.cuon{overflow-x:auto}code{background:var(--code);padding:1px 5px;border-radius:4px;font-size:13px}
pre{background:var(--code);padding:10px;border-radius:8px;overflow-x:auto;font-size:13px}
.nhan{display:inline-block;padding:1px 8px;border-radius:999px;font-size:13px;font-weight:600;white-space:nowrap}
.nhan-dat{background:var(--dat-nen);color:var(--dat)}.nhan-dat::before{content:"✓ "}
.nhan-vua{background:var(--vua-nen);color:var(--vua)}.nhan-vua::before{content:"◐ "}
.nhan-khong{background:var(--khong-nen);color:var(--khong)}.nhan-khong::before{content:"✗ "}
.hinh{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
figure{margin:0;background:#fcfcfb;border:1px solid var(--vien);border-radius:8px;padding:6px}figure img{width:100%;height:auto;display:block}
figcaption{font-size:13px;color:#52514e;padding:4px 2px 0}
@media (max-width:640px){.khoi{grid-template-columns:1fr}.khoi>.nhan-khoi{margin-top:6px}}
"""


def the_giai_doan(ma, ten, nk):
    a = tach_nhan_dam(nk["muc"].get("a", ""))
    khoi = [("Chốt hướng", lay(a, "chốt hướng")), ("So sánh", lay(a, "các phương án", "phương án")),
            ("Kỳ vọng", lay(a, "kỳ vọng")), ("Kết quả thật", nk["muc"].get("e", ""))]
    if nk["muc"].get("g", "").strip():   # phần bổ sung sau khi xong giai đoạn (vd. chạy lại toàn bộ, kiểm chéo ở GĐ06)
        khoi.append(("Bổ sung", f'#### {nk["muc"].get("g_tieu_de", "")}\n{nk["muc"]["g"]}'))
    ra = [f'<section class="the" id="gd{ma}"><h3>GĐ{ma} · {html.escape(ten)}</h3>',
          f'<div class="mo">Nhật ký: docs/nhat-ky/{html.escape(nk["file"])}'
          f'{" · xong " + nk["xong"] if nk["xong"] else " · đang làm"}</div><div class="khoi">']
    for nhan_khoi, noi_dung in khoi:
        if noi_dung.strip():
            ra.append(f'<div class="nhan-khoi">{nhan_khoi}</div><div>{md(noi_dung)}</div>')
    if nk["anh"]:
        ra.append('<div class="nhan-khoi">Hình</div><div class="hinh">')
        for chu, src in nk["anh"]:
            ra.append(f'<figure><img src="{src}" alt="{html.escape(chu)}" loading="lazy"><figcaption>{html.escape(chu)}</figcaption></figure>')
        ra.append("</div>")
    ra.append("</div></section>")
    return "\n".join(ra)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    nk = doc_nhat_ky()
    # giai đoạn không có nhật ký NN-*.md (vd. GĐ07 dashboard ghi ở docs/app.md): xem bảng "## Xong" của STATUS.md
    status = (DOCS / "STATUS.md").read_text(encoding="utf-8") if (DOCS / "STATUS.md").exists() else ""
    bang_xong = status.split("## Xong", 1)[1].split("\n## ", 1)[0] if "## Xong" in status else ""
    xong_status = set(re.findall(r"^\|\s*(\d\d)\s*\|", bang_xong, re.M))
    so_do = anh_nhung(str(DOCS / "hinh" / "luong-tong.png"))
    the_td = []
    for ma, ten, mo_ta in GIAI_DOAN:
        if ma in nk and nk[ma]["xong"]:
            tt, lop = f"xong {nk[ma]['xong'][8:]}/{nk[ma]['xong'][5:7]}", "tt-xong"
        elif ma in xong_status:
            tt, lop = "xong", "tt-xong"
        elif ma in nk:
            tt, lop = "đang làm", "tt-dang"
        else:
            tt, lop = "chưa làm", "tt-chua"
        href = f' href="#gd{ma}"' if ma in nk else ""
        the_td.append(f'<a class="gd"{href}><b>GĐ{ma} · {ten}</b><span class="mo">{mo_ta}</span>'
                      f'<span class="trang-thai {lop}">{tt}</span></a>')
    phan = "\n".join(the_giai_doan(ma, ten, nk[ma]) for ma, ten, _ in GIAI_DOAN if ma in nk)
    trang = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tổng hợp đồ án CO vệ tinh</title><style>{CSS}</style></head>
<body><main>
<h1>Giám sát khí CO trên Việt Nam từ vệ tinh</h1>
<div class="phu">Đồ án Thực hành Big Data · trang tổng hợp tiến độ · cập nhật {dt.datetime.now():%H:%M %d/%m/%Y}</div>
<p class="phu">Mỗi giai đoạn ghi 4 điều: đã <b>chốt hướng</b> gì, đã <b>so sánh</b> những cách nào, <b>kỳ vọng</b> ra sao,
và <b>kết quả thật</b> có đạt không. Số liệu chi tiết nằm trong nhật ký và file <code>metrics/so_do.jsonl</code>.</p>
<h2>Hệ thống chạy thế nào</h2>
<div class="the so-do"><img src="{so_do}" alt="Sơ đồ luồng tổng: nguồn, thu thập, HDFS, Spark, streaming, dashboard"></div>
<h2>Tiến độ</h2>
<div class="tien-do">{"".join(the_td)}</div>
<h2>Từng giai đoạn</h2>
{phan}
<p class="mo">Sinh bởi pipeline/tools/xuat_trang_tong_hop.py từ docs/nhat-ky/. Không sửa tay file này.</p>
</main></body></html>
"""
    ra = DOCS / "tong-hop.html"
    ra.write_text(trang, encoding="utf-8")
    print(f"Da xuat {ra} ({ra.stat().st_size / 1024:.0f} KB, {len(nk)} nhat ky)")


if __name__ == "__main__":
    main()
