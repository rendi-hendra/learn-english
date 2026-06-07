from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaLLM

DB_PATH = "./chroma_db"
MODEL = "qwen2.5"

print("📡 Loading vector database...")

# =========================
# LOAD DB (NO PDF READ)
# =========================
embedding = OllamaEmbeddings(model="nomic-embed-text")

vector_db = Chroma(
    persist_directory=DB_PATH,
    embedding_function=embedding
)

llm = OllamaLLM(model=MODEL)

print("✅ Ready! AI is running...\n")

# =========================
# CHAT LOOP
# =========================
while True:
    query = input("Tanya AI (exit): ")

    if query.lower() == "exit":
        break

    # SEARCH
    results = vector_db.similarity_search(query, k=8)

    # context + metadata
    context = "\n\n".join([
        f"Sumber: {r.metadata.get('source', 'unknown')}\n{r.page_content}"
        for r in results
    ])

    # prompt
    prompt = f"""
Kamu adalah AI yang membaca novel.

Jawab berdasarkan cerita berikut:

{context}

Pertanyaan:
{query}
Jawab dengan detail dan sesuai cerita.
"""

    answer = llm.invoke(prompt)

    print("\n=== JAWABAN ===")
    print(answer)
    print("\n----------------------\n")
