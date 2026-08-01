# app_reconhecimento.py
# Servidor dedicado exclusivamente ao reconhecimento facial (porta 5001)

from flask import Flask, request, jsonify
from rotas.reconhecimento import carregar_rostos_conhecidos, verificar_passageiro

app = Flask(__name__)

# Carrega os rostos conhecidos uma vez, ao iniciar o servidor
rostos_conhecidos = carregar_rostos_conhecidos()
print(f"{len(rostos_conhecidos)} passageiro(s) carregado(s) da pasta 'usuarios/'")


@app.route("/")
def home():
    return jsonify({"status": "online", "servico": "reconhecimento facial"})


@app.route("/verificar", methods=["POST"])
def verificar():
    """
    Recebe uma foto e retorna se reconheceu algum passageiro cadastrado.
    """
    if "foto" not in request.files:
        return jsonify({"erro": "nenhuma foto enviada"}), 400

    foto = request.files["foto"]
    id_passageiro, status = verificar_passageiro(foto, rostos_conhecidos)

    if status == "autenticado":
        return jsonify({"autenticado": True, "passageiro_id": id_passageiro})
    else:
        return jsonify({"autenticado": False, "motivo": status}), 401


if __name__ == "__main__":
    app.run(debug=True, port=5001)