#!/usr/bin/env python3
"""
综合分析data/data.json和data/relation.json中的关系类型
比较两个文件中的关系，找出联系和映射
"""

import json
from collections import Counter
import os


def analyze_data_json(file_path):
    """
    分析data.json中的谓词(predicate)

    Args:
        file_path: data.json文件路径

    Returns:
        predicate_counter: Counter对象，包含谓词统计
        total_count: 总数
    """
    print(f"正在分析 {file_path}...")
    print(f"文件大小: {os.path.getsize(file_path) / (1024*1024):.2f} MB")

    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"总共有 {len(data)} 个三元组")

    # 提取所有p值的value
    predicates = [triple['p']['value'] for triple in data if 'p' in triple and 'value' in triple['p']]
    predicate_counter = Counter(predicates)

    return predicate_counter, len(predicates)


def analyze_relation_json(file_path):
    """
    分析relation.json中的关系类型

    Args:
        file_path: relation.json文件路径

    Returns:
        relation_counter: Counter对象，包含关系统计
        total_count: 总数
    """
    print(f"\n正在分析 {file_path}...")
    print(f"文件大小: {os.path.getsize(file_path) / (1024*1024):.2f} MB")

    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"总共有 {len(data)} 个三元组")

    # 提取所有relation值
    relations = [triple['relation'] for triple in data if 'relation' in triple]
    relation_counter = Counter(relations)

    return relation_counter, len(relations)


def extract_relation_name_from_uri(uri):
    """
    从URI中提取关系名称

    Args:
        uri: 完整的URI

    Returns:
        关系名称
    """
    # 提取URI最后一部分
    if '/' in uri:
        return uri.split('/')[-1]
    elif '#' in uri:
        return uri.split('#')[-1]
    return uri


def print_relation_statistics(relation_counter, total_count, title):
    """
    打印关系统计信息

    Args:
        relation_counter: Counter对象
        total_count: 总数
        title: 标题
    """
    print("\n" + "=" * 120)
    print(f"{title}")
    print("=" * 120)
    print(f"{'排名':<6} {'出现次数':<12} {'频率':<12} {'百分比':<12} {'关系'}")
    print("-" * 120)

    for idx, (relation, count) in enumerate(relation_counter.most_common(), 1):
        frequency = count / total_count
        percentage = frequency * 100
        print(f"{idx:<6} {count:<12} {frequency:<12.6f} {percentage:<11.2f}% {relation}")

    print("-" * 120)
    print(f"总计: {total_count} 个关系实例")
    print(f"不同的关系类型数量: {len(relation_counter)}")
    print("=" * 120)


def find_potential_mappings(predicate_counter, relation_counter):
    """
    尝试找出data.json中的谓词和relation.json中的关系之间的潜在映射

    Args:
        predicate_counter: data.json的谓词Counter
        relation_counter: relation.json的关系Counter

    Returns:
        映射字典
    """
    print("\n" + "=" * 120)
    print("尝试找出潜在的关系映射")
    print("=" * 120)

    # 提取URI中的关系名称
    predicate_names = {}
    for uri in predicate_counter.keys():
        name = extract_relation_name_from_uri(uri)
        if name not in predicate_names:
            predicate_names[name] = []
        predicate_names[name].append(uri)

    # 找出可能的映射
    mappings = {}
    relation_set = set(relation_counter.keys())

    print("\n基于名称匹配的潜在映射:")
    print("-" * 120)

    for relation in relation_set:
        if relation in predicate_names:
            mappings[relation] = predicate_names[relation]
            print(f"\n关系: '{relation}'")
            print(f"  在relation.json中出现: {relation_counter[relation]} 次")
            print(f"  可能对应的URI:")
            for uri in predicate_names[relation]:
                print(f"    - {uri} (出现 {predicate_counter[uri]} 次)")

    if not mappings:
        print("\n未找到直接的名称匹配。")
        print("\n这可能意味着:")
        print("1. 两个文件来自不同的知识图谱或数据集")
        print("2. relation.json使用的是自定义的关系名称")
        print("3. data.json使用的是标准本体(如DBpedia)的URI")

    return mappings


