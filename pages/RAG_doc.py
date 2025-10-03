import streamlit as st
from Extra.New_LLM_three import LLMConfig
from Extra.db_config import DBOperations
from langchain_chroma import Chroma
import time

db = DBOperations()
model = LLMConfig()

if "chats" not in st.session_state:
    st.session_state.chats = db.getChats()
if "active_chat" not in st.session_state:
    st.session_state.active_chat = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "vectors" not in st.session_state:
    st.session_state.vectors = {}

def load_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
load_css("styles/custom.css")


def stream_intro():
    intro = [
        "## 🤖 Welcome to QA Assistant\n",
        "Your intelligent partner for **testing, debugging, and quality checks**.\n\n",
        "Whether it's designing test cases, analyzing logs, or verifying functionality — I've got you covered. 🛠️\n\n",
        "👉 Click **Start New Chat** in the sidebar to begin a conversation.\n\n",
        "💡 *Tip: You can manage past chats from the sidebar and pick up right where you left off.*\n\n",
        "📂 *Use this assistant as your one-stop QA companion for faster, smarter testing workflows.*"
    ]
    for line in intro:
        for word in line.split(" "):
            yield word + " "
            time.sleep(0.09)  # typing speed
        yield "\n"

def displayMessages(chat_id):
    st.session_state.messages = db.getChatMessages(chat_id)

def handleNewChat():
    new_chat_id = db.createChats("Untitled chat")
    if new_chat_id:
        st.session_state.chats = db.getChats()
        st.session_state.active_chat = new_chat_id
        st.session_state.messages = []
        st.session_state.vectors[new_chat_id] = None
    else:
        st.error("Failed to create new chat.")
def handleDeleteChat(chat_id: str):
    success = db.delete_chat(chat_id) # deletion from db
    if success:
        st.session_state.chats = db.getChats()
        if st.session_state.active_chat == chat_id:
            st.session_state.messages = []
            # Auto switch to the first chat in chats
            if st.session_state.chats:
                st.session_state.active_chat = st.session_state.chats[0]["chat_id"]
                st.session_state.messages = db.getChatMessages(st.session_state.active_chat)
            else:
                st.session_state.active_chat = None
        if chat_id in st.session_state.vectors: # from vectors
            del st.session_state.vectors[chat_id]
with st.sidebar:
    st.write("CHATS")
    if st.button("Start New Chat", width="stretch"):
        handleNewChat()
    st.divider()
    for chat in st.session_state.chats:
        col1, col2 = st.columns([0.8,0.2])
        with col1:
            if st.button(chat["title"], key=f"chat_{chat['chat_id']}", width="stretch", type="primary" if st.session_state.active_chat == chat["chat_id"] else "secondary"):
                with st.spinner("loading..."):
                    displayMessages(chat["chat_id"])
                    st.session_state.active_chat = chat["chat_id"]
                    st.rerun()
        with col2:
            if st.button("X", key=f"del_chat_{chat['chat_id']}"):
                handleDeleteChat(chat["chat_id"])
                st.rerun()
if "active_chat" not in st.session_state or st.session_state.active_chat is None:
    st.write_stream(stream_intro)

if st.session_state.active_chat: ## Rest of the code comes here except for the sidebar since chat is in active state
    active_chat = next(
        (c for c in st.session_state.chats if c["chat_id"] == st.session_state.active_chat),
        None
    )
    if active_chat:
        # Load any existing retriever for this chat
        if active_chat["chat_id"] not in st.session_state.vectors:
            retriever = model.load_vector_store(active_chat["chat_id"])
            if retriever:
                st.session_state.vectors[active_chat["chat_id"]] = retriever
                st.info("Document retrieved")

        st.subheader("Upload FS documents")
        uploaded_files = st.file_uploader(
            "Choose PDF or TXT files",
            type=["pdf", "txt"],
            accept_multiple_files=True,
            key=f"uploader_{st.session_state.active_chat}" 
        )

        if uploaded_files:
            with st.spinner("Processing documents..."):
                retriever = model.process_files(uploaded_files, active_chat["chat_id"])
                st.session_state.vectors[active_chat["chat_id"]] = retriever
            st.success("Documents processed and stored successfully!")

        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        user_input = st.chat_input("Your message...")
        if user_input:
            if len(st.session_state.messages) == 1:
                # Create a shortened version for the title (max 40 chars)
                short_title = user_input[:15] + "..." if len(user_input) > 15 else user_input
                
                # Update the chat title in the database
                if db.update_chat_title(st.session_state.active_chat, short_title):
                    # Refresh the chats list to show the new title
                    st.session_state.chats = db.getChats()
            # For user message
            st.session_state.messages.append(
                {
                    "role": "user",
                    "content": user_input
                }
            )
            db.addMessage(active_chat["chat_id"], "user", user_input)
            with st.chat_message("user"):
                st.markdown(user_input)
            with st.chat_message("assistant"):
                # Streaming 
                placeholder = st.empty()
                partial_text = "" 
                with st.spinner("Thinking..."):
                    retriever = st.session_state.vectors.get(active_chat["chat_id"]) # fetches the retriever
                    chat_chain = model.get_chain(retriever, session_id=active_chat["chat_id"])

                    if not retriever:
                        placeholder.markdown("_Currently answering without context..._")
                    # Use streaming instead of invoke
                    for chunk in chat_chain.stream(
                        {"question": user_input},
                        {"configurable": {"session_id": active_chat["chat_id"]}}
                    ):
                        if chunk.content:
                            partial_text += chunk.content
                            placeholder.markdown(partial_text + "▌")
                placeholder.markdown(partial_text)
            # For bot message
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": partial_text
                }
            )
            db.addMessage(active_chat["chat_id"], "assistant", partial_text)
            # # Sync into LangChain history
            # history = model.get_session_history(active_chat["chat_id"])
            # history.add_user_message(user_input)
            # history.add_ai_message(bot_response.content)
            # print(history)
            st.rerun()



