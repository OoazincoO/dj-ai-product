# DJ AI 产品 · 阶段二第一步：特征表入库（csv → SQLite）
# 用法（在 dj_library_features.csv 所在文件夹里跑）：
#   py -3.12 import_to_db_1203.py
#   py -3.12 import_to_db_1203.py --csv dj_library_features.csv --db dj_library.db
# 做什么：
#   1) 建库建表 tracks / scan_log（表结构按需求文档 §6.3 的阶段二简化版）
#   2) 逐行导入 csv，按 file_name 唯一去重：重复导入不增行（INSERT OR IGNORE）
#   3) 入库时由 key 换算 Camelot 码存入 camelot 列
#   4) 写一条 import 记录到 scan_log
#   5) 最后自验并打印：总行数 / 标签调性数与覆盖率 / Cold Heart 那行
# 注意：csv 里只有文件名、没有完整路径与文件指纹，path/file_size/mtime 先留空，
# 等产品版扫描器直接入库时再补齐——这是已知的阶段二简化，不冒充完整版。
import argparse
import csv
import sqlite3
import sys
from datetime import datetime

FLAT2SHARP = {"Bb": "A#", "Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#"}
CAMELOT_MAJOR = {"B": "1B", "F#": "2B", "C#": "3B", "G#": "4B", "D#": "5B",
                 "A#": "6B", "F": "7B", "C": "8B", "G": "9B", "D": "10B",
                 "A": "11B", "E": "12B"}
CAMELOT_MINOR = {"G#": "1A", "D#": "2A", "A#": "3A", "F": "4A", "C": "5A",
                 "G": "6A", "D": "7A", "A": "8A", "E": "9A", "B": "10A",
                 "F#": "11A", "C#": "12A"}


def camelot(key_text):
    import re
    m = re.match(r"^(0?[1-9]|1[0-2])([AB])\s+(major|minor)$", (key_text or "").strip())
    if m:  # 旧表里可能有「05B major」这种 Camelot 码拼法，直接取码
        return f"{int(m.group(1))}{m.group(2)}"
    try:
        root, mode = key_text.strip().split()
    except (ValueError, AttributeError):
        return None
    root = FLAT2SHARP.get(root, root)
    return (CAMELOT_MINOR if mode == "minor" else CAMELOT_MAJOR).get(root)


SCHEMA = """
CREATE TABLE IF NOT EXISTS tracks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name   TEXT UNIQUE NOT NULL,
    path        TEXT,
    duration_s  REAL,
    bpm         REAL,
    bpm_source  TEXT,
    key_text    TEXT,
    key_source  TEXT,
    camelot     TEXT,
    energy      REAL,
    imported_at TEXT
);
CREATE TABLE IF NOT EXISTS scan_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    imported_at  TEXT,
    csv_file     TEXT,
    rows_in_csv  INTEGER,
    rows_in_db   INTEGER,
    tag_key_count INTEGER
);
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="dj_library_features.csv")
    ap.add_argument("--db", default="dj_library.db")
    args = ap.parse_args()

    try:
        with open(args.csv, encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
    except FileNotFoundError:
        print(f"找不到 {args.csv}：确认你在放着这张表的文件夹里跑。")
        sys.exit(1)
    if not rows:
        print(f"{args.csv} 里没有数据行，先跑特征提取生成全库表再入库。")
        sys.exit(1)

    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(args.db)
    con.executescript(SCHEMA)
    before = con.execute("SELECT COUNT(*) FROM tracks").fetchone()[0]
    inserted = 0
    for r in rows:
        cur = con.execute(
            """INSERT OR IGNORE INTO tracks
               (file_name, duration_s, bpm, bpm_source, key_text, key_source,
                camelot, energy, imported_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (r["file"], float(r["duration_s"]), float(r["bpm"]), r["bpm_source"],
             r["key"], r["key_source"], camelot(r["key"]), float(r["energy"]), now),
        )
        inserted += cur.rowcount
    total, tag_keys = con.execute(
        "SELECT COUNT(*), SUM(key_source='tag') FROM tracks").fetchone()
    con.execute(
        "INSERT INTO scan_log (imported_at, csv_file, rows_in_csv, rows_in_db, tag_key_count)"
        " VALUES (?, ?, ?, ?, ?)",
        (now, args.csv, len(rows), total, tag_keys))
    con.commit()

    print(f"入库完成：{args.db}")
    print(f"  csv 数据行：{len(rows)}")
    print(f"  本次新插入：{inserted}（导入前库里 {before} 行，重复行已自动跳过）")
    print(f"  库内总行数：{total}")
    print(f"  调性来自标签：{tag_keys} 首，覆盖率 {tag_keys / total * 100:.1f}%")
    row = con.execute(
        "SELECT file_name, bpm, bpm_source, key_text, key_source, camelot, energy"
        " FROM tracks WHERE file_name LIKE '%Cold Heart%'").fetchone()
    if row:
        print(f"  抽查 Cold Heart：{row}")
    con.close()
    print("自验口径：总行数应 = 128、覆盖率应 = 97.7%；再跑一次本脚本，总行数应不变。")


if __name__ == "__main__":
    main()
