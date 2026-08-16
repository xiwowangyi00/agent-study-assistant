"""知识库（RAG）：SQLite 持久化 + jieba 分词 + BM25 关键词 × TF-IDF 向量混合检索。

阶段 3/6：上传材料 → 章节感知切块 → 入库 → 混合检索（RRF 融合 + 精确短语加权）。
"""
import hashlib
import math
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import jieba

from app.config import settings
from app.rag.chunker import chunk_text
from app.store.db import get_connection, init_db

# BM25 超参（标准取值）
_K1 = 1.5
_B = 0.75
# RRF 融合常数
_RRF_K = 60
# 精确短语命中加成
_PHRASE_BOOST = 0.3

# 英文/数字连续片段（统一小写后匹配）
_ALNUM_RE = re.compile(r"[a-z0-9]+")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def tokenize(text: str) -> list[str]:
    """中文用 jieba 分词；英文/数字小写后按非字母数字切分合并。"""
    text = text.lower()
    tokens: list[str] = []

    # 1) 英文/数字连续片段直接作为词元
    tokens.extend(_ALNUM_RE.findall(text))

    # 2) 其余（主要是中文）交给 jieba 切分
    for word in jieba.lcut(_ALNUM_RE.sub(" ", text)):
        word = word.strip()
        # 过滤标点 / 空白，保留中英文字母数字
        if word and word.isalnum():
            tokens.append(word)
    return tokens


