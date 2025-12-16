from sqlalchemy.orm import Session
from models import User, Personality, Message, Snippet
from jinja2 import Template
import re
from typing import Tuple, Optional
import math

# ---------- Utilities ----------
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))

# ---------- Simple intent detection ----------
def detect_intent(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["luau", "roblox", "rbx", "script", "u8", "server", "client"]):
        return "code:luau"
    if any(k in t for k in ["código", "ejemplo", "snippet", "script"]):
        return "code"
    if any(k in t for k in ["explica", "qué es", "como funciona", "por qué"]):
        return "explain"
    if any(k in t for k in ["ayuda", "error", "bug", "no funciona", "issue"]):
        return "debug"
    return "chat"

# ---------- Retrieval ----------
def retrieve_snippet(db: Session, query: str, domain: Optional[str] = None, top=3):
    q = db.query(Snippet)
    if domain:
        q = q.filter(Snippet.domain == domain)
    results = q.all()
    # scoring simple por coincidencia de palabras
    query_tokens = set(re.findall(r"\w+", query.lower()))
    scored = []
    for s in results:
        content_tokens = set(re.findall(r"\w+", (s.title + " " + (s.description or "") + " " + s.content).lower()))
        score = len(query_tokens & content_tokens)
        scored.append((score, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [s for sc, s in scored[:top] if sc > 0] or results[:top]

# ---------- Response templates ----------
DEFAULT_TEMPLATES = {
    "explain": [
        "Claro. Aquí tienes una explicación concisa:\n\n{{body}}",
        "Buena pregunta. Explico en pocas palabras:\n\n{{body}}"
    ],
    "chat": [
        "Entiendo. {{small_talk}} {{suggest}}",
        "{{small_talk}} {{suggest}}"
    ],
    "code": [
        "Te dejo un ejemplo en {{domain}}:\n\n{{code}}",
        "Aquí tienes un snippet que puede ayudar:\n\n{{code}}"
    ]
}

# ---------- Personality-driven selection ----------
def choose_template(intent: str, personality: dict):
    pool = DEFAULT_TEMPLATES.get(intent.split(":")[0], DEFAULT_TEMPLATES["chat"])
    # weight choice by creativity
    creativity = personality.get("creativity", 0.5)
    # higher creativity -> pick later templates (more varied)
    idx = 0 if creativity < 0.6 else min(len(pool)-1, int(creativity * len(pool)))
    return pool[idx]

# ---------- Code rendering ----------
def render_snippet(snippet: Snippet, params: dict = None):
    params = params or {}
    t = Template(snippet.content)
    try:
        return t.render(**params)
    except Exception:
        # fallback raw content
        return snippet.content

# ---------- Personality evolution ----------
def update_personality_on_feedback(personality: Personality, rating: int, lr=0.05):
    # rating 1..5 -> normalized -1..1
    norm = (rating - 3) / 2.0
    attrs = personality.attrs or {}
    # heuristics: high rating increases directness & helpfulness, negative decreases
    attrs["directness"] = clamp(attrs.get("directness", 0.5) + lr * norm)
    attrs["patience"] = clamp(attrs.get("patience", 0.5) + lr * ( -norm * 0.2))  # if negative, maybe more patient
    attrs["creativity"] = clamp(attrs.get("creativity", 0.5) + lr * (norm * 0.3))
    attrs["curiosity"] = clamp(attrs.get("curiosity", 0.5) + lr * (0.1 * norm))
    personality.attrs = attrs

# ---------- Main pipeline ----------
def process_message(db: Session, user: Optional[User], text: str) -> Tuple[str, dict]:
    intent = detect_intent(text)
    # ensure personality
    if user is None:
        # anonymous persona default
        persona = {"curiosity": 0.5, "patience": 0.5, "directness": 0.5, "creativity": 0.5}
    else:
        persona = user.personality.attrs if user.personality else {"curiosity": 0.5, "patience": 0.5, "directness": 0.5, "creativity": 0.5}

    # record user message
    msg = Message(user_id=user.id if user else None, role="user", text=text, metadata={"intent": intent})
    db.add(msg)
    db.commit()
    db.refresh(msg)

    # pipeline behavior based on intent
    if intent.startswith("code"):
        domain = "luau" if "luau" in intent or "roblox" in intent or "code:luau" in intent else "code"
        snippets = retrieve_snippet(db, text, domain=domain, top=3)
        chosen = snippets[0] if snippets else None
        if chosen:
            code = render_snippet(chosen, params={"user_input": text})
            template = choose_template("code", persona)
            body = Template(template).render(domain=domain, code=code)
            metadata = {"domain": domain, "snippet_id": chosen.id}
            reply_text = body
        else:
            reply_text = "No tengo un snippet directo para eso, ¿puedes detallar más tu necesidad?"
            metadata = {}
    elif intent == "explain":
        snippets = retrieve_snippet(db, text, domain="explain", top=2)
        if snippets:
            chosen = snippets[0]
            body = chosen.content
        else:
            # fallback short rule-based explanation
            body = "Puedo explicar el concepto si me das el nombre exacto o un ejemplo. ¿Qué término quieres que explique?"
        template = choose_template("explain", persona)
        reply_text = Template(template).render(body=body)
        metadata = {"explain_hit": bool(snippets)}
    elif intent == "debug":
        # attempt to find snippets with typical fixes
        snippets = retrieve_snippet(db, text, domain="luau", top=3)
        if snippets:
            chosen = snippets[0]
            code = render_snippet(chosen, params={"user_input": text})
            reply_text = f"Posible causa y solución (heurística):\n\n{chosen.description or ''}\n\nEjemplo:\n{code}"
            metadata = {"debug_hit": True, "snippet_id": chosen.id}
        else:
            reply_text = "Descríbeme el error, el mensaje exacto y un fragmento del script y lo analizamos paso a paso."
            metadata = {"debug_hit": False}
    else:
        # chat: combine small talk + suggestion from snippets
        small_talk = "Interesante." if persona.get("curiosity", 0.5) > 0.4 else "OK."
        suggestions = retrieve_snippet(db, text, top=2)
        suggest_text = ""
        if suggestions:
            suggest_text = "Puedo mostrarte ejemplos como: " + ", ".join([s.title for s in suggestions[:2]])
        template = choose_template("chat", persona)
        reply_text = Template(template).render(small_talk=small_talk, suggest=suggest_text)
        metadata = {"suggestions": [s.id for s in suggestions[:2]]}

    # record agent message
    agent_msg = Message(user_id=user.id if user else None, role="agent", text=reply_text, metadata=metadata)
    db.add(agent_msg)
    db.commit()
    db.refresh(agent_msg)

    return reply_text, {"message_id": agent_msg.id, **metadata}