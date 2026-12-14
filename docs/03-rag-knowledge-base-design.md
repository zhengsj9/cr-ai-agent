# CR AI Agent — RAG 知识库检索设计

## 1. 文档目的

本文档介绍 CR AI Agent 商品知识库的构建、向量化、持久化存储、语义检索及 RAG 问答流程。

核心技术：

- Sentence Transformers
- Embedding
- ChromaDB
- Cosine Similarity
- OpenAI 兼容 API
- DeepSeek

核心代码：

- vector_store.py
- vector_search.py
- rag_vector_chat.py
- retriever.py
- embedding_search.py

## 2. RAG 系统整体架构

系统分为两个主要阶段：

### 2.1 知识库构建阶段

商品 CSV 数据
→ 商品文本处理
→ Embedding 向量生成
→ Metadata 提取
→ ChromaDB 持久化存储

### 2.2 用户查询阶段

用户输入
→ 查询文本向量化
→ ChromaDB 相似度检索
→ 返回相关商品
→ 构建 Prompt 上下文
→ 调用 DeepSeek
→ 生成最终回答

## 3. 商品数据来源

核心文件：products_with_category.csv

当前数据包含 113 条商品记录。

主要字段：

| 字段 | 说明 |
|---|---|
| product_id | 商品编号 |
| name | 商品名称 |
| market | 目标市场 |
| features | 商品卖点 |
| category | 商品分类 |

数据示例：

- 商品编号：P001
- 商品名称：Wireless Bluetooth Earbuds
- 目标市场：United States
- 商品分类：Electronics

商品数据通过 CSV 文件统一管理，为后续语义检索提供基础数据。

## 4. Embedding 向量化设计

### 4.1 模型选型

使用：

sentence-transformers/all-MiniLM-L6-v2

该模型用于将商品文本转换为数值向量。

### 4.2 为什么需要 Embedding？

传统关键词搜索主要依赖文本匹配。

例如：

用户输入：无线耳机

商品名称：Wireless Bluetooth Earbuds

两者表达相同的业务含义，但使用了不同语言。

通过 Embedding，可以将不同表达转换为语义向量，从而支持语义相似度检索。

### 4.3 商品文本处理

核心代码：

```python
text = " ".join(
    str(value)
    for value in product.values()
    if value
)
```

逻辑：

1. 遍历商品字典。
2. 提取非空字段。
3. 将字段转换为字符串。
4. 使用空格连接为完整商品文本。

这样可以把商品名称、市场、卖点和分类组合为统一的检索文本。

### 4.4 生成商品向量

核心代码：

```python
product_embeddings = model.encode(
    product_texts,
    convert_to_numpy=True
).tolist()
```

逻辑：

1. 将商品文本列表交给 Embedding 模型。
2. 模型计算每条商品文本的向量表示。
3. 转换为 NumPy 数组。
4. 使用 tolist() 转换为 Python 列表。
5. 为 ChromaDB 入库做准备。

## 5. ChromaDB 向量数据库设计

### 5.1 持久化连接

核心代码：

```python
client = chromadb.PersistentClient(
    path="./chroma_db"
)
```

PersistentClient 用于创建本地持久化数据库。

与仅保存在程序内存中的数据不同，持久化存储可以在程序关闭后继续使用。

### 5.2 创建商品集合

核心代码：

```python
collection = client.get_or_create_collection(
    name="products_semantic",
    metadata={"hnsw:space": "cosine"}
)
```

说明：

- products_semantic：商品向量集合名称。
- cosine：使用余弦距离进行向量检索。
- get_or_create_collection：集合不存在时创建，存在时获取。

### 5.3 Metadata 设计

除了保存向量，还需要保存商品原始信息。

核心代码：

```python
metadata = {
    key: value
    for key, value in product.items()
    if value and value.strip()
}
```

Metadata 用于保存商品 ID、名称、市场、分类等属性。

这样检索时不仅可以获取向量，还可以直接获取商品原始信息。

### 5.4 商品数据入库

核心代码：

