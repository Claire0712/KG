import json
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors
import warnings
warnings.filterwarnings('ignore')

# -----------------------------------------------------------------------------
# 说明 / Overview (中文说明)
# 这个脚本用于对给定的图（节点 + 边）进行语义增强：
# - 使用节点的文本属性生成向量（可用真实模型或模拟），
# - 用KNN为每个节点添加若干语义相似的边（KNN增强），
# - 用CODICIL方法筛选高相似度的跨节点边（CODICIL增强），
# - 最终合并原始边与增强边并保存为JSON文件。
#
# 主要步骤（代码中有对应函数）：
# 1. 加载节点与边的JSON文件（`load_json`）
# 2. 提取节点ID与属性（`get_node_info`）
# 3. 为节点生成嵌入向量（`real_node_embedding`或`mock_node_embedding`）
# 4. 使用KNN补充Top-K相似节点的边（`knn_graph_augmentation`）
# 5. 使用CODICIL策略筛选高相似度的候选边（`codicil_graph_augmentation`）
# 6. 合并并保存最终边集合（`merge_and_save_edges`）
#
# 运行前准备（建议）：
# - 在conda环境中安装依赖：`scikit-learn`, `numpy`, `scipy`。
# - 如果需要更好的文本嵌入：安装 `nomic` 并在 `real_node_embedding` 中启用。
# - 使用 `conda activate static && python ./main.py` 在 `static` 环境中运行。
# -----------------------------------------------------------------------------

# ===================== 核心配置参数（可根据你的数据调整） =====================
K_VALUE = None  # KNN的K值，默认设为原始图节点平均度数，后续自动计算
SIMILARITY_THRESHOLD = 0.7  # CODICIL的相似度阈值，筛选高价值边
EMBEDDING_DIM = 768  # 节点嵌入向量维度（若使用预训练模型，需与模型一致，此处默认768）
NODE_ID_KEY = "name"  # 节点JSON中节点唯一标识的键名（data/ner_merged.json 使用 `name`）
NODE_ATTR_KEY = "label"  # 节点JSON中属性文本的键名（data/ner_merged.json 使用 `label`）
EDGE_SOURCE_KEY = "head"  # 链接JSON中起点的键名（data/relation.json 使用 `head`）
EDGE_TARGET_KEY = "tail"  # 链接JSON中终点的键名（data/relation.json 使用 `tail`）
EDGE_WEIGHT_KEY = "weight"  # 增强边的权重键名

