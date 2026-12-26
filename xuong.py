#!/usr/bin/env python3
"""Xưởng video dọc: chọn đề tài, dựng, kiểm lỗi, xếp hàng đăng, học từ số liệu.

Lệnh: chay (chọn + dựng + kiểm), hoc (nạp số liệu), xem (bảng điểm).
"""
import argparse, csv, json, random, re, shlex, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

W, H, FPS = 1080, 1920, 30


def doc_json(p, mac_dinh):
    return json.loads(p.read_text("utf-8-sig")) if p.exists() else mac_dinh


def ghi_json(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_suffix(".tam")
    tam.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    tam.replace(p)


# ---------- chọn đề tài và học ----------
def diem_nhom(so_lieu):
    """Lượt xem trung bình theo nhóm đề tài."""
    nhom = {}
    for v in so_lieu.values():
        nhom.setdefault(v["nhom"], []).append(v["luot_xem"])
    return {k: sum(x) / len(x) for k, x in nhom.items()}


def chon(de_tai, da_lam, so_lieu, kham_pha=0.2, rng=random):
    """Phần lớn chọn nhóm đang ăn khách; đôi khi thử nhóm khác. Nhóm chưa đo được ưu tiên."""
    con = [d for d in de_tai if d["ma"] not in da_lam]
    if not con:
        return None
    diem = diem_nhom(so_lieu)
    moi = [d for d in con if d["nhom"] not in diem]
    if moi:
        return moi[0]
    if rng.random() < kham_pha:
        return rng.choice(con)
    return max(con, key=lambda d: diem[d["nhom"]])


# ---------- dựng ----------
def chay_lenh(argv):
    r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"{argv[0]} lỗi:\n{r.stderr[-1500:]}")
    return r


def thoi_luong(p):
    return float(chay_lenh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).stdout)


def doc_giong(lenh, chu, out):
    argv = [a.replace("{chu}", chu).replace("{ra}", str(out)) for a in shlex.split(lenh, posix=sys.platform != "win32")]
    argv[0] = shutil.which(argv[0]) or argv[0]
    chay_lenh(argv)


def dung(de, goc, ra, lenh_giong=None):
    """Mỗi cảnh: một ảnh (hoặc màu nền) + một câu. Trả về đường dẫn mp4."""
    ra.mkdir(parents=True, exist_ok=True)
    doan = []
    for i, c in enumerate(de["canh"], 1):
        am = ra / f"giong-{i:02}.wav"
        if lenh_giong:
            doc_giong(lenh_giong, c["loi"], am)
            dai = thoi_luong(am) + 0.3
            vao_am = ["-i", str(am)]
        else:
            dai = max(2.0, len(c["loi"].split()) / 3)
            vao_am = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        if c.get("anh"):
            vao_hinh = ["-loop", "1", "-i", str((goc / c["anh"]).resolve())]
        else:
            vao_hinh = ["-f", "lavfi", "-i", f"color=c=0x14213d:s={W}x{H}"]
        # Phụ đề là ảnh PNG vẽ bằng Pillow để không phải lo phông chữ trong ffmpeg.
        chu = ra / f"chu-{i:02}.png"
        ve_chu(c["loi"], chu)
        loc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,"
               f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x14213d,setsar=1[n];[n][2:v]overlay=0:0,format=yuv420p[v];"
               f"[1:a]apad[a]")
        mp4 = ra / f"canh-{i:02}.mp4"
        chay_lenh(["ffmpeg", "-y", "-v", "error", *vao_hinh, *vao_am, "-i", str(chu), "-filter_complex", loc,
                   "-map", "[v]", "-map", "[a]", "-t", f"{dai:.2f}", "-r", str(FPS), "-c:v", "libx264", "-crf", "20",
                   "-c:a", "aac", "-ar", "48000", "-ac", "2", str(mp4)])
        doan.append(mp4)
    ds = ra / "ds.txt"
    ds.write_text("".join(f"file '{p.name}'\n" for p in doan), "utf-8")
    video = ra / "video.mp4"
    am_luong = ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"] if lenh_giong else []
    chay_lenh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(ds), "-c:v", "copy",
               *am_luong, "-c:a", "aac", "-ar", "48000", "-movflags", "+faststart", str(video)])
    return video


