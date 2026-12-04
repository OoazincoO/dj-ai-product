# DJ AI 产品 · 第一步：曲库音频特征提取（最小起步版）
# 用法：
#   pip install librosa soundfile
#   python dj_feature_extract.py "你的曲库文件夹"        # 默认在当前目录下找 music/ 文件夹
#   python dj_feature_extract.py "D:/DJ音乐" --limit 5   # 先拿 5 首试跑
# 产出：同目录下的 dj_library_features.csv，每行一首歌：
#   文件名 / 时长(秒) / BPM / 调性(key, 估算) / 能量(均方根响度)
# 注意：这只是特征提取的起步验证，不做推荐、不写数据库；
# 跑通 5 首、数字看着合理（BPM 在 60~180 之间、调性不全是同一个），
# 这一步就算过关，再往下接曲库数据库和推荐引擎。
import argparse
import csv
import os
import sys

SUPPORTED = (".mp3", ".wav", ".flac", ".m4a", ".ogg")


def read_tags(path):
    """读文件内嵌标签里的 key / bpm（有就优先用，来源比音频估算可靠）。
    返回 (key, bpm)，没有的字段为 None。"""
    try:
        from mutagen import File as MutagenFile
    except ImportError:
        return None, None
    try:
        audio = MutagenFile(path)
        if audio is None or not getattr(audio, "tags", None):
            return None, None
        tags = {str(k).lower(): v for k, v in audio.tags.items()}

        def first(name):
            v = tags.get(name)
            if v is None:
                return None
            try:
                return str(v[0]).strip()
            except Exception:
                return str(v).strip()

        raw_key = first("key") or first("initialkey") or first("initial key")
        key = None
        if raw_key:
            import re
            camelot_map = {
                "1B": "B major", "2B": "F# major", "3B": "Db major", "4B": "Ab major",
                "5B": "Eb major", "6B": "Bb major", "7B": "F major", "8B": "C major",
                "9B": "G major", "10B": "D major", "11B": "A major", "12B": "E major",
                "1A": "Ab minor", "2A": "Eb minor", "3A": "Bb minor", "4A": "F minor",
                "5A": "C minor", "6A": "G minor", "7A": "D minor", "8A": "A minor",
                "9A": "E minor", "10A": "B minor", "11A": "F# minor", "12A": "C# minor",
            }
            m = re.fullmatch(r"(0?[1-9]|1[0-2])([ABab])", raw_key.strip())
            if m:
                # 个别标签直接写 Camelot 码（如 05B、9A）→ 解码成标准调性名
                key = camelot_map[f"{int(m.group(1))}{m.group(2).upper()}"]
            # 标签写法如 Bbm / Bm / G / F#m，统一成 "Bb minor" 这种全称
            elif raw_key.endswith("m") and not raw_key.endswith("maj"):
                key = f"{raw_key[:-1]} minor"
            else:
                key = f"{raw_key} major"
        raw_bpm = first("bpm") or first("tbpm")
        bpm = None
        if raw_bpm:
            try:
                bpm = round(float(raw_bpm), 1)
            except ValueError:
                bpm = None
        return key, bpm
    except Exception:
        return None, None


def analyse(path):
    import librosa
    import numpy as np

    y, sr = librosa.load(path, sr=22050, mono=True)
    duration = len(y) / sr
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    # librosa 新版 tempo 是数组（不是单个数字），直接 float() 会报
    # "only 0-dimensional arrays can be converted to Python scalars"
    bpm = round(float(np.asarray(tempo).reshape(-1)[0]), 1)
    # 能量：均方根响度，越大越“炸”
    energy = round(float(np.sqrt(np.mean(y ** 2))), 4)
    # 调性：Krumhansl-Schmuckler 模板匹配——把 12 维 chroma 均值
    # 与 24 个调（12 大调 + 12 小调）的听感模板逐个算相关，取最高分。
    # v2 的“最强音级”法不分大小调、已验出不可靠，v3 起改用此法。
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    profile_major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09,
                              2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    profile_minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53,
                              2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    chroma_mean = chroma.mean(axis=1)
    best_name, best_score = None, -2.0
    for i in range(12):
        for mode, profile in (("major", profile_major), ("minor", profile_minor)):
            score = float(np.corrcoef(chroma_mean, np.roll(profile, i))[0, 1])
            if score > best_score:
                best_name, best_score = f"{names[i]} {mode}", score
    key = best_name
    # v4：标签优先。标签里有 key/bpm 就用标签的（并注明来源），
    # 没有才用上面的音频估算（key 估算已验不可靠，来源列会写明 estimate）。
    tag_key, tag_bpm = read_tags(path)
    bpm_source = "tag" if tag_bpm else "estimate"
    if tag_bpm:
        bpm = tag_bpm
    key_source = "tag" if tag_key else "estimate"
    if tag_key:
        key = tag_key
    return {"file": os.path.basename(path), "duration_s": round(duration, 1),
            "bpm": bpm, "bpm_source": bpm_source,
            "key": key, "key_source": key_source, "energy": energy}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default="music")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    if not os.path.isdir(args.folder):
        print(f"找不到文件夹：{args.folder}，先建一个 music 文件夹、放几首歌进去再跑。")
        sys.exit(1)
    files = [os.path.join(args.folder, f) for f in sorted(os.listdir(args.folder))
             if f.lower().endswith(SUPPORTED)]
    if args.limit:
        files = files[: args.limit]
    if not files:
        print(f"{args.folder} 里没有音频文件（支持 mp3/wav/flac/m4a/ogg）。")
        sys.exit(1)
    out = "dj_library_features.csv"
    ok_count = 0
    tag_key_count = 0
    with open(out, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "duration_s", "bpm", "bpm_source", "key", "key_source", "energy"])
        w.writeheader()
        for f in files:
            try:
                row = analyse(f)
            except Exception as e:  # 单首歌失败不中断整批，只记下来
                print(f"跳过 {f}：{e}")
                continue
            w.writerow(row)
            ok_count += 1
            if row["key_source"] == "tag":
                tag_key_count += 1
            print(row)
    print(f"\n完成：{out}，成功 {ok_count} 首，跳过 {len(files) - ok_count} 首（共尝试 {len(files)} 首）。")
    print(f"其中调性来自文件标签（可靠）的有 {tag_key_count} 首，其余为音频估算（仅供参考）。")


if __name__ == "__main__":
    main()
