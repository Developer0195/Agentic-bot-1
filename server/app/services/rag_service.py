import os
from typing import List, Optional
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader, TextLoader, PyPDFLoader
from langchain_classic.chains import ConversationalRetrievalChain
from langchain_classic.memory import ConversationBufferMemory
from langchain_core.prompts import PromptTemplate
from app.config import (
    AI_PROVIDER, OPENAI_API_KEY, GOOGLE_API_KEY,
    OPENAI_MODEL, GEMINI_MODEL, VECTOR_STORE_PATH, KNOWLEDGE_BASE_PATH
)


class RAGService:
    """RAG Service for conversational AI with knowledge base"""
    
    def __init__(self):
        self.vector_store = None
        self.llm = None
        self.embeddings = None
        self._initialize_llm()
        self._initialize_vector_store()
    
    def _initialize_llm(self):
        """Initialize the LLM based on provider"""
        if AI_PROVIDER == "openai":
            self.llm = ChatOpenAI(
                model=OPENAI_MODEL,
                temperature=0.7,
                openai_api_key=OPENAI_API_KEY
            )
            self.embeddings = OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY)
        elif AI_PROVIDER == "gemini":
            self.llm = ChatGoogleGenerativeAI(
                model=GEMINI_MODEL,
                temperature=0.7,
                google_api_key=GOOGLE_API_KEY
            )
            self.embeddings = GoogleGenerativeAIEmbeddings(
                model="models/embedding-001",
                google_api_key=GOOGLE_API_KEY
            )
        else:
            raise ValueError(f"Unsupported AI provider: {AI_PROVIDER}")
    
    def _initialize_vector_store(self):
        """Initialize or load the vector store"""
        if os.path.exists(VECTOR_STORE_PATH):
            # Load existing vector store
            self.vector_store = FAISS.load_local(
                VECTOR_STORE_PATH,
                self.embeddings,
                allow_dangerous_deserialization=True
            )
        else:
            # Create new vector store from knowledge base
            if os.path.exists(KNOWLEDGE_BASE_PATH):
                self._create_vector_store_from_docs()
            else:
                print(f"Warning: Knowledge base path {KNOWLEDGE_BASE_PATH} does not exist")
    
    def _create_vector_store_from_docs(self):
        """Create vector store from documents in knowledge base"""
        # Load documents from knowledge base directory
        loader = DirectoryLoader(
            KNOWLEDGE_BASE_PATH,
            glob="**/*.txt",
            loader_cls=TextLoader
        )
        documents = loader.load()
        
        # Split documents into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        chunks = text_splitter.split_documents(documents)
        
        # Create vector store
        if chunks:
            self.vector_store = FAISS.from_documents(chunks, self.embeddings)
            # Save vector store
            os.makedirs(VECTOR_STORE_PATH, exist_ok=True)
            self.vector_store.save_local(VECTOR_STORE_PATH)
        else:
            print("Warning: No documents found in knowledge base")
    
    def add_documents(self, documents: List[str]):
        """Add new documents to the vector store"""
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        
        # Create document objects
        from langchain.schema import Document
        doc_objects = [Document(page_content=doc) for doc in documents]
        chunks = text_splitter.split_documents(doc_objects)
        
        if self.vector_store is None:
            self.vector_store = FAISS.from_documents(chunks, self.embeddings)
        else:
            self.vector_store.add_documents(chunks)
        
        # Save updated vector store
        os.makedirs(VECTOR_STORE_PATH, exist_ok=True)
        self.vector_store.save_local(VECTOR_STORE_PATH)
    
    def get_conversational_chain(self, session_id: str):
        """Create a conversational chain with memory"""
        memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )
        
        # Custom prompt for phone conversations
        prompt_template = """You are a helpful AI assistant engaged in a phone conversation. 
        Be conversational, friendly, and concise since this is a voice interaction.
        Use the following context and chat history to provide accurate responses.
        
        Context: {context}
        
        Chat History: {chat_history}
        
        Human: {question}
        
        AI Assistant: """
        
        PROMPT = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "chat_history", "question"]
        )
        
        if self.vector_store is None:
            # If no vector store, use LLM directly
            return None
        
        chain = ConversationalRetrievalChain.from_llm(
            llm=self.llm,
            retriever=self.vector_store.as_retriever(search_kwargs={"k": 3}),
            memory=memory,
            return_source_documents=False,
            combine_docs_chain_kwargs={"prompt": PROMPT}
        )
        
        return chain
    
    def generate_response(self, query: str, session_id: str, context: Optional[str] = None) -> str:
        """Generate a response for the given query"""
        chain = self.get_conversational_chain(session_id)
        
        if chain is None:
            # Fallback to direct LLM call if no vector store
            prompt = f"""You are a helpful AI assistant in a phone conversation.
            Be conversational, friendly, and concise.
            {f'Context: {context}' if context else ''}
            
            Human: {query}
            
            AI Assistant: """
            
            response = self.llm.invoke(prompt)
            return response.content
        
        result = chain.invoke({"question": query})
        return result["answer"]


# Global instance
rag_service = RAGService()