def ve_chu(chu, out):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for ten in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            font = ImageFont.truetype(ten, 60)
            break
        except OSError:
            continue
    else:
        font = ImageFont.load_default(60)
    dong = [""]
    for tu in chu.split():
        thu = (dong[-1] + " " + tu).strip()
        if d.textlength(thu, font=font) > W - 160 and dong[-1]:
            dong.append(tu)
        else:
            dong[-1] = thu
    y = 1500
    d.rounded_rectangle([40, y - 30, W - 40, y + 80 * len(dong) + 20], 28, fill=(0, 0, 0, 170))
    for i, t in enumerate(dong):
        d.text((W / 2, y + 80 * i), t, font=font, fill="white", anchor="ma")
    img.save(out)


# ---------- kiểm ----------
def kiem(video, co_giong):
    j = json.loads(chay_lenh(["ffprobe", "-v", "error", "-show_entries",
                              "format=duration,size:stream=width,height,codec_type", "-of", "json", str(video)]).stdout)
    loi = []
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), {})
    if (v.get("width"), v.get("height")) != (W, H):
        loi.append(f"khung {v.get('width')}x{v.get('height')}, cần {W}x{H}")
    if not any(s["codec_type"] == "audio" for s in j["streams"]):
        loi.append("không có tiếng")
    if float(j["format"]["duration"]) > 60:
        loi.append("dài quá 60 giây")
    if int(j["format"]["size"]) > 15 * 1024 * 1024:
        loi.append("nặng quá 15 MB")
    if co_giong:
        r = chay_lenh(["ffmpeg", "-hide_banner", "-i", str(video), "-af", "ebur128", "-f", "null", "-"])
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
        if not m or abs(float(m[-1]) + 14) > 1.5:
            loi.append(f"âm lượng {m[-1] if m else '?'} LUFS, cần khoảng -14")
    return loi


def main(argv=None):
    ap = argparse.ArgumentParser(description="Xưởng video dọc tự vận hành")
    ap.add_argument("lenh", choices=["chay", "hoc", "xem"])
    ap.add_argument("--de-tai", type=Path, default=Path("vi-du/de-tai.json"))
    ap.add_argument("--kho", type=Path, default=Path("kho"), help="nơi lưu trạng thái và video")
    ap.add_argument("--giong", help='lệnh đọc giọng, có {chu} và {ra}, vd: espeak-ng -v vi -w {ra} "{chu}"')
    ap.add_argument("--so-lieu", type=Path, help="CSV cột ma,luot_xem (cho lệnh hoc)")
    a = ap.parse_args(argv)

    de_tai = doc_json(a.de_tai, [])
    tt_path = a.kho / "trang-thai.json"
    tt = doc_json(tt_path, {"da_lam": [], "so_lieu": {}, "hang_dang": []})

    if a.lenh == "hoc":
        nhom = {d["ma"]: d["nhom"] for d in de_tai}
        with a.so_lieu.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r["ma"] in nhom:
                    tt["so_lieu"][r["ma"]] = {"nhom": nhom[r["ma"]], "luot_xem": int(r["luot_xem"])}
        ghi_json(tt_path, tt)
    if a.lenh in ("hoc", "xem"):
        for k, v in sorted(diem_nhom(tt["so_lieu"]).items(), key=lambda x: -x[1]):
            print(f"{k}: {v:.0f} lượt xem/video")
        print(f"Chờ đăng: {len(tt['hang_dang'])}")
        return 0

    de = chon(de_tai, set(tt["da_lam"]), tt["so_lieu"])
    if not de:
        print("Hết đề tài. Thêm vào tệp đề tài.")
        return 0
    if not re.fullmatch(r"[\w-]+", de["ma"]):
        raise SystemExit("mã đề tài chỉ gồm chữ, số, gạch ngang")
    video = dung(de, a.de_tai.parent, a.kho / de["ma"], a.giong)
    loi = kiem(video, bool(a.giong))
    if loi:
        print("KHÔNG ĐẠT: " + "; ".join(loi))
        return 1
    tt["da_lam"].append(de["ma"])
    tt["hang_dang"].append({"ma": de["ma"], "video": str(video), "caption": de.get("caption", ""),
                            "luc": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    ghi_json(tt_path, tt)
    print(f"Đạt: {video} đã vào hàng chờ đăng")
    return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    sys.exit(main())
