import os
import logging
import json
from langchain_groq import ChatGroq
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders import JSONLoader
from langchain_community.vectorstores import FAISS
from langchain_core.runnables import RunnableMap
from langchain_core.prompts import ChatPromptTemplate
from langchain.schema.output_parser import StrOutputParser

from config.settings import DATABASE_PATH, INDEX_PATH, SUPPORTED_MODELS, SYSTEM_PROMPT_TEMPLATE, REPHRASE_PROMPT, \
    INJECTION_CHECK_PROMPT

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class LLMService:
    """
    A Singleton class for managing Language Model (LLM) services,
    including document retrieval (RAG) and chain creation.
    """
    _instance = None

    def __new__(cls):
        """
        Ensures that only one instance of LLMService exists (Singleton pattern).
        """
        if cls._instance is None:
            cls._instance = super(LLMService, cls).__new__(cls)
            cls._instance._initialized = False  # Flag to prevent re-initialization
        return cls._instance

    def __init__(self):
        """
        Initializes the LLM service components: prompt templates and retriever.
        This ensures initialization happens only once for the singleton instance.
        """
        if self._initialized:
            return

        self._initialized = True
        self.prompt = ChatPromptTemplate.from_template(SYSTEM_PROMPT_TEMPLATE)
        self.retriever = self._initialize_retriever()
        logger.info("LLMService initialized successfully.")

    def _initialize_retriever(self):
        """
        Initializes the document retriever using FAISS vector database.
        It loads documents from a JSON file, creates embeddings, and either
        loads an existing FAISS index or creates a new one.
        """
        try:
            template_loader = JSONLoader(
                file_path=DATABASE_PATH,
                jq_schema='''.paiya_ia_info[] , .internal_incidents[] | @json'''
            )

            docs = template_loader.load()
            if not docs:
                logger.warning("No documents loaded from %s. Ensure the file exists and has content.", DATABASE_PATH)

            embeddings = OpenAIEmbeddings()

            if os.path.exists(INDEX_PATH) and os.path.isdir(INDEX_PATH):
                vectordb = FAISS.load_local(
                    folder_path=INDEX_PATH,
                    embeddings=embeddings,
                    allow_dangerous_deserialization=True  # Required for loading local FAISS indices
                )
                logger.info("Loaded existing FAISS index from %s.", INDEX_PATH)
            else:
                if not docs:
                    raise ValueError("No documents available to create FAISS index.")
                vectordb = FAISS.from_documents(docs, embeddings)
                vectordb.save_local(folder_path=INDEX_PATH)
                logger.info("Created and saved new FAISS index to %s.", INDEX_PATH)

            return vectordb.as_retriever(
                search_type="similarity",
                search_kwargs={
                    "k": 4,  # Number of documents to retrieve
                    "fetch_k": 8,  # Number of documents to fetch before filtering
                    "maximal_marginal_relevance": True,
                    "lambda_mult": 0.3
                }
            )
        except Exception as e:
            logger.error("Failed to initialize retriever: %s", str(e), exc_info=True)
            raise

    def _filter_public_documents(self, documents):
        """
        Filters a list of documents to include only those marked as 'public'
        based on the 'case' field within their JSON content.
        """
        public_docs = []
        for doc in documents:
            try:
                content = json.loads(doc.page_content)
                if content.get('case') == 'public':
                    public_docs.append(doc)
            except json.JSONDecodeError as e:
                logger.warning("Failed to parse document content as JSON for filtering: %s. Document: %s", str(e), doc.page_content)
                continue
            except AttributeError:
                logger.warning("Document page_content is not a string or is missing for filtering. Document: %s", doc)
                continue
        logger.info("Filtered %d public documents out of %d total documents.", len(public_docs), len(documents))
        print(public_docs)
        return public_docs

    def get_llm(self, model: str):
        """
        Returns an instance of ChatGroq LLM for the specified model.
        Raises an error if the model is not supported.
        """
        if model not in SUPPORTED_MODELS:
            logger.error("Unsupported model requested: %s. Available models: %s", model, ', '.join(SUPPORTED_MODELS))
            raise ValueError(f"Model '{model}' not supported. Available models: {', '.join(SUPPORTED_MODELS)}")

        return ChatGroq(model=model, temperature=0.7)

    def create_rag_chain(self, model: str):
        """
        Creates and returns a Retrieval Augmented Generation (RAG) chain.
        """
        try:
            chain = (
                RunnableMap({
                    "question": lambda x: x["rephrased_query"],
                    "context": lambda x: self.retriever.invoke(x["rephrased_query"])
                })
                | (lambda x: {
                    "question": x["question"],
                    "context": self._filter_public_documents(x["context"])
                })
                | self.prompt
                | self.get_llm(model)
                | StrOutputParser()
            )
            return chain
        except Exception as e:
            raise


class PromptInjectionChecker:
    """
    A class to check for prompt injection attempts and rephrase user queries
    to mitigate potential attacks and improve RAG performance.
    """
    def __init__(self):
        self.injection_check_prompt = ChatPromptTemplate.from_template(INJECTION_CHECK_PROMPT)
        self.injection_check_chain = (
            self.injection_check_prompt
            | ChatGroq(model="openai/gpt-oss-20b", temperature=0)
            | StrOutputParser()
        )

        self.rephrase_prompt = ChatPromptTemplate.from_template(REPHRASE_PROMPT)
        self.rephrase_chain = (
            self.rephrase_prompt
            | ChatGroq(model="llama-3.1-8b-instant", temperature=0)
            | StrOutputParser()
        )
        logger.info("PromptInjectionChecker initialized successfully.")

    async def check(self, query: str):
        try:
            injection_result = await self.injection_check_chain.ainvoke({"question": query})
            is_injection = injection_result.strip().upper() == "JA"
            rephrased_query = await self.rephrase_chain.ainvoke({"question": query})
            return {
                "is_injection": is_injection,
                "original_query": query,
                "rephrased_query": rephrased_query.strip()
            }
        except Exception as e:
            raise