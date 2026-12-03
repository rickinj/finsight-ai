
from flask import Flask, render_template, request, jsonify

from rag_engine import answer_question

app = Flask(__name__)


# ------------------------------------------
# 1. HOME PAGE
# ------------------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# ------------------------------------------
# 2. CHAT API
# ------------------------------------------

@app.route("/api/chat", methods=["POST"])
def chat():

    try:

        data = request.get_json(silent=True) or {}

        question = data.get("message", "").strip()

        history = data.get("history", [])

        if not question:

            return jsonify({
                "error": "Please enter a question."
            }), 400

        # Keep only recent, valid conversation messages.
        history = [
            message
            for message in history[-6:]
            if isinstance(message, dict)
            and message.get("role") in ["user", "assistant"]
            and isinstance(message.get("content"), str)
        ]

        # Run the RAG pipeline.
        result = answer_question(
            question,
            history
        )

        return jsonify({
            "answer": result["answer"],
            "sources": result["sources"]
        })

    except Exception as e:

        print("Chatbot Error:", str(e))

        return jsonify({
            "error": (
                "Something went wrong while processing "
                "your question. Please check the server "
                "terminal for details."
            )
        }), 500


# ------------------------------------------
# 3. RUN FLASK APPLICATION
# ------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