def compare_statistics(predicate_counter, relation_counter):
    """
    比较两个文件的统计特征

    Args:
        predicate_counter: data.json的谓词Counter
        relation_counter: relation.json的关系Counter
    """
    print("\n" + "=" * 120)
    print("统计特征对比")
    print("=" * 120)

    print(f"\n{'特征':<40} {'data.json (p值)':<30} {'relation.json (relation)':<30}")
    print("-" * 120)
    print(f"{'不同关系类型数量':<40} {len(predicate_counter):<30} {len(relation_counter):<30}")
    print(f"{'总实例数量':<40} {sum(predicate_counter.values()):<30} {sum(relation_counter.values()):<30}")
    print(f"{'最常见关系':<40} {predicate_counter.most_common(1)[0][0].split('/')[-1]:<30} {relation_counter.most_common(1)[0][0]:<30}")
    print(f"{'最常见关系出现次数':<40} {predicate_counter.most_common(1)[0][1]:<30} {relation_counter.most_common(1)[0][1]:<30}")

    # 计算多样性（熵的简化版本）
    pred_total = sum(predicate_counter.values())
    rel_total = sum(relation_counter.values())

    pred_diversity = len(predicate_counter) / pred_total
    rel_diversity = len(relation_counter) / rel_total

    print(f"{'关系多样性 (类型数/总数)':<40} {pred_diversity:<30.6f} {rel_diversity:<30.6f}")
    print("=" * 120)


def save_results_to_txt(predicate_counter, relation_counter, mappings, output_file):
    """
    保存分析结果到TXT文件

    Args:
        predicate_counter: data.json的谓词Counter
        relation_counter: relation.json的关系Counter
        mappings: 映射关系
        output_file: 输出文件路径
    """
    pred_total = sum(predicate_counter.values())
    rel_total = sum(relation_counter.values())

    with open(output_file, 'w', encoding='utf-8') as f:
        # 标题
        f.write("=" * 120 + "\n")
        f.write("知识图谱关系类型综合分析报告\n")
        f.write("=" * 120 + "\n\n")

        # 1. 基本统计对比
        f.write("一、基本统计对比\n")
        f.write("-" * 120 + "\n")
        f.write(f"{'特征':<40} {'data.json (p值)':<30} {'relation.json (relation)':<30}\n")
        f.write("-" * 120 + "\n")
        f.write(f"{'三元组总数':<40} {pred_total:<30} {rel_total:<30}\n")
        f.write(f"{'不同关系类型数量':<40} {len(predicate_counter):<30} {len(relation_counter):<30}\n")
        f.write(f"{'最常见关系':<40} {predicate_counter.most_common(1)[0][0].split('/')[-1]:<30} {relation_counter.most_common(1)[0][0]:<30}\n")
        f.write(f"{'最常见关系出现次数':<40} {predicate_counter.most_common(1)[0][1]:<30} {relation_counter.most_common(1)[0][1]:<30}\n")

        pred_diversity = len(predicate_counter) / pred_total
        rel_diversity = len(relation_counter) / rel_total
        f.write(f"{'关系多样性 (类型数/总数)':<40} {pred_diversity:<30.6f} {rel_diversity:<30.6f}\n")
        f.write("=" * 120 + "\n\n")

        # 2. data.json完整统计
        f.write("二、data.json - 所有谓词(Predicate)统计\n")
        f.write("=" * 120 + "\n")
        f.write(f"{'排名':<6} {'出现次数':<12} {'频率':<12} {'百分比':<12} {'谓词URI'}\n")
        f.write("-" * 120 + "\n")

        for idx, (pred, count) in enumerate(predicate_counter.most_common(), 1):
            frequency = count / pred_total
            percentage = frequency * 100
            f.write(f"{idx:<6} {count:<12} {frequency:<12.6f} {percentage:<11.2f}% {pred}\n")

        f.write("-" * 120 + "\n")
        f.write(f"总计: {pred_total} 个谓词实例\n")
        f.write(f"不同的谓词类型数量: {len(predicate_counter)}\n")
        f.write("=" * 120 + "\n\n")

        # 3. relation.json完整统计
        f.write("三、relation.json - 所有关系(Relation)统计\n")
        f.write("=" * 120 + "\n")
        f.write(f"{'排名':<6} {'出现次数':<12} {'频率':<12} {'百分比':<12} {'关系名称'}\n")
        f.write("-" * 120 + "\n")

        for idx, (rel, count) in enumerate(relation_counter.most_common(), 1):
            frequency = count / rel_total
            percentage = frequency * 100
            f.write(f"{idx:<6} {count:<12} {frequency:<12.6f} {percentage:<11.2f}% {rel}\n")

        f.write("-" * 120 + "\n")
        f.write(f"总计: {rel_total} 个关系实例\n")
        f.write(f"不同的关系类型数量: {len(relation_counter)}\n")
        f.write("=" * 120 + "\n\n")

        # 4. 潜在映射关系
        f.write("四、潜在关系映射\n")
        f.write("=" * 120 + "\n")

        if mappings:
            f.write("基于名称匹配找到的映射:\n")
            f.write("-" * 120 + "\n")
            for relation, uris in mappings.items():
                f.write(f"\n关系: '{relation}'\n")
                f.write(f"  在relation.json中出现: {relation_counter[relation]} 次\n")
                f.write(f"  可能对应的URI:\n")
                for uri in uris:
                    f.write(f"    - {uri} (出现 {predicate_counter[uri]} 次)\n")
        else:
            f.write("未找到直接的名称匹配。\n\n")
            f.write("这可能意味着:\n")
            f.write("1. 两个文件来自不同的知识图谱或数据集\n")
            f.write("2. relation.json使用的是自定义的关系名称\n")
            f.write("3. data.json使用的是标准本体(如DBpedia)的URI\n")

        f.write("\n" + "=" * 120 + "\n\n")

        # 5. Top 10对比
        f.write("五、Top 10 最常见关系对比\n")
        f.write("=" * 120 + "\n")

        f.write("\ndata.json - Top 10 谓词:\n")
        f.write("-" * 120 + "\n")
        for idx, (pred, count) in enumerate(predicate_counter.most_common(10), 1):
            percentage = (count / pred_total) * 100
            f.write(f"{idx}. {pred}\n")
            f.write(f"   出现次数: {count}, 占比: {percentage:.2f}%\n\n")

        f.write("\nrelation.json - Top 10 关系:\n")
        f.write("-" * 120 + "\n")
        for idx, (rel, count) in enumerate(relation_counter.most_common(10), 1):
            percentage = (count / rel_total) * 100
            f.write(f"{idx}. {rel}\n")
            f.write(f"   出现次数: {count}, 占比: {percentage:.2f}%\n\n")

        f.write("=" * 120 + "\n")
        f.write("报告结束\n")
        f.write("=" * 120 + "\n")

    print(f"\n分析结果已保存到: {output_file}")


