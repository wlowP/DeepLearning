"""
下载并清洗 enwik9 数据集为纯英文小写文本, 等价于 wikifil.pl脚本, 并导出指定大小的轻量版本
"""
import html
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

DATA_DIR = Path("./data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

URL = "http://mattmahoney.net/dc/enwik9.zip"
ZIP_PATH = DATA_DIR / "enwik9.zip"
RAW_PATH = DATA_DIR / "enwik9"
OUT_PATH = DATA_DIR / "fil9"

# 轻量版本目标大小 (单位：MB), 可直接修改此处, 或在运行时传参覆盖 (如 %run prepare_enwik9_2.py 20)
LIGHT_SIZE_MB = int(sys.argv[1]) if len(sys.argv) > 1 else 30
LIGHT_PATH = DATA_DIR / f"fil9_{LIGHT_SIZE_MB}MB"

# 1. 下载并解压 enwik9
if not RAW_PATH.exists():
    if not ZIP_PATH.exists():
        print("正在下载 enwik9.zip ...")
        urllib.request.urlretrieve(URL, ZIP_PATH)
    print("正在解压 enwik9.zip ...")
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        zf.extractall(DATA_DIR)
else:
    print("原始文件已存在:", RAW_PATH)

# 2. 流式清洗为纯英文小写文本 (等价 wikifil.pl)
DIGIT_TRANS = str.maketrans({
    "0": " zero ", "1": " one ", "2": " two ", "3": " three ", "4": " four ",
    "5": " five ", "6": " six ", "7": " seven ", "8": " eight ", "9": " nine ",
})
REF_RE = re.compile(r"<ref[^<]*</ref>")
TAG_RE = re.compile(r"<[^>]*>")
URL_RE = re.compile(r"\[https?:[^\] ]*")
IMG_ATTR_RE = re.compile(r"\|(?:thumb|left|right|\d+px)")
IMG_LINK_RE = re.compile(r"\[\[image:[^\[\]]*\|")
CAT_RE = re.compile(r"\[\[category:([^|\]]*)[^\]]*\]\]")
INTERWIKI_RE = re.compile(r"\[\[[a-z\-]*:[^\]]*\]\]")
PIPE_LINK_RE = re.compile(r"\[\[[^|\]]*\|")
TEMPLATE_RE = re.compile(r"\{\{[^}]*\}\}")
BRACE_RE = re.compile(r"\{[^}]*\}")
ENTITY_RE = re.compile(r"&[^;]*;")
NON_ALPHA_RE = re.compile(r"[^a-z]+")


def clean_line(text: str) -> str:
    text = text.lower()
    if "&" in text:
        text = html.unescape(text)
    if "<" in text:
        text = REF_RE.sub(" ", text)
        text = TAG_RE.sub(" ", text)
    if "[" in text:
        text = URL_RE.sub("[", text)
        text = IMG_ATTR_RE.sub("", text)
        text = IMG_LINK_RE.sub("", text)
        text = CAT_RE.sub(r"[[\1]]", text)
        text = INTERWIKI_RE.sub("", text)
        text = PIPE_LINK_RE.sub("[[", text)
    if "{" in text:
        text = TEMPLATE_RE.sub(" ", text)
        text = BRACE_RE.sub(" ", text)
    if "&" in text:
        text = ENTITY_RE.sub(" ", text)
    text = text.translate(DIGIT_TRANS)
    return NON_ALPHA_RE.sub(" ", text).strip()


if not OUT_PATH.exists():
    print("正在清洗数据 -> ./data/fil9 ...")
    in_text = False
    with open(RAW_PATH, "rb") as fin, open(OUT_PATH, "w", encoding="utf-8", buffering=1024 * 1024) as fout:
        for raw_line in fin:
            line = raw_line.decode("utf-8", errors="ignore")
            if not in_text:
                idx = line.find("<text")
                if idx == -1:
                    continue
                gt = line.find(">", idx)
                if gt == -1 or line[gt - 1] == "/":
                    continue
                in_text = True
                line = line[gt + 1:]

            if line.lstrip().lower().startswith("#redirect"):
                in_text = False
                continue

            end_idx = line.find("</text>")
            if end_idx != -1:
                line = line[:end_idx]
                in_text = False

            cleaned = clean_line(line)
            if cleaned:
                fout.write(" " + cleaned)
    print("完成！清洗后的文件位于:", OUT_PATH)
else:
    print("清洗后的文件已存在:", OUT_PATH)

# 3. 导出指定大小的轻量版本 (按完整词边界截断, 避免末尾残留半个单词)
if LIGHT_SIZE_MB > 0:
    if not LIGHT_PATH.exists():
        target_bytes = LIGHT_SIZE_MB * 1024 * 1024
        with open(OUT_PATH, "rb") as fin:
            chunk = fin.read(target_bytes)
        if len(chunk) == target_bytes:
            last_space = chunk.rfind(b" ")
            if last_space != -1:
                chunk = chunk[:last_space]
        with open(LIGHT_PATH, "wb") as fout:
            fout.write(chunk)
        print(f"已导出轻量版本: {LIGHT_PATH} ({len(chunk) / (1024 * 1024):.2f} MB)")
    else:
        print("轻量版本已存在:", LIGHT_PATH)