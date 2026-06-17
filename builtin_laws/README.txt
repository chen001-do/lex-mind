内置法律知识库 — 使用说明
=========================

本目录存放中国核心法律的 .txt 文本文件。文件将自动被向量化并存入 ChromaDB。

## 获取法律文本

请从以下公开渠道下载法律文本：
- 国家法律法规数据库: https://flk.npc.gov.cn
- 中国人大网: http://www.npc.gov.cn

## 支持的法律文件

将 .txt 格式的法律文本放入此目录，建议包括：
- constitution.txt      (中华人民共和国宪法)
- civil_code.txt         (中华人民共和国民法典)
- criminal_law.txt       (中华人民共和国刑法)
- criminal_procedure_law.txt (中华人民共和国刑事诉讼法)
- civil_procedure_law.txt    (中华人民共和国民事诉讼法)
- company_law.txt        (中华人民共和国公司法)
- labor_contract_law.txt (中华人民共和国劳动合同法)
- admin_law.txt          (中华人民共和国行政法相关)

## 初始化知识库

准备好文本文件后，运行:

    uv run python builtin_laws/init_knowledge_base.py

初始化脚本会将所有 .txt 文件分块并存入 ChromaDB。
