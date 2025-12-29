1. 提取 relation.json 中的 head 和 tail
2. 与 ner 进行匹配 筛选 ner 中没有出现的节点（ner_nodes.json）
3. ner_nodes.json 与 data.json 进行匹配 生成匹配后的节点（matched.json）
4. 根据 matched.json 生成三元组（head-relation-tail）