```python
collection.upsert(
    ids=product_ids,
    documents=product_texts,
    embeddings=product_embeddings,
    metadatas=metadatas
)
```

四个重要参数：

- ids：商品唯一标识。
- documents：商品原始文本。
- embeddings：商品向量。
- metadatas：商品结构化属性。

使用 upsert 可以根据 ID 插入新数据或更新已有数据，避免重复创建相同 ID 的记录。

## 6. 商品语义检索设计

核心文件：vector_search.py

### 6.1 用户问题向量化

核心代码：

```python
query_embedding = model.encode(
    query,
    convert_to_numpy=True
).tolist()
```

用户问题需要使用与商品入库相同的 Embedding 模型转换成向量。

这样商品向量和查询向量才具有可比较的向量空间。

### 6.2 Metadata 分类过滤

项目使用大语言模型识别用户商品搜索需求的分类。

例如：

- wireless headphones → Electronics
- dog grooming brush → Pet Supplies
- camping tent → Sports & Outdoors

分类结果必须属于预定义分类列表。

如果模型返回非法分类，则回退到 Other。

### 6.3 ChromaDB 检索

核心代码：

```python
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=3,
    where={
        "category": category
    }
)
```

这里包含两个检索条件：

1. query_embeddings：根据用户问题的向量寻找相似商品。
2. where：根据商品分类进行 Metadata 过滤。

n_results=3 表示最多返回三条相关商品记录。

### 6.4 余弦距离与相似度

代码中：

```python
similarity = 1 - distance
```

因为集合使用 cosine 距离，所以项目通过 1 减去距离得到余弦相似度。

距离越小，表示向量越接近。

相似度越高，表示语义越接近。

## 7. RAG 问答设计

核心文件：rag_vector_chat.py

### 7.1 检索相关商品

通过 retrieve_products(question) 实现检索。

执行过程：

1. 将用户问题转换为向量。
2. 调用 ChromaDB query。
3. 最多检索三条商品记录。
4. 获取商品 ID、原始文本、Metadata 和距离。
5. 整理为 Python 商品列表。

当前实现没有额外设置相似度最低阈值。

### 7.2 构建上下文

通过 build_context(products) 将检索结果整理为 Prompt 上下文。

主要提取：

- 商品编号
- 商品名称
- 目标市场
- 商品资料

将多个商品的资料组合为一个字符串。

### 7.3 构建 Prompt

系统提示词要求模型：

1. 必须依据知识库回答。
2. 不得编造商品功能和参数。
3. 知识库没有提供的信息必须明确说明未知。
4. 使用中文回答。
5. 优先说明商品名称和商品编号。

随后将检索结果和用户问题一起传给模型。

### 7.4 调用大语言模型

核心代码：

```python
response = client.chat.completions.create(
    model=model_name,
    messages=messages
)
```

模型根据检索到的商品资料和用户问题生成最终回答。

如果知识库没有检索到商品，程序直接返回：

知识库中没有找到相关商品。

## 8. LangChain Retriever 设计

核心文件：retriever.py

项目另外实现了 LangChain Retriever 检索方案。

### 8.1 Embedding 适配器

创建 LocalEmbeddings 类，继承 LangChain 的 Embeddings 接口。

主要实现：

- embed_documents：批量生成文档向量。
- embed_query：生成用户查询向量。

内部复用 SentenceTransformer 模型。

### 8.2 连接 ChromaDB

使用 LangChain Chroma 连接现有 products_semantic 集合。

持久化路径：

./chroma_db

### 8.3 创建 Retriever

核心代码：

```python
retriever = vector_store.as_retriever(
    search_type="similarity",
    search_kwargs={
        "k": 3
    }
)
```

search_type=similarity 表示使用相似度检索。

k=3 表示最多返回三条结果。

通过：

```python
documents = retriever.invoke(query)
```

执行检索。

这种方式将底层向量数据库操作封装成统一的 Retriever 接口，便于后续集成 LangChain 工作流。

## 9. 基础 Embedding 检索方案

核心文件：embedding_search.py

该文件实现了早期基础语义检索方案。

主要流程：

