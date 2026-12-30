"""Modular RAG Admissions Virtual Assistant service.

Pipeline:
1. Classify intent & detect sensitive/escalation triggers.
2. Retrieve relevant institutional KnowledgeDocument chunks (TF-IDF cosine similarity offline,
   swappable to sentence-transformers BGE embeddings).
3. Enrich context with live DB records (programs, deadlines, scholarships, and the student's
   own application status when authenticated).
4. Generate grounded answer with source citations via configured provider
   (OpenAI / Gemini if credentials are present, else deterministic grounded RAG template).
5. Automatically escalate low-confidence or sensitive queries to human counselors.
"""

from typing import Any, Optional
import logging

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.academic import AdmissionCycle, Program, Student
from app.models.application import Application
from app.models.auth import User
from app.models.engagement import KnowledgeDocument
from app.models.financial import Scholarship

logger = logging.getLogger(__name__)

SENSITIVE_KEYWORDS = {
    "visa rejection",
    "legal",
    "lawsuit",
    "disability accommodation",
    "discrimination",
    "emergency",
    "human counselor",
    "talk to a person",
    "speak to counselor",
    "appeal exception",
    "complaint",
    "mental health",
}


def _retrieve_knowledge_docs(db: Session, query: str, top_k: int = 4) -> list[tuple[KnowledgeDocument, float]]:
    # 1. Try pgvector similarity search on PostgreSQL when Bedrock embeddings are enabled
    if (
        settings.is_postgres
        and settings.pgvector_enabled
        and settings.embedding_provider.lower() == "bedrock"
    ):
        try:
            from sqlalchemy import text

            from app.integrations.bedrock_provider import get_bedrock_client

            q_vec = get_bedrock_client().embed_text(query)
            vec_literal = "[" + ",".join(f"{v:.6f}" for v in q_vec) + "]"
            rows = db.execute(
                text(
                    """
                    SELECT knowledge_document_id, (1 - (embedding <=> CAST(:qvec AS vector))) AS similarity
                    FROM knowledge_embeddings
                    ORDER BY embedding <=> CAST(:qvec AS vector)
                    LIMIT :lim
                    """
                ),
                {"qvec": vec_literal, "lim": top_k},
            ).fetchall()
            if rows:
                doc_ids = [r[0] for r in rows]
                docs_map = {
                    d.id: d
                    for d in db.query(KnowledgeDocument)
                    .filter(KnowledgeDocument.id.in_(doc_ids), KnowledgeDocument.is_active.is_(True))
                    .all()
                }
                return [(docs_map[r[0]], float(r[1])) for r in rows if r[0] in docs_map]
        except Exception as exc:
            logger.warning("pgvector search unavailable (%s); falling back to TF-IDF.", type(exc).__name__)

    # 2. Offline TF-IDF fallback (works seamlessly on SQLite and PostgreSQL without API keys)
    docs = db.query(KnowledgeDocument).filter(KnowledgeDocument.is_active.is_(True)).all()
    if not docs:
        return []
    corpus = [f"{d.title} {d.category} {' '.join(d.tags or [])} {d.content}" for d in docs]
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform(corpus + [query])
        sims = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
        ranked_idx = np.argsort(sims)[::-1][:top_k]
        return [(docs[int(i)], float(sims[int(i)])) for i in ranked_idx if sims[int(i)] > 0.03]
    except ValueError:
        return []


def _gather_live_db_context(db: Session, query: str, user: Optional[User]) -> tuple[list[str], list[dict[str, Any]]]:
    q_low = query.lower()
    snippets: list[str] = []
    sources: list[dict[str, Any]] = []

    if any(k in q_low for k in ("status", "my application", "application", "submitted", "missing")):
        if user and user.student_profile:
            apps = (
                db.query(Application)
                .options(joinedload(Application.program), joinedload(Application.documents))
                .filter(Application.student_id == user.student_profile.id)
                .all()
            )
            if apps:
                for a in apps:
                    req = set(a.program.required_documents or []) if a.program else set()
                    uploaded = {d.document_type.value for d in a.documents}
                    missing = sorted(req - uploaded)
                    missing_str = f" Missing docs: {', '.join(missing)}." if missing else " All required documents uploaded."
                    snippets.append(
                        f"Your application {a.application_number} for {a.program.name if a.program else 'Program'} "
                        f"is currently **{a.status.value}** (Fee: {a.fee_status.value}).{missing_str}"
                    )
                sources.append({"title": "Student Portal Application Record", "reference": "live-db://applications"})
            else:
                snippets.append("You currently have no applications on file. Visit **Programs** to start a new application.")

    if any(k in q_low for k in ("program", "course", "degree", "major", "tuition", "gpa", "eligib")):
        programs = db.query(Program).filter(Program.is_active.is_(True)).limit(6).all()
        if programs:
            lines = [
                f"- **{p.name}** ({p.code}, {p.degree_level}): Min GPA {p.min_gpa:.1f}, Tuition ${float(p.tuition_fee):,.0f}, App Fee ${float(p.application_fee):,.0f}"
                for p in programs
            ]
            snippets.append("Available programs include:\n" + "\n".join(lines))
            sources.append({"title": "Academic Program Catalog", "reference": "live-db://programs"})

    if any(k in q_low for k in ("deadline", "cycle", "when", "date", "intake", "fall", "spring")):
        cycles = db.query(AdmissionCycle).filter(AdmissionCycle.is_active.is_(True)).all()
        if cycles:
            lines = [
                f"- **{c.name}**: Application deadline {c.application_deadline.isoformat()}"
                + (f", Decision date {c.decision_date.isoformat()}" if c.decision_date else "")
                for c in cycles
            ]
            snippets.append("Active admission cycle deadlines:\n" + "\n".join(lines))
            sources.append({"title": "Admission Cycles Calendar", "reference": "live-db://admission_cycles"})

    if any(k in q_low for k in ("scholarship", "aid", "grant", "funding", "financial")):
        schols = db.query(Scholarship).filter(Scholarship.is_active.is_(True)).limit(5).all()
        if schols:
            lines = [
                f"- **{s.name}** ({s.category}): Up to ${float(s.amount):,.0f} (Min GPA {s.min_gpa:.1f})"
                for s in schols
            ]
            snippets.append("Featured scholarships & financial aid:\n" + "\n".join(lines))
            sources.append({"title": "Scholarships & Financial Aid Catalog", "reference": "live-db://scholarships"})

    return snippets, sources


