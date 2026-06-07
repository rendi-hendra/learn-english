import os
from tqdm import tqdm
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import Chroma

PDF_FOLDER = "./data"
DB_PATH = "./chroma_db"

print("🚀 Starting PDF indexing...")

# =========================
# 1. LOAD PDF
# =========================
files = [f for f in os.listdir(PDF_FOLDER) if f.endswith(".pdf")]
all_docs = []

for file in tqdm(files, desc="📄 Loading PDFs"):
    path = os.path.join(PDF_FOLDER, file)
    loader = PyPDFLoader(path)
    docs = loader.load()

    # tambah metadata
    for d in docs:
        d.metadata["source"] = file

    all_docs.extend(docs)

print(f"✅ Loaded {len(all_docs)} pages")

# =========================
# 2. CHUNKING
# =========================
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)

chunks = []

for doc in tqdm(all_docs, desc="✂️ Chunking"):
    chunks.extend(splitter.split_documents([doc]))

print(f"✅ Total chunks: {len(chunks)}")

# =========================
# 3. EMBEDDING
# =========================
embedding = OllamaEmbeddings(model="nomic-embed-text")

# =========================
# 4. VECTOR DB (PERSIST)
# =========================
print("🧠 Building vector database...")

vector_db = Chroma.from_documents(
    documents=chunks,
    embedding=embedding,
    persist_directory=DB_PATH
)

print("💾 Saving database...")

vector_db.persist()

print("🎉 INDEXING COMPLETE!")
