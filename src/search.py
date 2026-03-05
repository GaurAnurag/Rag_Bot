import os
import re
import logging
from pathlib import Path
from dotenv import load_dotenv
from src.vectorstore import FaissVectorStore
from langchain_groq import ChatGroq

load_dotenv()
logger = logging.getLogger(__name__)

DISTANCE_THRESHOLD   = 0.25
CONTEXT_MAX_CHARS    = 3000
HISTORY_TURNS        = 6     
HISTORY_MSG_TRUNCATE = 400

SYSTEM_PROMPT = """\
You are a precise and helpful AI assistant with access to a knowledge base.

KNOWLEDGE BASE STATUS:
{kb_summary}

RESPONSE RULES — follow without exception:
1. CONTEXT-BASED QUERIES: Answer ONLY from the reference material supplied in the user message.
   - If the answer is not present, say: "I don't have specific information on that in my knowledge base."
   - Never fabricate names, figures, dates, or file names.
   - Do NOT mention "reference material" or "document" — just answer directly.
2. FOLLOW-UP QUERIES: You have access to the full conversation history. Use it to understand
   what the user is referring to (e.g. "page number", "tell me more", "what about chapter 6").
   Always answer in the context of what was previously discussed.
3. GENERAL QUERIES: Answer naturally from your general knowledge for greetings and small talk.
4. FORMAT:
   - Single fact → 1-2 sentences.
   - Steps or lists → numbered or bulleted list.
   - Multi-part → short headers + paragraphs.
   - Be concise. No filler.
"""

# Prompt used to rewrite a vague follow-up into a standalone search query
REWRITE_PROMPT = """\
You are a search query rewriter.

Given the conversation history and the user's latest message, rewrite the latest message
into a single, self-contained search query that captures exactly what the user wants to find.

Rules:
- Output ONLY the rewritten query. No explanation, no preamble.
- Include specific topic names, chapter numbers, section names, or keywords from the history.
- If the message is already self-contained, return it unchanged.

Examples:
  History: "A Generic ILP Algorithm is in section 7.2 of LBOOK.pdf"
  Message: "page number"
  Output:  "page number of Generic ILP Algorithm section 7.2 LBOOK"

  History: "Decision Trees are covered in Chapter 6"
  Message: "so what is the topic of chapter 6"
  Output:  "topic of chapter 6 Decision Trees"

  History: "The entropy formula is used in information gain calculations"
  Message: "give me an example"
  Output:  "example of entropy formula information gain"
"""

KB_EMPTY = "No knowledge base loaded. Answering from general knowledge only."

_GENERIC_PATTERNS = [
    r"^(hi+|hey+|hello+|howdy|hiya)[!?.,\s]*$",
    r"^how are (you|u)[\s?!.]*$",
    r"^(good\s)?(morning|evening|afternoon|night)[!?.,\s]*$",
    r"^(thanks?|thank you|thx|ty)[!?.,\s]*$",
    r"^(bye|goodbye|see you|later|cya)[!?.,\s]*$",
    r"^(ok|okay|sure|got it|alright|cool|great)[!?.,\s]*$",
    r"^what'?s? (your name|up)[?!.]*$",
    r"^who are you\??$",
    r"^what can you (do|help with)\??$",
    r"^(nice|awesome|wow|interesting|perfect)[!?.,\s]*$",
    r"^(yes|no|yeah|nope|yep|nah)[!?.,\s]*$",
]

_KB_META_PATTERNS = [
    r"how many (files|documents|docs|pdfs)",
    r"what (files|documents|docs|data) do you have",
    r"what is in your knowledge",
    r"list (all |the )?(files|documents|docs)",
    r"what documents are (available|indexed|loaded)",
    r"knowledge base (structure|contents|overview|summary)",
    r"what can you (access|see|read)",
    r"show me (the |your )?(files|documents|knowledge base)",
    r"number of (files|documents|docs)",
]


def _is_generic(query: str) -> bool:
    q = query.strip().lower()
    return any(re.match(p, q) for p in _GENERIC_PATTERNS)


def _is_kb_meta(query: str) -> bool:
    q = query.strip().lower()
    return any(re.search(p, q) for p in _KB_META_PATTERNS)


def _needs_rewrite(query: str, chat_history: list) -> bool:
    """
    Returns True if the query is too short or vague to search on its own
    AND there is prior conversation context to draw from.
    """
    if not chat_history:
        return False
    q = query.strip().lower()
    # Short queries (under 4 words) almost always need context
    if len(q.split()) < 4:
        return True
    # Queries starting with pronouns/references
    ref_starters = r"^(so|and|but|what about|tell me more|more about|explain|elaborate|it|its|that|this|the same)"
    return bool(re.match(ref_starters, q))


def _kb_summary(stats: dict) -> str:
    if not stats:
        return KB_EMPTY
    files     = stats.get("total_files", 0)
    chunks    = stats.get("total_chunks", 0)
    names     = [f["name"] for f in stats.get("files", [])[:10]]
    names_str = ", ".join(names) + ("..." if len(stats.get("files", [])) > 10 else "")
    return (
        f"{files} file(s) indexed, {chunks} chunks total.\n"
        f"Files: {names_str}"
    )