class KnowledgeBase:
    """基于 SQLite + 内存双路索引（BM25 + TF-IDF 余弦）的知识库。

    检索以「块（chunk）」为最小单位，返回来源文档名、章节与片段文本。
    """

    def __init__(self, db_path: Path | str) -> None:
        self._db_path = db_path
        self._chunks: list[dict] = []
        self._df: dict[str, int] = {}   # 词 → 包含该词的块数（文档频率）
        self._idf: dict[str, float] = {}  # 词 → TF-IDF 逆文档频率
        self._avgdl: float = 0.0        # 平均块长度（词元数）

    def _conn(self) -> sqlite3.Connection:
        return get_connection(self._db_path)

    # ── 索引重建 ──────────────────────────────────────────

    def _rebuild_index(self) -> None:
        """从 chunks 表重建内存索引（BM25 统计 + TF-IDF 向量范数）。"""
        records: list[dict] = []
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT c.doc_id, c.idx, c.text, c.section,
                       d.name AS doc_name, d.category AS category
                FROM chunks c
                JOIN documents d ON d.id = c.doc_id
                ORDER BY c.doc_id, c.idx
                """
            ).fetchall()

        df: dict[str, int] = {}
        for row in rows:
            tokens = tokenize(row["text"])
            tf: dict[str, int] = {}
            for term in tokens:
                tf[term] = tf.get(term, 0) + 1
            records.append(
                {
                    "doc_id": row["doc_id"],
                    "doc_name": row["doc_name"],
                    "category": row["category"] or "course",
                    "section": row["section"] or "",
                    "idx": row["idx"],
                    "text": row["text"],
                    "tf": tf,
                    "length": len(tokens),
                    "norm": 0.0,
                }
            )
            for term in tf:
                df[term] = df.get(term, 0) + 1

        n = len(records)
        idf = {
            term: math.log((n + 1) / (count + 1)) + 1.0
            for term, count in df.items()
        }
        for rec in records:
            norm = math.sqrt(
                sum((tf * idf[term]) ** 2 for term, tf in rec["tf"].items())
            )
            rec["norm"] = norm

        total_length = sum(r["length"] for r in records)
        self._chunks = records
        self._df = df
        self._idf = idf
        self._avgdl = (total_length / n) if n else 0.0

    def load_from_db(self) -> None:
        """启动时从数据库重建索引（历史文档可检索）。"""
        init_db(self._db_path)
        self._rebuild_index()

    # ── 文档管理 ──────────────────────────────────────────

    def add_document(self, name: str, text: str, category: str = "course") -> dict:
        """新增文档：插入 documents → 切块 → 写入 chunks → 重建索引。

        category: course（课程材料）/ thesis（论文文献）/ other。
        内容哈希去重：同一文本重复上传不会重复入库，直接返回已有记录（deduplicated=True）。
        """
        text = text or ""
        char_count = len(text)
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        chunks = chunk_text(text)

        with self._conn() as conn:
            existing = conn.execute(
                """
                SELECT id, name, category, char_count FROM documents
                WHERE content_hash = ? AND status = 'ready'
                """,
                (content_hash,),
            ).fetchone()
            if existing is not None:
                chunk_count = conn.execute(
                    "SELECT COUNT(*) AS n FROM chunks WHERE doc_id = ?", (existing["id"],)
                ).fetchone()["n"]
                return {
                    "id": existing["id"],
                    "name": existing["name"],
                    "category": existing["category"],
                    "char_count": existing["char_count"],
                    "chunk_count": chunk_count,
                    "deduplicated": True,
                }

            now = _now()
            cur = conn.execute(
                "INSERT INTO documents (name, status, char_count, category, content_hash, created_at) "
                "VALUES (?, 'ready', ?, ?, ?, ?)",
                (name, char_count, category, content_hash, now),
            )
            doc_id = cur.lastrowid
            for idx, chunk in enumerate(chunks):
                conn.execute(
                    "INSERT INTO chunks (doc_id, idx, text, section) VALUES (?, ?, ?, ?)",
                    (doc_id, idx, chunk["text"], chunk["section"]),
                )
            conn.commit()

        self._rebuild_index()
        return {
            "id": doc_id,
            "name": name,
            "category": category,
            "char_count": char_count,
            "chunk_count": len(chunks),
            "deduplicated": False,
        }

    def add_failed_document(self, name: str, char_count: int = 0, category: str = "course") -> dict:
        """记录解析失败 / 空文本的文档（status='failed'，无切片）。"""
        now = _now()
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO documents (name, status, char_count, category, created_at) "
                "VALUES (?, 'failed', ?, ?, ?)",
                (name, char_count, category, now),
            )
            conn.commit()
        return {
            "id": cur.lastrowid,
            "name": name,
            "status": "failed",
            "char_count": char_count,
            "category": category,
            "chunk_count": 0,
        }

    def list_documents(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT d.id, d.name, d.status, d.char_count, d.category, d.created_at,
                       COUNT(c.id) AS chunk_count
                FROM documents d
                LEFT JOIN chunks c ON c.doc_id = d.id
                GROUP BY d.id
                ORDER BY d.id DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_document(self, doc_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            conn.commit()
        deleted = cur.rowcount > 0
        if deleted:
            self._rebuild_index()
        return deleted

    # ── 检索 ──────────────────────────────────────────────

    def search(
        self,
        query: str,
        top_k: int = 5,
        category: str | None = None,
    ) -> list[dict]:
        """混合检索（BM25 × TF-IDF 余弦，RRF 融合 + 精确短语加权）。

        返回 [{doc_id, doc_name, category, section, chunk_text, score}]，按分数降序。
        category 非空时只检索该分类（course / thesis / other）的文档。
        """
        if not self._chunks:
            return []
        query_terms = tokenize(query)
        if not query_terms:
            return []

        pool = [
            rec for rec in self._chunks
            if not category or rec["category"] == category
        ]
        if not pool:
            return []
        # 注意：检索单元是 chunk，同一文档可有多个 chunk，故用 (doc_id, idx) 复合键
        rec_by_key = {(rec["doc_id"], rec["idx"]): rec for rec in pool}

        # 1) BM25 关键词路
        bm25 = [
            (rec, self._bm25(query_terms, rec))
            for rec in pool
        ]
        bm25 = [x for x in bm25 if x[1] > 0]
        bm25.sort(key=lambda x: x[1], reverse=True)

        # 2) TF-IDF 稀疏向量余弦路
        cosine = self._cosine_scores(query_terms, pool)
        cosine = [x for x in cosine if x[1] > 0]
        cosine.sort(key=lambda x: x[1], reverse=True)

        # 3) RRF 融合（按 chunk 聚合）
        fused: dict[tuple, float] = {}
        for rank, (rec, _) in enumerate(bm25):
            key = (rec["doc_id"], rec["idx"])
            fused[key] = fused.get(key, 0.0) + 1.0 / (_RRF_K + rank + 1)
        for rank, (rec, _) in enumerate(cosine):
            key = (rec["doc_id"], rec["idx"])
            fused[key] = fused.get(key, 0.0) + 1.0 / (_RRF_K + rank + 1)
        if not fused:
            return []

        # 4) 精确短语加权 + 排序
        phrase = re.sub(r"\s+", "", query)
        scored: list[tuple[dict, float]] = []
        for key, base in fused.items():
            rec = rec_by_key[key]
            boost = _PHRASE_BOOST if phrase and phrase in re.sub(r"\s+", "", rec["text"]) else 0.0
            scored.append((rec, base + boost))
        scored.sort(key=lambda x: x[1], reverse=True)

        return [
            {
                "doc_id": rec["doc_id"],
                "doc_name": rec["doc_name"],
                "category": rec["category"],
                "section": rec["section"],
                "chunk_text": rec["text"],
                "score": score,
            }
            for rec, score in scored[:top_k]
        ]

    def _cosine_scores(self, query_terms: list[str], pool: list[dict]) -> list[tuple[dict, float]]:
        """TF-IDF 稀疏向量余弦相似度（与文档向量同构，无需稠密模型）。"""
        if not self._idf:
            return []
        qtf: dict[str, int] = {}
        for term in query_terms:
            qtf[term] = qtf.get(term, 0) + 1
        qvec = {term: count * self._idf.get(term, 0.0) for term, count in qtf.items()}
        qnorm = math.sqrt(sum(v * v for v in qvec.values())) or 1.0

        results: list[tuple[dict, float]] = []
        for rec in pool:
            if rec["norm"] == 0:
                continue
            dot = sum(
                qvec[term] * rec["tf"].get(term, 0) * self._idf.get(term, 0.0)
                for term in qvec
            )
            if dot <= 0:
                continue
            results.append((rec, dot / (qnorm * rec["norm"])))
        return results

    def _bm25(self, query_terms: list[str], rec: dict) -> float:
        """标准 Okapi BM25 打分（以块为文档单元）。"""
        n = len(self._chunks)
        avgdl = self._avgdl or 1.0
        score = 0.0
        for term in query_terms:
            tf = rec["tf"].get(term, 0)
            if tf == 0:
                continue
            df = self._df.get(term, 0)
            if df == 0:
                continue
            idf = math.log(1.0 + (n - df + 0.5) / (df + 0.5))
            denom = tf + _K1 * (1.0 - _B + _B * rec["length"] / avgdl)
            score += idf * (tf * (_K1 + 1.0)) / denom
        return score


_kb: KnowledgeBase | None = None


def get_kb() -> KnowledgeBase:
    """模块级惰性单例：首次调用时从数据库加载索引。

    documents 路由与 knowledge_search 工具共享同一实例。
    """
    global _kb
    if _kb is None:
        _kb = KnowledgeBase(settings.db_path)
        _kb.load_from_db()
    return _kb
