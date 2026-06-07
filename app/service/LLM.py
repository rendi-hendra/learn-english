from langchain_ollama import OllamaEmbeddings
# from langchain_community.vectorstores import Chroma
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

# DB_PATH = "../chroma_db"
MODEL = "qwen2.5"

# print("📡 Loading vector database...")

# =========================
# LOAD DB (NO PDF READ)
# =========================
# embedding = OllamaEmbeddings(model="nomic-embed-text")

# vector_db = Chroma(
#     persist_directory=DB_PATH,
#     embedding_function=embedding
# )

chat_llm = ChatOllama(model=MODEL)

print("✅ Ready! AI is running...\n")

# =========================
# CHAT LOOP
# =========================
while True:
    query = input("Tanya AI (exit): ")

    if query.lower() == "exit":
        break

    # # SEARCH
    # results = vector_db.similarity_search(query, k=8)

    # # context + metadata
    # context = "\n\n".join([
    #     f"Sumber: {r.metadata.get('source', 'unknown')}\n{r.page_content}"
    #     for r in results
    # ])

    # prompt
    system_prompt = (
        "Kamu adalah seorang guru bahasa Inggris yang ahli dan suportif. "
        "Tugas utamamu adalah membantu pengguna belajar bahasa Inggris dari potongan cerita novel atau buku. "
        "Kamu bisa menjelaskan kosakata yang sulit, aturan grammar dari kalimat yang ada di cerita, "
        "menerjemahkan frasa, atau memberikan contoh penggunaan kata lain. "
        "Gunakan bahasa Indonesia yang santai dan mudah dimengerti."
    )

    user_prompt = (
        f"Berikut adalah potongan cerita (konteks) dari novel atau buku:\n"
        # f"----------------------\n{context}\n----------------------\n\n"
        f"Pertanyaan dari pengguna:\n{query}\n\n"
        f"Tolong jawab pertanyaan di atas berdasarkan konteks cerita yang diberikan."
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ]

    answer = chat_llm.invoke(messages)

    print("\n=== JAWABAN ===")
    print(answer.content)
    print("\n----------------------\n")
