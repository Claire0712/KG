#!/usr/bin/env python3
"""
check_overlap.py

功能：逐行扫描 `data/data.json`（大文件），与实体列表 `data/ner_merged.json` 中的 `name` 字段做匹配，
并将匹配结果保存到 `results/matched_names.json`（完整记录）和
`results/matched_names_summary.csv`（摘要：每个 ner 名称的匹配次数与示例）。

主要用途：
- 快速判断外部大规模三元组（或 DBpedia 导出）中，哪些值与本地 NER 实体集合重合；
- 生成可供人工审查或后续合并/链接的候选映射。

使用方法：
1) 在项目根目录确保 data 文件夹包含 `data.json` 与 `ner_merged.json`；
2) 在终端（建议在 `static` conda 环境）运行：
     conda activate static
     python ./check_overlap.py

输出：
- 控制台会打印扫描统计及示例匹配；
- 结果会写入 `results/matched_names.json` 和 `results/matched_names_summary.csv`。

注意事项：
- 脚本以行为单位用正则提取 `value`（和可选的 `type` 字段），对超大文件进行了流式扫描，
    可能需要几分钟；若需要更精确解析，可将正则替换为逐行 `json.loads` 解析（会稍慢）；
- `normalize()` 做了基本规范化（下划线→空格、URL 解码、小写等），可按需增强为去标点/Unicode 规范化/模糊匹配。
"""
import json, re, sys, os, csv
from urllib.parse import unquote

NER_PATH = "data/ner_merged.json"
DATA_PATH = "data/data.json"
# 限制示例输出/匹配数量，应为整数
MATCH_LIMIT_SAMPLE = 10000

# 匹配行中 type 字段的正则，用于区分 URI / literal 等
TYPE_RE = re.compile(r'"type"\s*:\s*"([^"]+)"', re.IGNORECASE)

def normalize(string):
    s = string.strip()
    s = s.replace("_", " ")
    s = unquote(s)
    s = re.sub(r"\s+", " ", s)
    return s.lower()

# load ner names
with open(NER_PATH, encoding="utf-8") as f:
    ner = json.load(f)
ner_names = set(normalize(item.get("name","")) for item in ner if item.get("name"))

# stream-scan data.json for "value" fields and match
value_re = re.compile(r'"value"\s*:\s*"([^"]+)"')
matches = {}
lines = 0
with open(DATA_PATH, encoding="utf-8", errors="ignore") as f:
    for line in f:
        lines += 1
        m = value_re.search(line)
        if not m:
            continue
        v = m.group(1)
        # consider literal value and URI tail
        cand1 = normalize(v)
        # 尝试读取同一行的 type 字段以判断 value 的类型（若有）
        type_m = TYPE_RE.search(line)
        value_type = type_m.group(1).lower() if type_m else None

        if cand1 in ner_names:
            matches.setdefault(cand1, []).append((value_type or "literal", line.strip()))
            # 达到匹配上限则停止扫描
            if len(matches) >= MATCH_LIMIT_SAMPLE:
                break
            continue

        # 若 value 看起来像 URI，额外尝试从 URI 尾部匹配实体名
        if v.startswith("http://") or v.startswith("https://") or (value_type and "uri" in value_type):
            tail = v.split("/")[-1]
            tail_norm = normalize(tail)
            if tail_norm in ner_names:
                matches.setdefault(tail_norm, []).append((value_type or "uri", v))
        # small optimization: early stop not used; we want counts

# report
print(f"scanned lines (approx): {lines}")
print(f"ner total names: {len(ner_names)}")
print(f"matched distinct names: {len(matches)}")
if matches:
    print("示例匹配（最多显示20）：")
    cnt = 0
    for name, occ in list(matches.items())[:MATCH_LIMIT_SAMPLE]:
        print(f"- {name!r}  occurrences: {len(occ)}  example: {occ[0]}")
        cnt += 1

# 保存匹配结果到 results 文件夹（JSON + CSV 汇总）
os.makedirs("results", exist_ok=True)
json_path = os.path.join("results", "matched_names.json")
csv_path = os.path.join("results", "matched_names_summary.csv")

# 将 matches 中的 tuple 转为普通列表以便 JSON 序列化
serializable_matches = {k: [list(x) for x in v] for k, v in matches.items()}
with open(json_path, "w", encoding="utf-8") as jf:
    json.dump(serializable_matches, jf, ensure_ascii=False, indent=2)

# 写入 CSV 摘要：name, count, example_type, example_value
with open(csv_path, "w", encoding="utf-8", newline="") as cf:
    writer = csv.writer(cf)
    writer.writerow(["ner_name", "match_count", "example_type", "example_value"])
    for name, occ in matches.items():
        example = occ[0] if occ else [None, None]
        # 如果 example 是 (type, value) 或类似结构
        if isinstance(example, (list, tuple)) and len(example) >= 2:
            writer.writerow([name, len(occ), example[0], example[1]])
        else:
            writer.writerow([name, len(occ), "", str(example)])

print(f"已将完整匹配结果保存为：{json_path}")
print(f"已将匹配摘要保存为：{csv_path}")

