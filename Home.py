import streamlit as st

def home():
    # def load_css(file_name):
    #     with open(file_name) as f:
    #         st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    # load_css("styles/custom.css")
    # Title
    st.title("QA Assistant...🤝")
    st.write("A Retrieval-Augmented Generation (RAG) approach for **Software QA Analysts**.")

    st.markdown("---")

    # Introduction
    st.header("📘 Our Use Case")
    st.write("""
    In our QA process, analysts often need to **read lengthy requirement documents**, 
    design **test cases**, and respond to questions from team members about 
    the product features.  
    This is both time-consuming and error-prone when done manually.
    
    With **RAG**, we enable the QA Analyst to instantly retrieve the most 
    relevant sections of requirement documents and generate **clear test cases** 
    or **answers to user questions**.
    """)

    st.markdown("---")

    # How it works
    st.header("⚙️ How It Works for QA Analysts")
    st.markdown("""
    1. 📂 **Ingest Requirement Docs** – Store requirement specifications in a vector database.  
    2. 🔍 **Smart Retrieval** – When the analyst asks a question (*e.g., “What are the login rules?”*), 
       the system fetches the most relevant sections.  
    3. 📝 **Test Case Design Aid** – Based on the retrieved context, the model helps draft 
       possible test cases for validation.  
    4. 🤝 **Assist Users** – The system answers queries from business or dev teams by 
       referencing the same documents.  
    """)

    st.markdown("---")

    # Benefits
    st.header("🚀 Benefits for QA Analysts")
    st.table({
        "Current Challenge": [
            "Reading large documents manually",
            "Difficulty tracing requirements",
            "Time taken to draft initial test cases",
            "Answering repetitive stakeholder questions"
        ],
        "With RAG": [
            "Quick retrieval of relevant sections",
            "Easier requirement traceability",
            "Draft test cases generated from docs",
            "Instant Q&A support based on requirements"
        ]
    })

    st.markdown("---")

    # Example QA Use Cases
    st.header("💡 Example Use Cases")
    st.markdown("""
    - ✅ **Requirement Clarification**: *“What validations are required for user registration?”*  
    - 📝 **Test Case Drafting**: Suggest test cases from the requirement section on payment flow.  
    - 🔍 **Quick Reference**: *“List the preconditions for password reset.”*  
    - 📊 **QA Support**: Help team members quickly understand requirements without 
      searching through the full document.  
    """)

    st.markdown("---")

    # Closing
    st.success("""
    ✅ With RAG, QA Analysts save time, reduce errors, and provide **faster test design 
    and requirement support** – ensuring the team always has reliable, 
    document-based answers at their fingertips.
    """)

# Run Home page
if __name__ == "__main__":
    home()