def _generate_with_external_llm(question: str, context_text: str) -> tuple[Optional[str], Optional[str]]:
    provider = settings.ai_provider.lower()
    if provider == "bedrock":
        try:
            from app.integrations.bedrock_provider import get_bedrock_client

            res = get_bedrock_client().converse(
                system_prompt=(
                    "You are Nexgile-EduSage Admissions Assistant. Answer strictly using the provided "
                    "institutional context. Be concise, accurate, and cite sources. "
                    "Do not make final admission decisions."
                ),
                user_message=f"Context:\n{context_text}\n\nQuestion: {question}",
            )
            return res["text"], "bedrock"
        except Exception as exc:
            logger.warning("AWS Bedrock generation failed (%s); using grounded RAG fallback.", type(exc).__name__)

    if provider == "openai" and settings.openai_api_key:
        try:
            from openai import OpenAI  # type: ignore

            client = OpenAI(api_key=settings.openai_api_key)
            resp = client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are Nexgile-EduSage Admissions Assistant. Answer strictly using the provided "
                            "institutional context. Be concise, accurate, and cite sources."
                        ),
                    },
                    {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {question}"},
                ],
                temperature=0.2,
                max_tokens=450,
            )
            return resp.choices[0].message.content, "openai"
        except Exception as exc:
            logger.warning("OpenAI generation failed (%s); using grounded RAG fallback.", exc)

    if provider == "gemini" and settings.gemini_api_key:
        try:
            import google.generativeai as genai  # type: ignore

            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel(settings.gemini_model)
            prompt = (
                "You are Nexgile-EduSage Admissions Assistant. Answer strictly using the institutional context.\n\n"
                f"Context:\n{context_text}\n\nQuestion: {question}"
            )
            resp = model.generate_content(prompt)
            return getattr(resp, "text", None), "gemini"
        except Exception as exc:
            logger.warning("Gemini generation failed (%s); using grounded RAG fallback.", exc)

    return None, None


def answer_admission_query(db: Session, query: str, user: Optional[User] = None) -> dict[str, Any]:
    """Run the full RAG retrieval, optional LLM synthesis, citation, and escalation pipeline."""
    q_low = query.lower()
    sensitive_hit = next((kw for kw in SENSITIVE_KEYWORDS if kw in q_low), None)

    retrieved = _retrieve_knowledge_docs(db, query, top_k=settings.rag_top_k)
    live_snippets, live_sources = _gather_live_db_context(db, query, user)

    top_sim = retrieved[0][1] if retrieved else 0.0
    sources: list[dict[str, Any]] = list(live_sources)
    context_parts = list(live_snippets)

    for doc, score in retrieved:
        context_parts.append(f"[{doc.title}] {doc.content}")
        sources.append(
            {
                "title": doc.title,
                "category": doc.category,
                "reference": doc.source_reference,
                "relevance": round(score, 2),
            }
        )

    escalated = False
    escalation_reason = None
    if sensitive_hit:
        escalated = True
        escalation_reason = f"Sensitive or human-assistance keyword detected ('{sensitive_hit}')."
    elif not context_parts and top_sim < settings.rag_escalation_threshold:
        escalated = True
        escalation_reason = "Low retrieval confidence — forwarding to an admissions counselor."

    confidence = round(min(0.97, max(top_sim, 0.72 if live_snippets else top_sim)), 2)

    llm_answer, llm_provider = (None, None)
    if context_parts:
        llm_answer, llm_provider = _generate_with_external_llm(query, "\n\n".join(context_parts))

    if llm_answer:
        reply = llm_answer
        provider = llm_provider or "llm"
    elif context_parts:
        parts = []
        if live_snippets:
            parts.extend(live_snippets)
        if retrieved:
            parts.append("From our institutional knowledge base:")
            for doc, _ in retrieved[:2]:
                parts.append(f"**{doc.title}:** {doc.content}")
        reply = "\n\n".join(parts)
        provider = "rag-fallback"
    else:
        reply = (
            "I couldn't find an exact match in our institutional admission handbook for that question. "
            "I have flagged this conversation so a human admissions counselor can follow up with you shortly. "
            "Meanwhile, you can ask me about programs, eligibility, required documents, deadlines, scholarships, or your application status."
        )
        provider = "rag-fallback"

    if escalated and sensitive_hit:
        reply += (
            "\n\n*Note: This topic involves sensitive or personalized guidance, so I have escalated this "
            "conversation to a human counselor for direct follow-up.*"
        )

    return {
        "answer": reply,
        "sources": sources,
        "confidence_score": confidence,
        "escalated": escalated,
        "escalation_reason": escalation_reason,
        "provider": provider,
    }