# ===================== 步骤1：加载节点和链接JSON文件 =====================
def load_json(file_path):
    """加载JSON文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data

def get_node_info(node_json):
        """
        提取节点ID和属性字典

        输入示例（data/ner_merged.json）:
            {"name": "White shirt", "label": "ApparelItem;..."}

        输出:
            - node_dict: { node_id: index }
            - node_ids: 按顺序的 node_id 列表（可用于将索引映射回原始ID）
            - node_attrs: 与 node_ids 对应的文本属性列表（用于生成嵌入）

        说明/鲁棒性建议:
            - 当前脚本通过全局常量 `NODE_ID_KEY` / `NODE_ATTR_KEY` 定位字段。
            - 若你的节点文件使用其他字段（如 `id` / `description`），请调整常量。
            - 如果需要更通用的检测，可以在此函数中实现字段候选列表的自动查找。
        """
        node_dict = {}
        node_ids = []
        node_attrs = []
        for node in node_json:
                # 直接根据配置的键名读取ID和属性；若找不到属性则使用ID作为文本属性备选
                node_id = node[NODE_ID_KEY]
                node_attr = node.get(NODE_ATTR_KEY, str(node_id))  # 若无属性，用节点ID替代
                # 建立ID->索引映射（用于邻居查找时的索引映射）
                node_dict[node_id] = len(node_ids)
                node_ids.append(node_id)
                node_attrs.append(node_attr)
        return node_dict, node_ids, node_attrs

def get_original_edges(edge_json, node_dict):
    """提取原始边，并转换为（起点索引，终点索引）的集合（用于去重）"""
    original_edge_set = set()
    edge_list = []
    # 统计节点度数，用于计算K值
    node_degree = {idx: 0 for idx in node_dict.values()}
    
    for edge in edge_json:
        src_id = edge[EDGE_SOURCE_KEY]
        tar_id = edge[EDGE_TARGET_KEY]
        # 过滤不在节点列表中的边
        if src_id not in node_dict or tar_id not in node_dict:
            continue
        src_idx = node_dict[src_id]
        tar_idx = node_dict[tar_id]
        # 存储无序边（避免(src,tar)和(tar,src)重复）
        edge_tuple = tuple(sorted((src_idx, tar_idx)))
        original_edge_set.add(edge_tuple)
        edge_list.append((src_idx, tar_idx))
        # 更新节点度数
        node_degree[src_idx] += 1
        node_degree[tar_idx] += 1
    return original_edge_set, edge_list, node_degree

# ===================== 步骤2：节点属性向量化（模拟+真实可选） =====================
def mock_node_embedding(node_attrs, embedding_dim):
    """
    模拟节点嵌入（无预训练模型时使用，仅用于测试）
    实际使用时，可替换为真实嵌入模型（如nomic-embed-text、BERT）
    """
    np.random.seed(42)  # 固定随机种子，结果可复现
    embeddings = np.random.randn(len(node_attrs), embedding_dim)
    # 归一化向量（余弦相似度计算要求）
    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
    return embeddings

def real_node_embedding(node_attrs):
    """
    真实节点嵌入（使用nomic-embed-text，需先安装：pip install nomic）
    适用于实际业务场景，语义表征更准确
    """
    try:
        from nomic import embed
        # 不同版本的 nomic.embed.text 可能接受不同的参数签名。
        # 先尝试带上常见的关键字参数；若抛出 TypeError（如当前环境），
        # 则尝试更简单的调用方式，再失败则退回到模拟嵌入。
        try:
            resp = embed.text(
                texts=node_attrs,
                model_name="nomic-embed-text-v1.5",
                task_type="search_query"
            )
        except TypeError:
            # 兼容旧/新版本的不同签名：直接传入列表作为第一个位置参数
            resp = embed.text(node_attrs)

        # 支持返回 dict 包含 "embeddings" 或直接返回嵌入列表/数组
        if isinstance(resp, dict) and "embeddings" in resp:
            embeddings = np.array(resp["embeddings"])
        else:
            embeddings = np.array(resp)

        # 归一化（行向量归一化以便余弦相似度计算）
        embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
        return embeddings
    except ImportError:
        print("未安装nomic库，自动使用模拟嵌入！")
        return mock_node_embedding(node_attrs, EMBEDDING_DIM)
    except Exception as e:
        # 捕获其他异常（如API签名不兼容等），并降级到模拟嵌入
        print(f"调用 nomic.embed.text 时发生异常（{e}），自动使用模拟嵌入！")
        return mock_node_embedding(node_attrs, EMBEDDING_DIM)

# ===================== 步骤3：KNN算法图增强 =====================
def knn_graph_augmentation(node_embeddings, node_dict, node_ids, original_edge_set, node_degree):
    """
    KNN图增强：为每个节点补充Top-K语义相似边
    """
    n_nodes = len(node_ids)
    # 自动计算K值：原始图节点平均度数
    global K_VALUE
    if K_VALUE is None:
        avg_degree = np.mean(list(node_degree.values()))
        K_VALUE = max(1, int(round(avg_degree)))  # 确保K至少为1
    # 打印K值，便于调参和理解增强密度
    print(f"KNN算法使用K值：{K_VALUE}")

    # 1. 构建KNN模型，计算每个节点的近邻
    knn = NearestNeighbors(n_neighbors=K_VALUE + 1,  # +1是因为包含节点自身
                           metric='cosine',
                           algorithm='auto',
                           n_jobs=-1)
    knn.fit(node_embeddings)
    # 计算距离（余弦距离=1-余弦相似度）和近邻索引
    distances, neighbor_indices = knn.kneighbors(node_embeddings)

    # 2. 收集增强边：逐节点遍历其Top-K近邻，跳过原始已存在的边
    # 为了保持无向图语义，这里同时添加正向和反向两条记录（便于下游处理）
    augmented_edges_knn = []
    for src_idx in range(n_nodes):
        # neighbor_indices 包含自身在内，所以跳过索引0
        neighbor_idx_list = neighbor_indices[src_idx][1:]
        for tar_idx in neighbor_idx_list:
            # 使用无序元组避免重复（(a,b) 与 (b,a) 视为同一条边）
            edge_tuple = tuple(sorted((src_idx, tar_idx)))
            # 如果原始图已有该边，跳过（不重复增强）
            if edge_tuple in original_edge_set:
                continue
            # 从 distances 中获取与 tar_idx 对应的距离（余弦距离 = 1 - 余弦相似度）
            tar_pos = np.where(neighbor_indices[src_idx] == tar_idx)[0][0]
            edge_weight = distances[src_idx][tar_pos]
            # 将索引转换回原始节点ID用于保存输出
            src_id = node_ids[src_idx]
            tar_id = node_ids[tar_idx]
            # 记录正向与反向边，并标注来源类型
            augmented_edges_knn.append({
                EDGE_SOURCE_KEY: src_id,
                EDGE_TARGET_KEY: tar_id,
                EDGE_WEIGHT_KEY: round(edge_weight, 6),
                "edge_type": "knn_semantic"
            })
            augmented_edges_knn.append({
                EDGE_SOURCE_KEY: tar_id,
                EDGE_TARGET_KEY: src_id,
                EDGE_WEIGHT_KEY: round(edge_weight, 6),
                "edge_type": "knn_semantic"
            })
            # 把该无序边加入集合，避免其他节点重复添加同一条无序边
            original_edge_set.add(edge_tuple)

    return augmented_edges_knn

# ===================== 步骤4：CODICIL算法图增强 =====================
def codicil_graph_augmentation(node_embeddings, node_dict, node_ids, original_edge_set, edge_list):
    """
    CODICIL算法图增强：筛选高相似度（≥阈值）的Top边，补充语义关联
    """
    n_nodes = len(node_ids)
    # 1. 计算所有节点对的余弦相似度（矩阵形式）
    similarity_matrix = cosine_similarity(node_embeddings)
    # 2. 收集所有满足阈值的节点对（排除自身和原始边）
    candidate_edges = []
    for src_idx in range(n_nodes):
        for tar_idx in range(src_idx + 1, n_nodes):  # 只遍历上三角矩阵，避免重复
            edge_tuple = (src_idx, tar_idx)
            # 跳过原始已存在的边
            if edge_tuple in original_edge_set:
                continue
            # 筛选高相似度边
            sim_score = similarity_matrix[src_idx][tar_idx]
            if sim_score >= SIMILARITY_THRESHOLD:
                # 计算边权重：1 - 余弦相似度
                edge_weight = 1 - sim_score
                candidate_edges.append((src_idx, tar_idx, sim_score, edge_weight))

    # 3. 按相似度降序排序，选择Top高价值边（自适应数量，取前20%或全部）
    candidate_edges.sort(key=lambda x: x[2], reverse=True)
    # 自适应选择Top N条边：若候选边过多，取前20%；否则保留全部
    top_n = max(1, int(len(candidate_edges) * 0.2)) if candidate_edges else 0
    top_candidate_edges = candidate_edges[:top_n]
    print(f"CODICIL算法筛选出{len(top_candidate_edges)}条高价值增强边")

    # 4. 转换为节点ID格式的增强边
    augmented_edges_codicil = []
    # 4. 将最终选出的高价值候选边转换为输出格式（包含相似度分数和边类型标签）
    for src_idx, tar_idx, sim_score, edge_weight in top_candidate_edges:
        src_id = node_ids[src_idx]
        tar_id = node_ids[tar_idx]
        # 正向边（便于有向下游系统读取）
        augmented_edges_codicil.append({
            EDGE_SOURCE_KEY: src_id,
            EDGE_TARGET_KEY: tar_id,
            EDGE_WEIGHT_KEY: round(edge_weight, 6),
            "similarity_score": round(sim_score, 6),
            "edge_type": "codicil_semantic"
        })
        # 反向边（保持无向图语义，或便于双向检索）
        augmented_edges_codicil.append({
            EDGE_SOURCE_KEY: tar_id,
            EDGE_TARGET_KEY: src_id,
            EDGE_WEIGHT_KEY: round(edge_weight, 6),
            "similarity_score": round(sim_score, 6),
            "edge_type": "codicil_semantic"
        })

    return augmented_edges_codicil

# ===================== 步骤5：合并原始边与增强边，保存结果 =====================
def merge_and_save_edges(original_edge_json, augmented_edges, save_path):
    """
    合并原始边和增强边，保存为新的JSON文件
    """
    # 为原始边添加默认权重（1.0，若已存在权重则不覆盖）
    original_edges_with_weight = []
    for edge in original_edge_json:
        if EDGE_WEIGHT_KEY not in edge:
            edge[EDGE_WEIGHT_KEY] = 1.0
            edge["edge_type"] = "original_structural"
        original_edges_with_weight.append(edge)

    # 合并边
    final_edges = original_edges_with_weight + augmented_edges

    # 保存JSON文件
    with open(save_path, 'w', encoding='utf-8') as f:
        json.dump(final_edges, f, ensure_ascii=False, indent=2)
    print(f"增强后的边已保存至：{save_path}")
    return final_edges

# ===================== 主函数：一键运行KNN和CODICIL增强 =====================
if __name__ == "__main__":
    # ************************* 使用 workspace 下的 data 文件夹中的数据 *************************
    NODE_JSON_PATH = "data/ner_merged.json"  # 节点文件路径（相对工作目录）
    EDGE_JSON_PATH = "data/relation.json"  # 连接（边）文件路径（相对工作目录）
    KNN_ENHANCED_EDGE_PATH = "knn_enhanced_links.json"  # KNN增强后保存路径（当前目录）
    CODICIL_ENHANCED_EDGE_PATH = "codicil_enhanced_links.json"  # CODICIL增强后保存路径（当前目录）
    # *********************************************************************

    # 1. 加载数据
    node_json = load_json(NODE_JSON_PATH)
    edge_json = load_json(EDGE_JSON_PATH)
    node_dict, node_ids, node_attrs = get_node_info(node_json)
    original_edge_set, edge_list, node_degree = get_original_edges(edge_json, node_dict)
    print(f"加载节点数：{len(node_ids)}")
    print(f"加载原始边数：{len(edge_list)}")

    # 2. 节点向量化
    node_embeddings = real_node_embedding(node_attrs)  # 优先真实嵌入，自动降级模拟嵌入
    print(f"节点嵌入向量维度：{node_embeddings.shape}")

    # 3. KNN图增强
    print("\n================ 开始KNN图增强 ================")
    knn_augmented_edges = knn_graph_augmentation(
        node_embeddings, node_dict, node_ids, original_edge_set.copy(), node_degree
    )
    # 保存KNN增强后的边
    knn_final_edges = merge_and_save_edges(
        edge_json, knn_augmented_edges, KNN_ENHANCED_EDGE_PATH
    )
    print(f"KNN增强后总边数：{len(knn_final_edges)}（原始{len(edge_list)} + 增强{len(knn_augmented_edges)}）")

    # 4. CODICIL图增强
    print("\n================ 开始CODICIL图增强 ================")
    codicil_augmented_edges = codicil_graph_augmentation(
        node_embeddings, node_dict, node_ids, original_edge_set.copy(), edge_list
    )
    # 保存CODICIL增强后的边
    codicil_final_edges = merge_and_save_edges(
        edge_json, codicil_augmented_edges, CODICIL_ENHANCED_EDGE_PATH
    )
    print(f"CODICIL增强后总边数：{len(codicil_final_edges)}（原始{len(edge_list)} + 增强{len(codicil_augmented_edges)}）")

    print("\n================ 图增强完成 ================")