1. 读取 products.csv。
2. 使用 SentenceTransformer 生成商品向量。
3. 将用户问题转换为查询向量。
4. 使用 util.cos_sim 计算余弦相似度。
5. 根据相似度从高到低排序。
6. 输出商品检索结果。

与 ChromaDB 方案相比：

- 基础方案直接在内存中保存向量。
- ChromaDB 方案使用持久化向量数据库。
- 基础方案适合学习向量相似度原理。
- ChromaDB 方案更适合商品数据的持续存储与检索。

## 10. 异常处理与当前限制

当前代码包含以下处理：

- CSV 文件读取时使用指定编码。
- 用户搜索为空时阻止继续执行。
- 商品知识库为空时返回提示。
- RAG 问答异常通过 try-except 捕获。

当前实现仍有以下改进空间：

1. 增加商品数据缺失字段校验。
2. 增加检索相似度阈值。
3. 增加低相关性结果过滤。
4. 增加商品数据更新和删除机制。
5. 增加向量库数据一致性检查。
6. 增加 RAG 回答准确率评估。
7. 增加检索结果来源追踪。
8. 对外部商品文本增加 Prompt Injection 防护。

## 11. Java 技术对照

| Python / AI 技术 | Java 类比 |
|---|---|
| SentenceTransformer | 文本向量化服务 |
| Embedding | 文本特征表示 |
| ChromaDB | 向量数据库 |
| Collection | 数据集合 |
| Metadata | 商品扩展属性 |
| collection.upsert() | 根据主键插入或更新 |
| collection.query() | 向量检索接口 |
| Retriever | 数据检索服务接口 |
| build_context() | 上下文组装服务 |
| ask_ai() | AI 问答服务 |

## 12. 面试常见问题

### 问题一：什么是 RAG？

RAG 是检索增强生成技术。

用户提问后，系统先从外部知识库检索相关资料，再将资料作为上下文交给大语言模型生成回答。

它可以让模型依据企业自己的商品数据回答问题，降低直接依赖模型内部知识产生错误的风险。

### 问题二：为什么使用 ChromaDB？

因为商品数据需要进行语义向量检索。

ChromaDB 可以持久化保存向量、原始文本和 Metadata，并支持相似度检索及条件过滤，适合当前商品知识库场景。

### 问题三：Embedding 的作用是什么？

Embedding 将文本转换成数值向量，使语义相近的文本可以通过向量距离进行比较。

例如无线耳机和 Wireless Bluetooth Earbuds，即使语言不同，也可以进行语义检索。

### 问题四：为什么需要 Metadata？

向量负责语义检索，Metadata 负责保存商品的结构化属性。

例如商品 ID、商品分类、市场和名称。

可以通过 Metadata 过滤商品分类，也可以在检索后获取完整商品信息。

### 问题五：RAG 和微调有什么区别？

RAG 是在回答问题时动态检索外部知识，再将检索结果交给模型。

微调则是通过训练过程调整模型参数，使模型学习特定任务或数据模式。

当前项目使用的是 RAG，不是模型微调。

### 问题六：如何提高 RAG 检索准确率？

可以从以下方面改进：

1. 清洗和规范商品数据。
2. 优化商品文本结构。
3. 选择合适的 Embedding 模型。
4. 优化 Metadata 过滤条件。
5. 增加相似度阈值。
6. 使用 Reranker 对检索结果重新排序。
7. 建立检索准确率评估集。

## 13. 总结

CR AI Agent 使用 Sentence Transformers 将商品数据转换为向量，通过 ChromaDB 实现商品知识的持久化存储和语义检索。

在 RAG 问答流程中，系统先检索相关商品，再构建上下文，最后调用 DeepSeek 生成回答。

核心设计思想：

Embedding 负责理解文本语义，ChromaDB 负责检索知识，RAG 负责组织外部上下文，大语言模型负责生成最终回答。

**项目仓库：**

https://github.com/zhengsj9/cr-ai-agent

**核心技术：**

Sentence Transformers、Embedding、ChromaDB、Cosine Similarity、RAG、DeepSeek。