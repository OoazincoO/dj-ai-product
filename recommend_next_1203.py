# DJ AI 产品 · 推荐原型 v0：给一首歌，推荐下一首 Top 3
# 用法（在 dj_library_features.csv 所在文件夹里跑）：
#   py -3.12 recommend_next_1203.py "Cold Heart"
#   py -3.12 recommend_next_1203.py "Espresso" --top 5
# 规则（v0，先跑通规则版，不上模型）：
#   1) BPM 差越小越好（硬门槛：差 >6 的直接淘汰，混音时对不上拍）
#   2) 调性按 Camelot 轮盘判相容：同码 / 相对大小调 / 相邻码 = 相容
#      只对 key_source=tag 的调性做强判断；estimate 的标低置信
#   3) 能量差越小越好（下一首先求稳接，不突然炸也不突然泄）
# 分数 = 100 - BPM差*6 - 能量差*120 + 调性加分（相容 +25 / 同码 +10 额外）
import argparse
import csv
import sys

# 音名归一：把降号换成等音升号，方便查表
FLAT2SHARP = {"Bb": "A#", "Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#"}

CAMELOT_MAJOR = {  # 大调 = B 列
    "B": "1B", "F#": "2B", "C#": "3B", "G#": "4B", "D#": "5B", "A#": "6B",
    "F": "7B", "C": "8B", "G": "9B", "D": "10B", "A": "11B", "E": "12B",
}
CAMELOT_MINOR = {  # 小调 = A 列
    "G#": "1A", "D#": "2A", "A#": "3A", "F": "4A", "C": "5A", "G": "6A",
    "D": "7A", "A": "8A", "E": "9A", "B": "10A", "F#": "11A", "C#": "12A",
}


def camelot(key_text):
    """'Bb minor' -> '3A'；'G major' -> '9B'；认不出返回 None。"""
    try:
        root, mode = key_text.strip().split()
    except ValueError:
        return None
    root = FLAT2SHARP.get(root, root)
    table = CAMELOT_MINOR if mode == "minor" else CAMELOT_MAJOR
    return table.get(root)


def key_relation(code_a, code_b):
    """返回 (关系说明, 加分)。Camelot 相容规则：同码、相对大小调、同字母相邻码。"""
    if not code_a or not code_b:
        return "调性未知", 0
    if code_a == code_b:
        return "同调（同 Camelot 码）", 35
    num_a, let_a = int(code_a[:-1]), code_a[-1]
    num_b, let_b = int(code_b[:-1]), code_b[-1]
    if num_a == num_b:
        return "相对大小调", 25
    if let_a == let_b and (num_a - num_b) % 12 in (1, 11):
        return "相邻调（Camelot 相邻码）", 25
    return "调性不相容", -30


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("song", help="当前这首歌的名字（文件名里的一段就行，模糊匹配）")
    ap.add_argument("--csv", default="dj_library_features.csv")
    ap.add_argument("--top", type=int, default=3)
    args = ap.parse_args()

    with open(args.csv, encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["bpm"] = float(r["bpm"])
        r["energy"] = float(r["energy"])
        r["code"] = camelot(r["key"])

    hits = [r for r in rows if args.song.lower() in r["file"].lower()]
    if not hits:
        print(f"曲库里没找到带「{args.song}」的歌，换个关键词试试。")
        sys.exit(1)
    cur = hits[0]
    print(f"当前：{cur['file']}")
    print(f"  BPM {cur['bpm']}｜调性 {cur['key']}（{cur['key_source']}，Camelot {cur['code']}）｜能量 {cur['energy']}")
    print()

    scored = []
    for r in rows:
        if r is cur:
            continue
        bpm_diff = abs(r["bpm"] - cur["bpm"])
        if bpm_diff > 6:
            continue
        energy_diff = abs(r["energy"] - cur["energy"])
        relation, bonus = key_relation(cur["code"], r["code"])
        if bonus < 0:
            continue  # v0 只推调性相容的
        score = 100 - bpm_diff * 6 - energy_diff * 120 + bonus
        if r["key_source"] != "tag":
            score -= 10  # 估算调性，降权并在输出里标明
        scored.append((score, bpm_diff, energy_diff, relation, r))

    scored.sort(reverse=True, key=lambda x: x[0])
    if not scored:
        print("没有同时满足 BPM 差 ≤6 且调性相容的候选——这首在库里比较孤。")
        return
    print(f"下一首候选 Top {min(args.top, len(scored))}：")
    for i, (score, bpm_diff, energy_diff, relation, r) in enumerate(scored[: args.top], 1):
        conf = "" if r["key_source"] == "tag" else "（调性为估算，低置信）"
        print(f"{i}. {r['file']}")
        print(f"   BPM {r['bpm']}（差 {bpm_diff:.1f}）｜{r['key']} Camelot {r['code']}，{relation}｜能量 {r['energy']}（差 {energy_diff:.3f}）｜总分 {score:.1f}{conf}")


if __name__ == "__main__":
    main()
