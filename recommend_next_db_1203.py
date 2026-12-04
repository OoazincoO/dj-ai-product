# DJ AI 产品 · 推荐原型 v1：改为从 SQLite 读数（逻辑与 v0 完全一致，只换数据源）
# 用法（在 dj_library.db 所在文件夹里跑）：
#   py -3.12 recommend_next_db_1203.py "Cold Heart"
#   py -3.12 recommend_next_db_1203.py "Cold Heart" --db dj_library.db
# 与 v0 的唯一区别：不再读 csv，改读 dj_library.db 的 tracks 表，
# Camelot 码直接用入库时存好的 camelot 列（不再现场换算）。
# 硬门槛与打分公式不变（需求文档 §7.3）：BPM 差 ≤6、Camelot 相容、估算调性候选扣 10 分。
import argparse
import sqlite3
import sys


def camelot_compatible(a, b):
    if a is None or b is None:
        return None
    if a == b:
        return "同码（同调）"
    num_a, let_a = int(a[:-1]), a[-1]
    num_b, let_b = int(b[:-1]), b[-1]
    if num_a == num_b:
        return "相对大小调"
    if let_a == let_b and (num_a - num_b) % 12 in (1, 11):
        return "相邻调"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", help="当前歌名的一部分，如 Cold Heart")
    ap.add_argument("--db", default="dj_library.db")
    args = ap.parse_args()

    try:
        con = sqlite3.connect(args.db)
        con.row_factory = sqlite3.Row
        tracks = [dict(r) for r in con.execute("SELECT * FROM tracks")]
        con.close()
    except sqlite3.Error:
        print(f"打不开 {args.db}：先跑 import_to_db_1203.py 入库。")
        sys.exit(1)
    if not tracks:
        print("库里是空的：先跑 import_to_db_1203.py 入库。")
        sys.exit(1)

    q = args.query.lower()
    hits = [t for t in tracks if q in t["file_name"].lower()]
    if not hits:
        print(f"库里没找到歌名包含「{args.query}」的歌。换个关键词试试。")
        sys.exit(1)
    if len(hits) > 1:
        print(f"「{args.query}」匹配到 {len(hits)} 首，先用第一首：")
        for h in hits:
            print(f"  - {h['file_name']}")
    cur = hits[0]
    print(f"\n当前：{cur['file_name']}")
    print(f"  BPM {cur['bpm']}（{cur['bpm_source']}）| 调性 {cur['key_text']}"
          f"（{cur['key_source']}）| Camelot {cur['camelot']} | 能量 {cur['energy']:.4f}")
    if cur["key_source"] != "tag":
        print("  ⚠ 当前歌的调性来自估算（不可靠），下面的推荐仅供参考。")

    results = []
    for t in tracks:
        if t["id"] == cur["id"]:
            continue
        bpm_diff = abs(t["bpm"] - cur["bpm"])
        if bpm_diff > 6:
            continue
        rel = camelot_compatible(cur["camelot"], t["camelot"])
        if rel is None:
            continue
        energy_diff = abs(t["energy"] - cur["energy"])
        score = 100 - bpm_diff * 6 - energy_diff * 120
        score += 35 if t["camelot"] == cur["camelot"] else 25
        low_conf = t["key_source"] != "tag"
        if low_conf:
            score -= 10
        results.append((score, bpm_diff, rel, energy_diff, low_conf, t))
    results.sort(key=lambda x: -x[0])

    if not results:
        print("\n没有找到同时满足 BPM 差 ≤6 且调性相容的下一首。")
        return
    print("\n下一首推荐 Top 3：")
    for i, (score, bd, rel, ed, low_conf, t) in enumerate(results[:3], 1):
        warn = "（调性为估算，低置信）" if low_conf else ""
        print(f"{i}. {t['file_name']}{warn}")
        print(f"   BPM {t['bpm']}（差 {bd:.1f}）| {t['key_text']} / Camelot {t['camelot']}"
              f"（{rel}）| 能量差 {ed:.3f} | 总分 {score:.1f}")


if __name__ == "__main__":
    main()
