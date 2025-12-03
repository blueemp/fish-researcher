from typing import Dict, List

# 尝试导入langchain，如果没有则使用简单替代方案
try:
    from langchain.callbacks.manager import CallbackManagerForRetrieverRun
    from langchain.schema import Document
    from langchain.schema.retriever import BaseRetriever
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

# 确保基本类可用
if 'Document' not in globals():
    class Document:
        def __init__(self, page_content, metadata=None):
            self.page_content = page_content
            self.metadata = metadata or {}

if 'CallbackManagerForRetrieverRun' not in globals():
    class CallbackManagerForRetrieverRun:
        pass

if 'BaseRetriever' not in globals():
    class BaseRetriever:
        def __init__(self, **kwargs):
            # 简单的非Pydantic基类
            pass


class SearchAPIRetriever:
    """Search API retriever."""
    
    def __init__(self, pages=None, **kwargs):
        # 不继承BaseRetriever，避免Pydantic模型限制
        self.pages = pages or []

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun = None
    ) -> List[Document]:

        docs = [
            Document(
                page_content=page.get("raw_content", ""),
                metadata={
                    "title": page.get("title", ""),
                    "source": page.get("url", ""),
                },
            )
            for page in self.pages
        ]

        return docs
    
    def get_relevant_documents(self, query: str) -> List[Document]:
        """公共方法，用于兼容性"""
        return self._get_relevant_documents(query)
