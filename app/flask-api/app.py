import os
import json
from flask import Flask, jsonify, request
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import sessionmaker, declarative_base
import redis

app = Flask(__name__)

# --- Database setup ---
DB_USER = os.environ.get("POSTGRES_USER", "postgres")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "postgres")
DB_HOST = os.environ.get("POSTGRES_HOST", "localhost")
DB_NAME = os.environ.get("POSTGRES_DB", "todos")
DB_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:5432/{DB_NAME}"
engine = create_engine(DB_URL)
Session = sessionmaker(bind=engine)
Base = declarative_base()


class Todo(Base):
    __tablename__ = "todos"
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    done = Column(Boolean, default=False)


Base.metadata.create_all(engine)

# --- Redis setup (used as a simple cache) ---
redis_client = redis.Redis(
    host=os.environ.get("REDIS_HOST", "localhost"),
    port=int(os.environ.get("REDIS_PORT", 6379)),
    decode_responses=True,
)
CACHE_KEY = "todos:all"


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/todos", methods=["GET"])
def get_todos():
    cached = redis_client.get(CACHE_KEY)
    if cached:
        return jsonify({"source": "cache", "todos": json.loads(cached)})

    session = Session()
    todos = session.query(Todo).all()
    result = [{"id": t.id, "title": t.title, "done": t.done} for t in todos]
    session.close()

    redis_client.setex(CACHE_KEY, 30, json.dumps(result))  # cache for 30s
    return jsonify({"source": "db", "todos": result})


@app.route("/todos", methods=["POST"])
def create_todo():
    data = request.get_json()
    if not data or "title" not in data:
        return jsonify({"error": "title is required"}), 400

    session = Session()
    todo = Todo(title=data["title"], done=False)
    session.add(todo)
    session.commit()
    todo_id = todo.id
    session.close()

    redis_client.delete(CACHE_KEY)  # invalidate cache
    return jsonify({"id": todo_id, "title": data["title"], "done": False}), 201


@app.route("/todos/<int:todo_id>", methods=["PUT"])
def update_todo(todo_id):
    session = Session()
    todo = session.query(Todo).get(todo_id)
    if not todo:
        session.close()
        return jsonify({"error": "not found"}), 404

    data = request.get_json() or {}
    if "done" in data:
        todo.done = data["done"]
    if "title" in data:
        todo.title = data["title"]
    session.commit()
    session.close()

    redis_client.delete(CACHE_KEY)
    return jsonify({"message": "updated"})


@app.route("/todos/<int:todo_id>", methods=["DELETE"])
def delete_todo(todo_id):
    session = Session()
    todo = session.query(Todo).get(todo_id)
    if not todo:
        session.close()
        return jsonify({"error": "not found"}), 404

    session.delete(todo)
    session.commit()
    session.close()

    redis_client.delete(CACHE_KEY)
    return jsonify({"message": "deleted"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