def main():
    # 文件路径
    data_json_path = 'data/data.json'
    relation_json_path = 'data/relation.json'
    output_txt = 'results/relation_comparison.txt'

    # 创建results文件夹
    os.makedirs('results', exist_ok=True)

    # 检查文件是否存在
    if not os.path.exists(data_json_path):
        print(f"错误: 文件 {data_json_path} 不存在！")
        return
    if not os.path.exists(relation_json_path):
        print(f"错误: 文件 {relation_json_path} 不存在！")
        return

    print("=" * 120)
    print("知识图谱关系类型综合分析")
    print("=" * 120)

    # 分析两个文件
    predicate_counter, pred_total = analyze_data_json(data_json_path)
    relation_counter, rel_total = analyze_relation_json(relation_json_path)

    # 打印统计信息
    print_relation_statistics(predicate_counter, pred_total, "data.json - 谓词(Predicate)统计")
    print_relation_statistics(relation_counter, rel_total, "relation.json - 关系(Relation)统计")

    # 比较统计特征
    compare_statistics(predicate_counter, relation_counter)

    # 查找潜在映射
    mappings = find_potential_mappings(predicate_counter, relation_counter)

    # 保存结果到txt文件
    save_results_to_txt(predicate_counter, relation_counter, mappings, output_txt)

    # 显示Top 10
    print("\n" + "=" * 120)
    print("data.json - Top 10 最常见的谓词:")
    print("=" * 120)
    for idx, (pred, count) in enumerate(predicate_counter.most_common(10), 1):
        percentage = (count / pred_total) * 100
        print(f"{idx}. {pred}")
        print(f"   出现次数: {count}, 占比: {percentage:.2f}%\n")

    print("\n" + "=" * 120)
    print("relation.json - Top 10 最常见的关系:")
    print("=" * 120)
    for idx, (rel, count) in enumerate(relation_counter.most_common(10), 1):
        percentage = (count / rel_total) * 100
        print(f"{idx}. {rel}")
        print(f"   出现次数: {count}, 占比: {percentage:.2f}%\n")


if __name__ == "__main__":
    main()
