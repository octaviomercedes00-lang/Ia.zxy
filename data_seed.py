from database import engine, SessionLocal
from models import Base, User, Personality, Snippet
import os

def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    # crear un usuario por defecto
    if not db.query(User).filter(User.username == "dev").first():
        u = User(username="dev")
        db.add(u)
        db.commit()
        db.refresh(u)
        p = Personality(user_id=u.id, attrs={"curiosity":0.6,"patience":0.7,"directness":0.6,"creativity":0.5})
        db.add(p)
        db.commit()

    # agregar snippets básicos Luau
    if not db.query(Snippet).filter(Snippet.title.like("%BindableEvent%")).first():
        s1 = Snippet(domain="luau",
                     title="Usar BindableEvent servidor->cliente",
                     tags=["events","luau","roblox"],
                     description="Ejemplo básico de BindableEvent para comunicación local.",
                     content="""-- Servidor
local event = Instance.new("BindableEvent")
event.Name = "MyEvent"
event.Parent = game:GetService("ReplicatedStorage")

-- Cliente
local replicated = game:GetService("ReplicatedStorage")
local ev = replicated:WaitForChild("MyEvent")
ev.Event:Connect(function(...)
    print("Evento recibido", ...)
end)
""")
        db.add(s1)

    # snippet explicativo
    if not db.query(Snippet).filter(Snippet.domain=="explain").first():
        s2 = Snippet(domain="explain",
                     title="Qué es Luau",
                     tags=["concept"],
                     content="Luau es una variante de Lua optimizada por Roblox para su runtime y para scripting en juegos. Tiene tipos opcionales, mejoras de rendimiento y un sistema de paquetes limitado.")
        db.add(s2)

    db.commit()
    db.close()
    print("DB seed completed.")

if __name__ == "__main__":
    seed()