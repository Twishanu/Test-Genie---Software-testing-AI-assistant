from langchain_chroma import Chroma
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory

from Extra.db_config import DBOperations
db = DBOperations()

import uuid

import os

class LLMConfig:
    def __init__(self):
        self.model = ChatOllama(
            model="llama3.1:8b",
            temperature=0
        )
        self.embeddings = OllamaEmbeddings(model="nomic-embed-text")
        self.system_prompt_with_context = ChatPromptTemplate.from_messages([
            ("system", "You are a helpful AI assistant. Your role is: Senior Software QA Architect."
            #  "Your targeted Industry domain is: Retail."
             "Be polite and respectful"
             "Use the retrieved context to answer questions:\n\n{context}"),
            MessagesPlaceholder("history"),
            ("human", "{question}")
        ])
        self.system_prompt_without_context = ChatPromptTemplate.from_messages([
            ("system", "You are a helpful AI assistant. Your role is: Senior Software QA Architect."
            #  "Your targeted Industry domain is: Retail."
             "Be polite and respectful"
             "Use your General Knowledge to answer questions."),
            MessagesPlaceholder("history"),
            ("human", "{question}")
        ])
        self.store = {}

    def process_files(self, uploaded_files, chat_id):
        """Append uploaded documents into an existing retriever instead of recreating it."""
        documents = []
        os.makedirs("chroma_dbs", exist_ok=True)

        persist_dir = os.path.join("chroma_dbs", f"ChatID-{chat_id}")

        for uploaded_file in uploaded_files:
            file_path = f"temp_{uploaded_file.name}"
            with open(file_path, "wb") as f:
                f.write(uploaded_file.read())

            if uploaded_file.type == "application/pdf":
                loader = PyPDFLoader(file_path)
                docs = loader.load()
            elif uploaded_file.type == "text/plain":
                loader = TextLoader(file_path)
                docs = loader.load()
            else:
                continue
            documents.extend(docs)

        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        splits = text_splitter.split_documents(documents)

        if os.path.exists(persist_dir):
            vectorstore = Chroma(
                persist_directory=persist_dir,
                embedding_function=self.embeddings
            )
            vectorstore.add_documents(splits)
        else:
            vectorstore = Chroma.from_documents(
                splits,
                embedding=self.embeddings,
                persist_directory=persist_dir
            )

        return vectorstore.as_retriever()
    # Jodi already retrieve hoye thake age
    def load_vector_store(self, chat_id):
        persist_dir = os.path.join("chroma_dbs", f"ChatID-{chat_id}")
        if os.path.exists(persist_dir):
            vectorstore = Chroma(
                persist_directory=persist_dir,
                embedding_function=self.embeddings
            )
            return vectorstore.as_retriever()
        else:
            return None

    def get_session_history(self, session_id: str):
        if session_id not in self.store: # With db integration
            history = ChatMessageHistory()
            past_messages = db.getChatMessages(session_id)
            for past_message in past_messages:
                if past_message["role"] == "user":
                    history.add_user_message(past_message["content"])
                elif past_message["role"] == "assistant":
                    history.add_ai_message(past_message["content"])
            self.store[session_id] = history
        return self.store[session_id]

    def get_chain(self, retriever=None, session_id="abc_123"):
        if retriever is not None:
            params = {
                "context": lambda x: retriever.invoke(x["question"]),
                "question": lambda x: x["question"],
                "history": lambda x: x["history"]
            }
            chain = (params | self.system_prompt_with_context | self.model)
        else:
            params = {
                "question": lambda x: x["question"],
                "history": lambda x: x["history"]
            }
            chain = (params | self.system_prompt_without_context | self.model)
        return RunnableWithMessageHistory(
            chain,
            self.get_session_history,
            input_messages_key="question",
            history_messages_key="history",
        )
