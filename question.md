(1) data.json 中的 type 不仅仅是 URI，遇到其他 type 如何处理？

常见 type 值包括：uri / IRI（资源 URI）、literal（文本字面量）、typed-literal（带 xsd:type）、bnode（空白节点）等。处理建议：
优先依据 type 字段判断：若为 URI/IRI，则从 URI 提取尾部（或解码后比对）；若为 literal，直接对 literal 做 normalize 比对；若为 typed-literal，可以去掉类型后再比对（例如只比较其字符串部分）；若为 bnode，通常无法直接比对名称，视具体数据决定是否跳过或用其它字段匹配。
更稳健做法：如果每行是完整的 JSON 对象，优先用 json.loads 解析该对象并按键读取（而不是用正则），这样能安全地读取 value、type、lang 等字段并作精确处理。若文件太大无法一次性载入，可流式解析或用 ijson 之类库。
我在脚本里已增加检测 type 的逻辑：若行包含 "type":"uri"（或包含 uri 字样），会把 value 当作 URI 处理并尝试用尾部匹配实体名称。

(2) normalize 为什么这样写？依据是什么？能否改进？

目前实现做了这些事情：trim 空白、把下划线换成空格（因 URI 中常用下划线）、URL 解码（unquote）、压缩连续空白、全部小写。判断依据是为了在不同格式（URI 尾部、标签、文件命名）之间做尽量简单且高效的一致化匹配。
可改进点（根据数据质量与目标）：
去除标点符号与括号内容（例如把 "Shirt (men's)" → "shirt mens"）。
标准化 Unicode（unicodedata.normalize('NFKD', s) 并移除重音符号），以避免变音字导致不匹配。
移除语言标签（例如 "apple"@en 形式）。
做更宽松的模糊匹配（Levenshtein / fuzzywuzzy / rapidfuzz），用于处理同义/小拼写差异。
对 URI 尾部可先 unquote、再把 URL 后缀（如 .rdf）去掉、把驼峰转换为空格等。