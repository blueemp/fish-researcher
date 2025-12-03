from typing import List
from pathlib import Path
from utils.logs import log
from utils.util import PROJECT_ROOT
import pickle
import os

# 尝试导入faiss，如果没有则使用简单替代
try:
    import faiss
    from langchain.vectorstores.faiss import FAISS
    from langchain.schema import Document
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    
    # 如果langchain不可用，提供基本实现
    if 'Document' not in globals():
        class Document:
            def __init__(self, page_content, metadata=None):
                self.page_content = page_content
                self.metadata = metadata or {}
    
    if 'FAISS' not in globals():
        class FAISS:
            def __init__(self):
                self.documents = []
                self.index = None
                self.docstore = type('obj', (object,), {'_dict': {}})()
            
            @classmethod
            def from_texts(cls, texts, embeddings, metadatas=None):
                """从文本创建FAISS实例"""
                instance = cls()
                instance.add_texts(texts, metadatas)
                return instance
            
            def add_texts(self, texts, metadatas=None):
                for i, text in enumerate(texts):
                    doc = Document(text, metadatas[i] if metadatas else {})
                    self.documents.append(doc)
                    self.docstore._dict[i] = doc
            
            def similarity_search(self, query, k=4):
                # 简单的搜索，返回前k个文档
                return self.documents[:k]
            
            def similarity_search_with_score(self, query, k=4):
                """带分数的搜索，模拟实现"""
                # 简单的搜索，返回文档和模拟分数
                results = []
                for i, doc in enumerate(self.documents[:k]):
                    # 模拟相似度分数，越靠前的文档分数越高
                    score = 1.0 - (i * 0.1)
                    results.append((doc, score))
                return results
            
            def save_local(self, folder_path):
                """模拟保存到本地"""
                pass
            
            @classmethod
            def load_local(cls, folder_path, embeddings):
                """模拟从本地加载"""
                return cls()


class FaissStorage:
    """
    The memory storage with Faiss as ANN search engine
    """

    def __init__(self, task_id, embeddings):
        self.task_id: str = task_id
        self.mem_path: Path = Path(PROJECT_ROOT / f"mem/{self.task_id}/")
        self._initialized: bool = False
        self.embeddings = embeddings
        self.store: FAISS = None  # Faiss engine

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    def recover_memory(self, task_id: str) -> List[Document]:
        self.task_id = task_id
        self.mem_path = Path(PROJECT_ROOT / f"mem/{self.task_id}/")
        self.mem_path.mkdir(parents=True, exist_ok=True)
        self.store = self._load()
        documents = []
        for _id, document in self.store.docstore._dict.items():
            documents.append(document)
        self._initialized = True

        return documents

    def _get_index_and_store_fname(self):
        index_fpath = Path(self.mem_path / f'{self.task_id}.index')
        storage_fpath = Path(self.mem_path / f'{self.task_id}.pkl')
        return index_fpath, storage_fpath

    def _write(self, docs, metadatas):
        store = FAISS.from_texts(docs, self.embeddings, metadatas=metadatas)
        return store

    def _load(self):
        index_file, store_file = self._get_index_and_store_fname()
        if not (index_file.exists() and store_file.exists()):
            log.info("Missing at least one of index_file/store_file, load failed and return None")
            return None
        
        if FAISS_AVAILABLE:
            index = faiss.read_index(str(index_file))
            with open(str(store_file), "rb") as f:
                store = pickle.load(f)
            store.index = index
            return store
        else:
            # 模拟加载
            with open(str(store_file), "rb") as f:
                store = pickle.load(f)
            return store

    def persist(self):
        # create faiss persist directory
        if not self.mem_path.exists():
            self.mem_path.mkdir(parents=True, exist_ok=True)
        index_file, store_file = self._get_index_and_store_fname()
        store = self.store
        
        if FAISS_AVAILABLE:
            index = self.store.index
            faiss.write_index(store.index, str(index_file))
            store.index = None
            with open(store_file, "wb") as f:
                pickle.dump(store, f)
            store.index = index
        else:
            # 模拟保存
            with open(store_file, "wb") as f:
                pickle.dump(store, f)
        
        log.debug(f'Agent {self.task_id} persist memory into local')

    def add(self, documents: List[Document]) -> bool:
        """ add message into memory storage"""

        docs = [document.page_content for document in documents]
        metadatas = [document.metadata for document in documents]
        
        # 如果没有文档，直接返回
        if not docs:
            log.warning(f"Agent {self.task_id}'s memory_storage received empty documents, skipping")
            return False
            
        if not self.store:
            # init Faiss
            self.store = self._write(docs, metadatas)
            self._initialized = True
        else:
            self.store.add_texts(texts=docs, metadatas=metadatas)
        # self.persist()
        log.info(f"Agent {self.task_id}'s memory_storage add a message")

    def search_similar(self, query, k=4) -> List[Document]:
        """search for dissimilar messages"""
        if not self.store:
            return []
        resp = self.store.similarity_search_with_score(
            query=query,
            k=k
        )
        return [item for item, score in resp]

    def clean(self):
        index_fpath, storage_fpath = self._get_index_and_store_fname()
        if index_fpath and index_fpath.exists():
            index_fpath.unlink(missing_ok=True)
        if storage_fpath and storage_fpath.exists():
            storage_fpath.unlink(missing_ok=True)

        self.store = None
        self._initialized = False
        