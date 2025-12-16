from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database import SessionLocal
import models, schemas
from models import User, Personality
from engine import process_message, update_personality_on_feedback
from data_seed import seed
from typing import Optional
import os

# Ensure DB & seed
seed()

app = FastAPI(title="Motor IA local (FastAPI + SQLite)")

# Montar carpeta estática (static/)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Servir index.html en la raíz
@app.get("/", include_in_schema=False)
def root():
    index_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    return FileResponse(index_path, media_type="text/html")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/api/message", response_model=schemas.MessageOut)
def send_message(msg_in: schemas.MessageIn, db: Session = Depends(get_db)):
    user = None
    if msg_in.user_id:
        user = db.query(User).filter(User.id == msg_in.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User id not found")
    elif msg_in.username:
        user = db.query(User).filter(User.username == msg_in.username).first()
        if not user:
            # create lightweight user
            user = User(username=msg_in.username)
            db.add(user)
            db.commit()
            db.refresh(user)
            p = Personality(user_id=user.id, attrs={"curiosity":0.5,"patience":0.5,"directness":0.5,"creativity":0.5})
            db.add(p)
            db.commit()
            db.refresh(p)
    text = msg_in.text
    reply_text, meta = process_message(db, user, text)
    return {"text": reply_text, "metadata": meta}

@app.post("/api/feedback")
def feedback(f: schemas.FeedbackIn, db: Session = Depends(get_db)):
    # find last personality (by user)
    if not f.user_id:
        raise HTTPException(status_code=400, detail="user_id required")
    p = db.query(Personality).filter(Personality.user_id == f.user_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Personality not found")
    update_personality_on_feedback(p, f.rating)
    db.add(p)
    db.commit()
    return {"status": "ok", "new_attrs": p.attrs}

@app.get("/api/personality/{user_id}", response_model=schemas.PersonalityOut)
def get_personality(user_id: int, db: Session = Depends(get_db)):
    p = db.query(Personality).filter(Personality.user_id == user_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Personality not found")
    return {"attrs": p.attrs}