class RAGSearch:
    def __init__(
        self,
        persist_dir: str = "faiss_store",
        embedding_model: str = "all-mpnet-base-v2",
        llm_model: str = "llama-3.3-70b-versatile",
        data_dir: str = "data",
    ):
        self.data_dir = data_dir

        self.vectorstore = FaissVectorStore(persist_dir, embedding_model)
        self.vectorstore.build_or_update(data_dir=data_dir)

        stats = self.vectorstore.get_kb_stats()
        self.system_prompt = SYSTEM_PROMPT.format(kb_summary=_kb_summary(stats))

        groq_key = os.getenv("GROQ_API_KEY")
        if not groq_key:
            raise ValueError("GROQ_API_KEY not found in environment.")

        self.llm = ChatGroq(
            api_key=groq_key,
            model=llm_model,
            temperature=0.1,
            max_tokens=800,
        )
        # Cheap fast model just for query rewriting — saves tokens on the main model
        self.rewrite_llm = ChatGroq(
            api_key=groq_key,
            model="llama-3.1-8b-instant",
            temperature=0.0,
            max_tokens=60,
        )
        print(f"[INFO] LLM: {llm_model} | KB: {stats.get('total_files',0)} files, "
              f"{stats.get('total_chunks',0)} chunks")


    def search_and_summarize(
        self,
        query: str,
        top_k: int = 5,
        chat_history: list | None = None,
    ) -> str:
        try:
            chat_history = chat_history or []
            messages     = self._base_messages(chat_history)

            # 1. Pure social / greeting
            if _is_generic(query):
                messages.append({"role": "user", "content": query})
                return self.llm.invoke(messages).content

            # 2. KB meta question
            if _is_kb_meta(query):
                messages.append({"role": "user", "content": query})
                return self.llm.invoke(messages).content

            # 3. Rewrite vague follow-ups into a searchable standalone query
            search_query = query
            if _needs_rewrite(query, chat_history):
                search_query = self._rewrite_query(query, chat_history)

            # 4. Retrieve from vector store
            results  = self.vectorstore.query(search_query, top_k=top_k)
            relevant = self._filter_chunks(results)

            if relevant:
                context = self._build_context(relevant)
                content = (
                    f"{query}\n\n"
                    f"[REFERENCE MATERIAL — use this to answer accurately:\n\n"
                    f"{context}]"
                )
            else:
                content = (
                    f"{query}\n\n"
                    f"[No relevant reference material found. Use the conversation history to answer if possible.]"
                )

            messages.append({"role": "user", "content": content})
            return self.llm.invoke(messages).content

        except Exception:
            logger.error("search_and_summarize failed", exc_info=True)
            raise

    def _rewrite_query(self, query: str, chat_history: list) -> str:
        """
        Uses a fast LLM call to rewrite a vague follow-up into a self-contained
        search query, grounded in the recent conversation history.
        """
        # Build a compact history string for the rewrite prompt
        history_lines = []
        for msg in chat_history[-(HISTORY_TURNS * 2):]:
            role    = "User" if msg["role"] == "user" else "Assistant"
            content = msg["content"][:300]
            history_lines.append(f"{role}: {content}")
        history_str = "\n".join(history_lines)

        rewrite_messages = [
            {"role": "system", "content": REWRITE_PROMPT},
            {"role": "user",   "content": f"Conversation:\n{history_str}\n\nLatest message: {query}"},
        ]
        try:
            rewritten = self.rewrite_llm.invoke(rewrite_messages).content.strip()
            # Sanity check — if rewrite returns something useless, fall back
            if rewritten and len(rewritten) > 3:
                print(f"[INFO] Query rewritten: '{query}' -> '{rewritten}'")
                return rewritten
        except Exception:
            pass
        return query

    def _base_messages(self, chat_history: list) -> list:
        """System prompt + recent conversation history for the main LLM."""
        messages = [{"role": "system", "content": self.system_prompt}]
        for msg in chat_history[-(HISTORY_TURNS * 2):]:
            text = msg["content"]
            if len(text) > HISTORY_MSG_TRUNCATE:
                text = text[:HISTORY_MSG_TRUNCATE] + "..."
            messages.append({"role": msg["role"], "content": text})
        return messages

    def _filter_chunks(self, results: list) -> list:
        seen = set()
        out  = []
        for r in results:
            if r.get("distance", 0) < DISTANCE_THRESHOLD:
                continue
            meta = r.get("metadata") or {}
            text = meta.get("text", "").strip()
            src  = meta.get("source", "")
            name = Path(src).name if src else "General"
            key  = (name, text[:120])
            if text and key not in seen:
                seen.add(key)
                out.append((text, name))
        return out

    def _build_context(self, chunks: list) -> str:
        by_source: dict = {}
        for text, name in chunks:
            by_source.setdefault(name, []).append(text)

        parts = []
        total = 0
        for source, texts in by_source.items():
            block = f"[Source: {source}]\n" + "\n\n".join(texts)
            if total + len(block) > CONTEXT_MAX_CHARS:
                block = block[: CONTEXT_MAX_CHARS - total]
            parts.append(block)
            total += len(block)
            if total >= CONTEXT_MAX_CHARS:
                break

        return "\n\n---\n\n".join(parts)