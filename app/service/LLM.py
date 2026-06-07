from typing import TypedDict
from langdetect import detect
from langgraph.graph import StateGraph, START, END
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage


# ==================================================
# CONFIG
# ==================================================

MODEL = "qwen2.5"

llm = ChatOllama(
    model=MODEL,
    temperature=0.1,
)


# ==================================================
# STATE
# ==================================================

class State(TypedDict):
    query: str
    language: str
    translation: str
    vocabulary: str
    grammar: str
    structure: str
    result: str


# ==================================================
# LANGUAGE DETECTOR
# ==================================================

def language_detector(state: State):

    try:
        lang = detect(state["query"])

        if lang == "id":
            detected = "Indonesian"
        else:
            detected = "English"

    except Exception:
        detected = "Indonesian"

    return {
        "language": detected
    }


# ==================================================
# TRANSLATOR
# ==================================================

def translator(state: State):

    source_lang = state["language"]

    target_lang = (
        "English"
        if source_lang == "Indonesian"
        else "Bahasa Indonesia"
    )

    messages = [
        SystemMessage(
            content=f"""
You are a professional translator.

Rules:
- Translate from {source_lang} to {target_lang}
- Return ONLY the translation
- No explanation
- No markdown
"""
        ),
        HumanMessage(content=state["query"])
    ]

    response = llm.invoke(messages)

    return {
        "translation": response.content.strip()
    }


# ==================================================
# VOCABULARY AGENT
# ==================================================

def vocabulary_agent(state: State):

    messages = [
        SystemMessage(
            content="""
Kamu adalah guru kosakata bahasa Inggris.

Tugas:
- Ambil semua kosakata yang ada di dalam kalimat.
- Pecah kosakata menjadi kata per kata.
- Berikan arti Bahasa Indonesia.
- Gunakan bullet list.

Contoh:

- train = kereta
- ticket = tiket
- i = saya
- am = adalah
- studying = belajar
- english = bahasa inggris
"""
        ),
        HumanMessage(
            content=f"""
Kalimat:

{state["translation"]}
"""
        )
    ]

    response = llm.invoke(messages)

    return {
        "vocabulary": response.content
    }


# ==================================================
# GRAMMAR AGENT
# ==================================================

def grammar_agent(state: State):

    messages = [
        SystemMessage(
            content="""
Kamu adalah guru grammar bahasa Inggris.

Tugas:
Kamu adalah parser grammar.

Tugasmu BUKAN menjawab pertanyaan.

Tugasmu HANYA menganalisis struktur grammar.

Jika kalimat berisi pertanyaan:
- Jangan menjawab pertanyaannya.
- Jangan memberikan informasi dunia nyata.
- Jangan memberikan opini.
- Hanya analisis grammar.
- Gunakan Bahasa Indonesia.

Kalimat:
I am studying English.

Pola:
Subject + Be + Verb-ing + Object

Komponen:
I -> Subject
am -> Be
studying -> Verb-ing
English -> Object

Penjabaran Pola:
Subject: Subjek adalah pelaku, orang, hewan, benda, atau sesuatu yang melakukan tindakan atau menjadi topik utama dalam kalimat.
Be: Bentuk kata kerja "to be" (am, is, are, was, were, be, been, being).
Verb-ing: Bentuk kata kerja yang ditambahkan akhiran -ing. Biasanya digunakan dalam Continuous Tense untuk menunjukkan tindakan yang sedang berlangsung.
Object: Sasaran yang menerima tindakan dari kata kerja.

Penjelasan:
Menggunakan Present Continuous Tense.

"""
        ),
        HumanMessage(
            content=state["translation"]
        )
    ]

    response = llm.invoke(messages)

    return {
        "grammar": response.content
    }


# ==================================================
# STRUCTURE AGENT
# ==================================================

def structure_agent(state: State):

    messages = [
        SystemMessage(
            content="""
Kamu adalah guru struktur kalimat.

Tugas:
- Pecah pola kalimat.
- Jelaskan bagian-bagiannya.
- Gunakan Bahasa Indonesia.
"""
        ),
        HumanMessage(
            content=state["translation"]
        )
    ]

    response = llm.invoke(messages)

    return {
        "structure": response.content
    }

# ==================================================
# FORMATTER
# ==================================================

def formatter(state: State):

    result = f"""
## Translation

{state["translation"]}

---

## Vocabulary

{state["vocabulary"]}

---

## Grammar

{state["grammar"]}

---

## Sentence Structure

{state["structure"]}
"""

    return {
        "result": result
    }


# ==================================================
# GRAPH
# ==================================================

graph = StateGraph(State)

graph.add_node("language_detector", language_detector)
graph.add_node("translator", translator)
graph.add_node("vocabulary_agent", vocabulary_agent)
graph.add_node("grammar_agent", grammar_agent)
graph.add_node("structure_agent", structure_agent)
graph.add_node("formatter", formatter)

graph.add_edge(START, "language_detector")
graph.add_edge("language_detector", "translator")

graph.add_edge("translator", "vocabulary_agent")
graph.add_edge("vocabulary_agent", "grammar_agent")
graph.add_edge("grammar_agent", "structure_agent")
graph.add_edge("structure_agent", "formatter")

graph.add_edge("formatter", END)

app = graph.compile()


# ==================================================
# CHAT LOOP
# ==================================================

print("✅ English Tutor Ready")
print("Ketik 'exit' untuk keluar.\n")

while True:

    query = input("Anda: ")

    if query.lower() == "exit":
        break

    state = {
        "query": query,
        "language": "",
        "translation": "",
        "vocabulary": "",
        "grammar": "",
        "structure": "",
        "result": ""
    }

    result = app.invoke(state)

    print("\n" + "=" * 60)
    print(result["result"])
    print("=" * 60 + "\n")