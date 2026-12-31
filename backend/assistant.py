"""Retrieval for general knowledge; deterministic API-equivalent analytics for numbers."""
import re
import os
from pathlib import Path
from functools import lru_cache
from datetime import date
from backend.analytics import filter_data,overview,products,countries,records
ROOT=Path(__file__).resolve().parents[1]

@lru_cache(maxsize=1)
def knowledge_index():
    from langchain_core.documents import Document
    from langchain_community.vectorstores import FAISS
    docs=[]
    for file in (ROOT/"rag_documents").glob("*.md"):
        for section in file.read_text(encoding="utf-8").split("\n# "):
            if not section.strip(): continue
            docs.append(Document(page_content=section.strip(), metadata={"source":file.name}))
    # The default offline embedding uses TF-IDF vectors; semantic mode is optional.
    if os.getenv("SEMANTIC_EMBEDDINGS") == "1":
        from langchain_huggingface import HuggingFaceEmbeddings
        embeddings=HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        mode="semantic"
    else:
        from langchain_core.embeddings import Embeddings
        from sklearn.feature_extraction.text import TfidfVectorizer
        class LocalEmbeddings(Embeddings):
            def __init__(self,texts):
                self.vectorizer=TfidfVectorizer(ngram_range=(1,2))
                self.vectorizer.fit(texts)
            def embed_documents(self,texts):
                return self.vectorizer.transform(texts).toarray().tolist()
            def embed_query(self,text):
                return self.embed_documents([text])[0]
        embeddings=LocalEmbeddings([d.page_content for d in docs])
        mode="lexical"
    return FAISS.from_documents(docs,embeddings),mode

def knowledge(question):
    try:
        index,mode=knowledge_index()
        scored=index.similarity_search_with_score(question,k=2)
        if mode=="lexical" and not any(index.embeddings.embed_query(question)):
            return {"answer":"No relevant information found in the project knowledge base.","sources":[],"mode":"unsupported"}
        docs=[doc for doc,score in scored if score<1.95] if mode=="lexical" else [doc for doc,score in scored]
        if not docs:
            return {"answer":"No relevant information found in the project knowledge base.","sources":[],"mode":"unsupported"}
        evidence=[d.page_content for d in docs]
        # Default is extractive, cited answer: no invented claims, no API key.
        # Optionally use a local or hosted OpenAI-compatible generation endpoint.
        if os.getenv("OLLAMA_MODEL"):
            from langchain_ollama import ChatOllama

            llm = ChatOllama(
                model=os.getenv("OLLAMA_MODEL"),
                temperature=0
            )

            prompt = (
                "Answer using only the provided evidence. "
                "Keep the answer concise and cite sources. "
                "If evidence is insufficient, say so.\n\n"
                + "\n\n".join(evidence)
                + "\n\nQuestion: " + question
            )

            answer = llm.invoke(prompt).content

            return {
                "answer": answer,
                "sources": list(dict.fromkeys(
                    d.metadata["source"] for d in docs
                )),
                "mode": "rag_generation"
            }
        if os.getenv("OPENAI_API_KEY"):
            from langchain_openai import ChatOpenAI
            llm=ChatOpenAI(model=os.getenv("RAG_MODEL","gpt-4o-mini"),temperature=0)
            prompt="Answer only from these excerpts, quote source names, state if unsupported.\n"+"\n\n".join(evidence)+"\nQuestion: "+question
            answer=llm.invoke(prompt).content
            return {"answer":answer,"sources":evidence,"mode":"rag_generation"}
        return {"answer":"\n\n".join(evidence),"sources":list(dict.fromkeys(d.metadata["source"] for d in docs)),"mode":mode+"_retrieval"}
    except Exception as exc:
        return {"answer":"Knowledge retrieval is not ready. Install requirements-rag.txt and ensure the embedding model is available. Analytics questions still work.","sources":[],"mode":"retrieval_unavailable","detail":type(exc).__name__}

def answer(question,start=None,end=None,country=None):
    q=question.lower().strip()
    # Explicit date-filter selection avoids silently interpreting relative quarters.
    if re.search(r"\b(this|last|previous|current)\s+(quarter|year|month|week)\b",q) and not (start and end):
        return {"answer":"This dataset is historical. Please select a concrete start and end date for that period.","sources":[],"mode":"clarification"}
    if re.search(r"\b(profit|margin|stock.on.hand|inventory turnover|sell.through|stockout)\b",q) and (re.search(r"\b(our|dataset|total|calculate|how much|how many)\b",q) or not re.search(r"\b(what is|define|explain|how to)\b",q)):
        return {"answer":"Cannot calculate that from this dataset: cost and inventory balances are not available.","sources":["StockPulse data dictionary"],"mode":"unsupported"}
    if re.search(r"\b(what is|what does|define|explain|how to|how can|meaning)\b",q) and not re.search(r"\b(our|dataset|total|during|in [0-9]{4})\b",q):
        return knowledge(question)
    # Restrict numeric routes to supported intent patterns; unknown questions are not guessed.
    product_intent = bool(re.search(r"\b(top|best|highest|most|leading|low|lowest|bottom|worst)\b",q) and re.search(r"\b(products?|items?)\b",q))
    country_intent = bool(re.search(r"\b(top|best|highest|most|leading)\b",q) and re.search(r"\b(countr(y|ies)|markets?)\b",q))
    metric_intent = bool(re.search(r"\b(revenue|sales|orders|customers|aov|returns?)\b",q) and re.search(r"\b(how much|how many|total|what was|show|calculate|our|dataset)\b",q))
    if product_intent or country_intent or metric_intent:
        # Reject unsupported embedded period text instead of giving all-time figures.
        if re.search(r"\b(20\d\d|quarter|january|february|march|april|may|june|july|august|september|october|november|december)\b",q) and not (start and end):
            return {"answer":"Set the date filters to the requested historical period first.","sources":[],"mode":"clarification"}
        df=filter_data(start,end,country)
        scope=f"{start or '2009-12-01'} to {end or '2011-12-09'}, {country or 'all countries'}"
        if product_intent:
            p=products(df)
            if re.search(r"\b(low|lowest|bottom|worst)\b",q): p=p.sort_values("net_revenue")
            if re.search(r"\b(quantity|units)\b",q): p=p.sort_values("units_sold",ascending=bool(re.search(r"\b(low|lowest|bottom|worst)\b",q)))
            top=p.head(5)
            result=records(top)
            message="Product ranking for "+scope+" (five results; see data below)."
        elif country_intent:
            result=records(countries(df).head(5));message="Country ranking by net merchandise revenue for "+scope
        else:
            result=overview(df);message="Calculated sales KPIs for "+scope
        return {"answer":message,"data":result,"sources":["Analytics functions on cleaned merchandise transactions; "+scope],"mode":"analytics_tool"}
    return knowledge(question)
