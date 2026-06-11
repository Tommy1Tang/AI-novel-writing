# 向量存储模块 - 封装 ChromaDB 操作
import os
import logging
from typing import List, Dict, Any, Optional

import chromadb
from sentence_transformers import SentenceTransformer

from config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """向量存储类 - 封装 ChromaDB 操作"""

    def __init__(self):
        self._embedding_model: Optional[SentenceTransformer] = None
        self._clients: Dict[str, chromadb.ClientAPI] = {}
        self._collections: Dict[str, chromadb.Collection] = {}

    @property
    def embedding_model(self) -> SentenceTransformer:
        """懒加载嵌入模型"""
        if self._embedding_model is None:
            logger.info(f"加载嵌入模型: {settings.EMBEDDING_MODEL}")
            self._embedding_model = SentenceTransformer(
                settings.EMBEDDING_MODEL,
                device=settings.EMBEDDING_DEVICE
            )
        return self._embedding_model

    def _get_client(self, story_id: str) -> chromadb.ClientAPI:
        """获取或创建 ChromaDB 客户端"""
        if story_id not in self._clients:
            persist_dir = os.path.join(settings.CHROMA_PERSIST_DIR, story_id)
            os.makedirs(persist_dir, exist_ok=True)
            self._clients[story_id] = chromadb.PersistentClient(path=persist_dir)
        return self._clients[story_id]

    def _get_collection(self, story_id: str, collection_name: str = "chapters") -> chromadb.Collection:
        """获取或创建 collection"""
        key = f"{story_id}:{collection_name}"
        if key not in self._collections:
            client = self._get_client(story_id)
            self._collections[key] = client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        return self._collections[key]

    def _generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """生成嵌入向量"""
        embeddings = self.embedding_model.encode(
            texts,
            show_progress_bar=False,
            normalize_embeddings=True
        )
        return embeddings.tolist()

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """将文本分块"""
        if not text:
            return []

        chunks = []
        start = 0
        text_len = len(text)

        while start < text_len:
            end = start + chunk_size

            # 尝试在句子边界分割
            if end < text_len:
                # 在 chunk_size 附近找句子结束符
                for sep in ['。', '！', '？', '.\n', '!\n', '?\n', '。', '\n\n']:
                    pos = text.rfind(sep, start + chunk_size // 2, end + 50)
                    if pos != -1:
                        end = pos + len(sep)
                        break

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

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
        """索引章节内容

        Args:
            story_id: 故事 ID
            chapter_id: 章节 ID
            chapter_number: 章节编号
            content: 章节内容
            title: 章节标题

        Returns:
            添加的文本块数量
        """
        collection = self._get_collection(story_id)

        # 分块
        chunks = self._chunk_text(content)
        if not chunks:
            logger.warning(f"章节 {chapter_id} 内容为空，跳过索引")
            return 0

        # 添加标题前缀到第一个块
        if title:
            chunks[0] = f"【{title}】{chunks[0]}"

        # 生成嵌入
        embeddings = self._generate_embeddings(chunks)

        # 准备数据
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

        # 存储到 ChromaDB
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
        """语义搜索

        Args:
            query: 查询文本
            story_id: 故事 ID
            limit: 返回结果数量
            where: 过滤条件

        Returns:
            相关文本块列表，每项包含 content, metadata, distance
        """
        collection = self._get_collection(story_id)

        # 生成查询向量
        query_embedding = self._generate_embeddings([query])[0]

        # 执行搜索
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(limit, collection.count()),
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
        """搜索相关角色记忆

        Args:
            query: 查询文本
            story_id: 故事 ID
            character_id: 角色 ID（可选）
            limit: 返回结果数量

        Returns:
            相关记忆列表
        """
        collection = self._get_collection(story_id, collection_name="memories")

        # 生成查询向量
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
        """添加角色记忆到向量存储

        Args:
            story_id: 故事 ID
            memory_id: 记忆 ID
            character_id: 角色 ID
            content: 记忆内容
            importance: 重要性 (1-10)
            tags: 标签（JSON 字符串）

        Returns:
            是否成功
        """
        collection = self._get_collection(story_id, collection_name="memories")

        # 生成嵌入
        embedding = self._generate_embeddings([content])[0]

        # 存储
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
        """删除章节索引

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

        # 删除
        collection.delete(ids=results["ids"])
        logger.info(f"章节 {chapter_id} 索引已删除，共 {len(results['ids'])} 个文本块")
        return len(results["ids"])

    def delete_memory(self, story_id: str, memory_id: str) -> bool:
        """删除角色记忆索引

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
        """获取故事的已索引章节数"""
        collection = self._get_collection(story_id)
        return collection.count()

    def clear_story(self, story_id: str) -> bool:
        """清除故事的所有向量数据

        Args:
            story_id: 故事 ID

        Returns:
            是否成功
        """
        try:
            client = self._get_client(story_id)

            # 删除所有 collections
            for col_name in client.list_collections():
                client.delete_collection(col_name.name)

            # 清理缓存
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


# 全局单例
vector_store = VectorStore()
