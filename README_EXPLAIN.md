# 代码说明与逐步教学

## 目标
本项目对一个图（节点 + 边）执行语义增强，主要用于知识图谱或图网络中增加隐藏的语义关联边。

## 主要文件
- `main.py`：主脚本，包含整个增强流程（加载->嵌入->KNN增强->CODICIL增强->保存）。
- `data/ner_merged.json`：节点文件，示例字段为 `name` 与 `label`。
- `data/relation.json`：边文件，示例字段为 `head`, `relation`, `tail`。

## 依赖（建议在 `static` conda 环境中安装）
- Python 3.10/3.11
- numpy
- scikit-learn
- scipy
- (可选) nomic（若要使用真实文本嵌入）

安装示例：
```bash
conda activate static
pip install numpy scikit-learn scipy
# 若要真实嵌入：pip install nomic
```

## 代码流程逐步解释（为什么这样做）

1) 加载数据（`load_json`）
- 目的：读取节点与边数据，格式化为内存结构供后续处理。
- 注意：确保字段名在脚本中与数据一致（脚本使用 `NODE_ID_KEY='name'`，`NODE_ATTR_KEY='label'`，`EDGE_SOURCE_KEY='head'`，`EDGE_TARGET_KEY='tail'`）。

2) 提取节点信息（`get_node_info`）
- 输出 `node_dict`、`node_ids`、`node_attrs`。
- `node_dict` 用于从节点ID快速查找索引，`node_attrs` 用于生成文本嵌入。
- 为什么：向量计算通常基于矩阵索引（0..n-1），因此需要ID<->索引转换。

3) 节点嵌入（`real_node_embedding` / `mock_node_embedding`）
- `mock_node_embedding`：当没有安装真实嵌入库时使用，生成随机但归一化的向量，方便调试。
- `real_node_embedding`：使用 `nomic.embed.text`（示例），能得到语义上更有意义的向量。
- 为什么：语义相似度的核心是文本向量化，向量质量直接决定增强边的质量。

4) KNN增强（`knn_graph_augmentation`）
- 对每个节点找Top-K个最相似的节点（基于余弦相似度），将这些近邻作为潜在语义边加入图中。
- K的选择：脚本默认使用原始图的平均度数作为K（保证增强程度与原始图相近），你也可以手动设置 `K_VALUE`。
- 边权重：使用余弦距离（1-相似度）作为权重，数值越小表示越相似。
- 为什么：KNN可以补全近邻结构，增加语义连通性，利于下游任务（如传播、聚类）。

5) CODICIL增强（`codicil_graph_augmentation`）
- 计算所有节点对相似度，筛选相似度 ≥ 阈值 (`SIMILARITY_THRESHOLD`) 的候选边。
- 为避免大量噪声，只选相似度最高的一部分（脚本当前取 top 20%）。
- 为什么：CODICIL 更注重高置信度边，能在不显著增加噪声的前提下增强语义连接。

6) 合并并保存（`merge_and_save_edges`）
- 为原始边补上默认权重并标注来源类型，合并增强边，保存为JSON，方便后续加载与分析。

## 调试与调参建议
- 如果生成的增强边过多或过少：调整 `K_VALUE`、`SIMILARITY_THRESHOLD` 或改变 CODICIL 的 top 百分比。
- 若要更严格的过滤：提高 `SIMILARITY_THRESHOLD` 或减少 `K_VALUE`。
- 若使用真实嵌入，验证 `node_attrs` 内容是否包含足够语义信息；可合并 `name` 与 `label` 或其他描述字段作为嵌入文本。

## 如何运行
```bash
conda activate static
python ./main.py
```
脚本会在当前目录生成：
- `knn_enhanced_links.json`
- `codicil_enhanced_links.json`

## 哪些可以改进/扩展（建议）
- 将 `get_node_info` 做得更鲁棒，自动识别常见ID/文本字段。
- 支持更多嵌入模型（OpenAI、sentence-transformers 等）。
- 增强后的边写入数据库（Neo4j、ArangoDB）或导出为 `csv`/`parquet` 以便分析。

---
如果你愿意，我可以：
- 将 `get_node_info` 扩展为自动字段检测版本；
- 添加一个命令行参数解析（`argparse`）以便灵活指定文件与参数；
- 将 `mock_node_embedding` 替换为 `sentence-transformers` 示例并加入 `requirements.txt`。

请告诉我你想先做哪一步。