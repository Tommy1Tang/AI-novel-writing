"""
向量存储模块

本模块封装了 ChromaDB 向量数据库的操作，提供文本向量化存储和语义检索功能。

核心功能：
- 章节内容索引：将章节文本分块后向量化存储，支持语义搜索
- 角色记忆存储：将角色记忆向量化，用于上下文检索
- 语义搜索：根据查询文本找到最相关的文本块

技术栈：
- ChromaDB: 向量数据库，负责向量的存储和检索
- sentence-transformers: 文本嵌入模型，将文本转换为向量

使用示例：
    from modules.vector.store import vector_store

    # 索引章节
    vector_store.add_chapter("story-123", "ch-1", 1, "章节内容...")

    # 语义搜索
    results = vector_store.search("主角遇到了什么", "story-123")
"""

import os
import logging
from typing import List, Dict, Any, Optional

import chromadb
from sentence_transformers import SentenceTransformer

from config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """
    向量存储类

    封装 ChromaDB 的操作，提供文本向量化存储和语义检索功能。
    采用懒加载模式：嵌入模型和 ChromaDB 客户端在首次使用时才初始化。

    每个故事拥有独立的 ChromaDB 存储目录和集合（collection）。
    """

    def __init__(self):
        """初始化向量存储，嵌入模型和客户端延迟加载"""
        self._embedding_model: Optional[SentenceTransformer] = None  # 嵌入模型实例
        self._clients: Dict[str, chromadb.ClientAPI] = {}            # ChromaDB 客户端缓存（按故事 ID）
        self._collections: Dict[str, chromadb.Collection] = {}       # 集合缓存（按 story_id:collection_name）

    @property
    def embedding_model(self) -> SentenceTransformer:
        """
        获取嵌入模型（懒加载）

        首次访问时加载 sentence-transformers 模型，后续访问直接返回缓存。
        模型加载可能需要几秒钟时间，取决于模型大小和设备性能。

        Returns:
            SentenceTransformer 模型实例
        """
        if self._embedding_model is None:
            logger.info(f"加载嵌入模型: {settings.EMBEDDING_MODEL}")
            self._embedding_model = SentenceTransformer(
                settings.EMBEDDING_MODEL,
                device=settings.EMBEDDING_DEVICE
            )
        return self._embedding_model

    def _get_client(self, story_id: str) -> chromadb.ClientAPI:
        """
        获取或创建 ChromaDB 客户端

        每个故事拥有独立的 ChromaDB 持久化存储目录。
        客户端会缓存以避免重复创建。

        Args:
            story_id: 故事 ID

        Returns:
            ChromaDB 客户端实例
        """
        if story_id not in self._clients:
            persist_dir = os.path.join(settings.CHROMA_PERSIST_DIR, story_id)
            os.makedirs(persist_dir, exist_ok=True)
            self._clients[story_id] = chromadb.PersistentClient(path=persist_dir)
        return self._clients[story_id]

    def _get_collection(self, story_id: str, collection_name: str = "chapters") -> chromadb.Collection:
        """
        获取或创建 ChromaDB 集合

        集合是 ChromaDB 中的数据组织单元，类似于数据库中的表。
        使用余弦相似度（cosine）作为向量距离度量。

        Args:
            story_id: 故事 ID
            collection_name: 集合名称，默认 "chapters"（也可用 "memories"）

        Returns:
            ChromaDB 集合实例
        """
        key = f"{story_id}:{collection_name}"
        if key not in self._collections:
            client = self._get_client(story_id)
            self._collections[key] = client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}  # 使用余弦相似度
            )
        return self._collections[key]

    def _generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        生成文本的嵌入向量

        使用 sentence-transformers 模型将文本转换为向量表示。
        向量已归一化（normalize_embeddings=True），便于余弦相似度计算。

        Args:
            texts: 待向量化的文本列表

        Returns:
            向量列表，每个向量是浮点数列表
        """
        embeddings = self.embedding_model.encode(
            texts,
            show_progress_bar=False,       # 不显示进度条
            normalize_embeddings=True       # 归一化向量
        )
        return embeddings.tolist()

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        将长文本分块

        将文本按指定大小切分为多个块，块之间有重叠以保持上下文连续性。
        会尝试在句子边界（句号、感叹号、问号、换行等）处分割，避免切断句子。

        Args:
            text: 待分块的文本
            chunk_size: 每块的目标字符数，默认 500
            overlap: 块之间的重叠字符数，默认 50

        Returns:
            文本块列表
        """
        if not text:
            return []

        chunks = []
        start = 0
        text_len = len(text)

        while start < text_len:
            end = start + chunk_size

            # 尝试在句子边界分割，避免切断句子
            if end < text_len:
                # 在 chunk_size 附近查找句子结束符
                for sep in ['。', '！', '？', '.\n', '!\n', '?\n', '。', '\n\n']:
                    pos = text.rfind(sep, start + chunk_size // 2, end + 50)
                    if pos != -1:
                        end = pos + len(sep)
                        break

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            # 下一块从 overlap 字符前开始，保持上下文连续性
            start = end - overlap
            if start >= text_len:
                break

        return chunks

    def add_chapter(
        self,
        story_id: str,
        chapter_id: str,
        chapter_number: int,
        content: str,
        title: str = ""
    ) -> int:
        """
        索引章节内容到向量存储

        将章节文本分块、向量化后存储到 ChromaDB，支持后续的语义检索。
        如果章节已存在则更新（upsert）。

        Args:
            story_id: 故事 ID
            chapter_id: 章节 ID
            chapter_number: 章节编号
            content: 章节正文内容
            title: 章节标题（可选，会添加到第一个块的前缀）

        Returns:
            添加的文本块数量
        """
        collection = self._get_collection(story_id)

        # 分块
        chunks = self._chunk_text(content)
        if not chunks:
            logger.warning(f"章节 {chapter_id} 内容为空，跳过索引")
            return 0

        # 将标题添加到第一个块的前缀，便于检索时识别章节
        if title:
            chunks[0] = f"【{title}】{chunks[0]}"

        # 生成嵌入向量
        embeddings = self._generate_embeddings(chunks)

        # 准备 ChromaDB 数据
        ids = [f"{chapter_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "chapter_id": chapter_id,
                "chapter_number": chapter_number,
                "chunk_index": i,
                "story_id": story_id
            }
            for i in range(len(chunks))
        ]

        # 存储到 ChromaDB（upsert = 存在则更新，不存在则插入）
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )

        logger.info(f"章节 {chapter_id} 索引完成，共 {len(chunks)} 个文本块")
        return len(chunks)

    def search(
        self,
        query: str,
        story_id: str,
        limit: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        语义搜索

        根据查询文本在向量存储中找到最相关的文本块。
        使用余弦相似度计算相关性。

        Args:
            query: 查询文本
            story_id: 故事 ID
            limit: 返回结果数量，默认 5
            where: 过滤条件（ChromaDB where 语法）

        Returns:
            相关文本块列表，每项包含：
            - content: 文本内容
            - metadata: 元数据（章节 ID、章节号等）
            - distance: 向量距离（越小越相似）
        """
        collection = self._get_collection(story_id)

        # 生成查询向量
        query_embedding = self._generate_embeddings([query])[0]

        # 执行搜索
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(limit, collection.count()),  # 不超过集合总数
            where=where
        )

        # 格式化结果
        formatted_results = []
        if results and results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                formatted_results.append({
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0
                })

        return formatted_results

    def search_relevant_memories(
        self,
        query: str,
        story_id: str,
        character_id: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        搜索相关角色记忆

        在记忆集合中搜索与查询文本最相关的角色记忆。
        可选按角色 ID 过滤。

        Args:
            query: 查询文本
            story_id: 故事 ID
            character_id: 角色 ID（可选，不指定则搜索所有角色）
            limit: 返回结果数量

        Returns:
            相关记忆列表
        """
        collection = self._get_collection(story_id, collection_name="memories")

        query_embedding = self._generate_embeddings([query])[0]

        # 构建过滤条件
        where = {"story_id": story_id}
        if character_id:
            where["character_id"] = character_id

        # 执行搜索
        n_results = min(limit, collection.count()) if collection.count() > 0 else 0
        if n_results == 0:
            return []

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where
        )

        # 格式化结果
        formatted_results = []
        if results and results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                formatted_results.append({
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0
                })

        return formatted_results

    def add_memory(
        self,
        story_id: str,
        memory_id: str,
        character_id: str,
        content: str,
        importance: int = 5,
        tags: str = ""
    ) -> bool:
        """
        添加角色记忆到向量存储

        将角色记忆向量化后存储，支持后续的语义检索。
        记忆的重要性（importance）会影响检索排序。

        Args:
            story_id: 故事 ID
            memory_id: 记忆 ID
            character_id: 角色 ID
            content: 记忆内容
            importance: 重要性（1-10，越高越重要）
            tags: 标签（JSON 字符串）

        Returns:
            是否成功
        """
        collection = self._get_collection(story_id, collection_name="memories")

        # 生成嵌入向量
        embedding = self._generate_embeddings([content])[0]

        # 存储到 ChromaDB
        collection.upsert(
            ids=[memory_id],
            embeddings=[embedding],
            documents=[content],
            metadatas=[{
                "story_id": story_id,
                "character_id": character_id,
                "importance": importance,
                "tags": tags
            }]
        )

        logger.info(f"记忆 {memory_id} 已添加到向量存储")
        return True

    def delete_chapter(self, story_id: str, chapter_id: str) -> int:
        """
        删除章节的向量索引

        Args:
            story_id: 故事 ID
            chapter_id: 章节 ID

        Returns:
            删除的文本块数量
        """
        collection = self._get_collection(story_id)

        # 查找该章节的所有块
        results = collection.get(
            where={"chapter_id": chapter_id}
        )

        if not results or not results["ids"]:
            logger.warning(f"未找到章节 {chapter_id} 的索引")
            return 0

        # 批量删除
        collection.delete(ids=results["ids"])
        logger.info(f"章节 {chapter_id} 索引已删除，共 {len(results['ids'])} 个文本块")
        return len(results["ids"])

    def delete_memory(self, story_id: str, memory_id: str) -> bool:
        """
        删除角色记忆的向量索引

        Args:
            story_id: 故事 ID
            memory_id: 记忆 ID

        Returns:
            是否成功
        """
        collection = self._get_collection(story_id, collection_name="memories")

        try:
            collection.delete(ids=[memory_id])
            logger.info(f"记忆 {memory_id} 索引已删除")
            return True
        except Exception as e:
            logger.error(f"删除记忆索引失败: {e}")
            return False

    def get_chapter_count(self, story_id: str) -> int:
        """
        获取故事的已索引文本块总数

        Args:
            story_id: 故事 ID

        Returns:
            文本块总数
        """
        collection = self._get_collection(story_id)
        return collection.count()

    def clear_story(self, story_id: str) -> bool:
        """
        清除故事的所有向量数据

        删除指定故事的所有 ChromaDB 集合和缓存。
        通常在删除故事时调用。

        Args:
            story_id: 故事 ID

        Returns:
            是否成功
        """
        try:
            client = self._get_client(story_id)

            # 删除所有集合
            for col_name in client.list_collections():
                client.delete_collection(col_name.name)

            # 清理内存缓存
            keys_to_remove = [k for k in self._collections if k.startswith(f"{story_id}:")]
            for key in keys_to_remove:
                del self._collections[key]

            if story_id in self._clients:
                del self._clients[story_id]

            logger.info(f"故事 {story_id} 的向量数据已清除")
            return True
        except Exception as e:
            logger.error(f"清除向量数据失败: {e}")
            return False


# 全局单例，供其他模块直接导入使用
vector_store = VectorStore()
