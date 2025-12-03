from concurrent.futures.thread import ThreadPoolExecutor
from functools import partial
import requests
from bs4 import BeautifulSoup
from utils.logs import log

# 尝试导入langchain模块，如果没有则使用替代方案
try:
    from langchain.document_loaders import PyMuPDFLoader
    from langchain.retrievers import ArxivRetriever
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    
    class PyMuPDFLoader:
        """模拟PyMuPDFLoader的简单实现"""
        def __init__(self, file_path):
            self.file_path = file_path
        
        def load(self):
            return [{"page_content": f"这是PDF文件 {self.file_path} 的模拟内容。"}]
    
    class ArxivRetriever:
        """模拟ArxivRetriever的简单实现"""
        def __init__(self):
            pass
        
        def get_relevant_documents(self, query):
            return [{"page_content": f"这是arXiv关于'{query}'的模拟论文内容。"}]


class Scraper:
    """
    Scraper class to extract the content from the links
    """
    def __init__(self, cfg):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": cfg.user_agent
        })
        # 使用搜索超时时间作为网页抓取超时时间
        self.scrape_timeout = cfg.search_timeout

    def run(self, urls):
        """
        Extracts the content from the links
        """
        res = {}
        try:
            partial_extract = partial(self.extract_data_from_link, session=self.session)
            with ThreadPoolExecutor(max_workers=20) as executor:
                results = executor.map(partial_extract, urls)
            res = [result for result in results]
        except Exception as e:
            log.error(f"Error in scrape_urls: {e}")
        return res

    def extract_data_from_link(self, link, session):
        """
        Extracts the data from the link
        """
        content = ""
        try:
            if link.endswith(".pdf"):
                content = self.scrape_pdf_with_pymupdf(link)
            elif "arxiv.org" in link:
                doc_num = link.split("/")[-1]
                content = self.scrape_pdf_with_arxiv(doc_num)
            elif link:
                content = self.scrape_text_with_bs(link, session)

            if len(content) < 100:
                return {'url': link, 'raw_content': None}
            return {'url': link, 'raw_content': content}
        except Exception as e:
            return {'url': link, 'raw_content': None}

    def scrape_text_with_bs(self, link, session):
        response = session.get(link, timeout=self.scrape_timeout)
        soup = BeautifulSoup(response.content, 'lxml', from_encoding=response.encoding)

        for script_or_style in soup(["script", "style"]):
            script_or_style.extract()

        raw_content = self.get_content_from_url(soup)
        lines = (line.strip() for line in raw_content.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        content = "\n".join(chunk for chunk in chunks if chunk)
        return content

    def scrape_pdf_with_pymupdf(self, url) -> str:
        """Scrape a pdf with pymupdf

        Args:
            url (str): The url of the pdf to scrape

        Returns:
            str: The text scraped from the pdf
        """
        loader = PyMuPDFLoader(url)
        doc = loader.load()
        return str(doc)

    def scrape_pdf_with_arxiv(self, query) -> str:
        """Scrape a pdf with arxiv
        default document length of 70000 about ~15 pages or None for no limit

        Args:
            query (str): The query to search for

        Returns:
            str: The text scraped from the pdf
        """
        retriever = ArxivRetriever(load_max_docs=2, doc_content_chars_max=None)
        docs = retriever.get_relevant_documents(query=query)
        return docs[0].page_content

    def get_content_from_url(self, soup):
        """Get the text from the soup

        Args:
            soup (BeautifulSoup): The soup to get the text from

        Returns:
            str: The text from the soup
        """
        text = ""
        tags = ['p', 'h1', 'h2', 'h3', 'h4', 'h5']
        for element in soup.find_all(tags):  # Find all the <p> elements
            text += element.text + "\n"
        return text
