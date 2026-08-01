from dotenv import load_dotenv
import os
load_dotenv()  # carrega as variáveis do arquivo .env
from rotas.viagem import criar_viagem, criar_parada, listar_paradas, buscar_viagem, registrar_chegada_parada, status_parada
from rotas.auth import (
    criar_motorista, buscar_motorista_por_usuario, verificar_senha,
    verificar_codigo_totp, confirmar_totp, gerar_uri_qrcode
)
from flask import Flask, request, jsonify, render_template
from rotas.embarque import registrar_embarque, passageiros_fora_do_onibus
from flask import Flask, request, jsonify
import requests
from werkzeug.utils import secure_filename
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import qrcode
import io
import base64

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "chave-padrao-insegura-trocar")
# Configuração do Rate Limiting: limite geral por IP
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"]
)


# ---------------------- RECONHECIMENTO FACIAL (PASSAGEIRO) ----------------------

@app.route('/autenticar', methods=['POST'])
@limiter.limit("5 per minute")  # evita força bruta no reconhecimento facial
def autenticar():
    if 'foto' not in request.files:
        return jsonify({'erro': 'Nenhuma foto enviada'}), 400

    foto = request.files['foto']
    if foto.filename == '':
        return jsonify({'erro': 'Arquivo inválido'}), 400

    if not foto.content_type.startswith('image/'):
        return jsonify({'erro': 'O arquivo enviado não é uma imagem válida'}), 400

    # Novos campos: viagem_id (obrigatório), tipo (obrigatório: entrada/saida), parada_id (opcional)
    viagem_id = request.form.get('viagem_id')
    tipo = request.form.get('tipo')
    parada_id = request.form.get('parada_id')

    if not viagem_id or tipo not in ('entrada', 'saida'):
        return jsonify({'erro': 'campos obrigatórios: viagem_id, tipo (entrada ou saida)'}), 400

    try:
        url = 'http://localhost:5001/verificar'
        files = {'foto': (secure_filename(foto.filename), foto.stream, foto.content_type)}
        response = requests.post(url, files=files)

        if response.status_code != 200:
            return jsonify({'erro': 'Erro ao verificar a foto'}), 500

        dados = response.json()

        if dados.get('autenticado'):
            passageiro_id = dados.get('passageiro_id')
            embarque_id = registrar_embarque(
                passageiro_id=passageiro_id,
                viagem_id=viagem_id,
                parada_id=parada_id,
                tipo=tipo,
                status_facial='autenticado'
            )
            return jsonify({
                'mensagem': 'Acesso liberado! Bem-vindo.',
                'passageiro_id': passageiro_id,
                'tipo': tipo,
                'embarque_id': embarque_id
            })
        else:
            return jsonify({'mensagem': 'Rosto não reconhecido.'}), 401
    except requests.RequestException as e:
        return jsonify({'erro': f'Falha na comunicação com o serviço externo: {str(e)}'}), 500


# ---------------------- VIAGENS E PARADAS ----------------------
@app.route("/painel")
def painel_motorista():
    return render_template("painel_motorista.html")

@app.route("/viagem", methods=["POST"])
@limiter.limit("10 per hour")
def nova_viagem():
    dados = request.get_json()
    if not dados or not all(k in dados for k in ("origem", "destino", "data_hora_saida")):
        return jsonify({"erro": "campos obrigatórios: origem, destino, data_hora_saida"}), 400

    viagem_id = criar_viagem(dados["origem"], dados["destino"], dados["data_hora_saida"])
    return jsonify({"viagem_id": viagem_id, "mensagem": "viagem criada com sucesso"}), 201


@app.route("/viagem/<int:viagem_id>/parada", methods=["POST"])
def nova_parada(viagem_id):
    dados = request.get_json()
    if not dados or not all(k in dados for k in ("local", "duracao_minutos", "ordem")):
        return jsonify({"erro": "campos obrigatórios: local, duracao_minutos, ordem"}), 400

    if not buscar_viagem(viagem_id):
        return jsonify({"erro": "viagem não encontrada"}), 404

    parada_id = criar_parada(viagem_id, dados["local"], dados["duracao_minutos"], dados["ordem"])
    return jsonify({"parada_id": parada_id, "mensagem": "parada criada com sucesso"}), 201


@app.route("/viagem/<int:viagem_id>", methods=["GET"])
def detalhes_viagem(viagem_id):
    viagem = buscar_viagem(viagem_id)
    if not viagem:
        return jsonify({"erro": "viagem não encontrada"}), 404

    viagem["paradas"] = listar_paradas(viagem_id)
    return jsonify(viagem)


@app.route('/viagem/<int:viagem_id>/parada/<int:parada_id>/fora', methods=['GET'])
def listar_passageiros_fora(viagem_id, parada_id):
    """
    Lista quem desceu numa parada e ainda não reembarcou. Painel do motorista.
    """
    fora = passageiros_fora_do_onibus(viagem_id, parada_id)
    return jsonify({"passageiros_fora_do_onibus": fora})


# ---------------------- CADASTRO DO MOTORISTA (COM 2FA) ----------------------

@app.route("/motorista/cadastrar", methods=["POST"])
@limiter.limit("3 per hour")  # cadastro de motorista é raro, limite bem restrito
def cadastrar_motorista():
    """
    Cadastra um motorista novo. Retorna um QR Code (imagem base64) para
    configurar o 2FA no Google Authenticator / Microsoft Authenticator / Authy.
    """
    dados = request.get_json()
    if not dados or not all(k in dados for k in ("nome", "usuario", "senha")):
        return jsonify({"erro": "campos obrigatórios: nome, usuario, senha"}), 400

    if buscar_motorista_por_usuario(dados["usuario"]):
        return jsonify({"erro": "usuário já existe"}), 400

    resultado = criar_motorista(dados["nome"], dados["usuario"], dados["senha"])
    uri = gerar_uri_qrcode(resultado["totp_secret"], dados["usuario"])

    qr_img = qrcode.make(uri)
    buffer = io.BytesIO()
    qr_img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()

    return jsonify({
        "motorista_id": resultado["motorista_id"],
        "mensagem": "Motorista cadastrado. Escaneie o QR Code no app autenticador para ativar o 2FA.",
        "qrcode_base64": qr_base64,
        "totp_secret_manual": resultado["totp_secret"]
    }), 201


@app.route("/motorista/confirmar-2fa", methods=["POST"])
@limiter.limit("5 per minute")
def confirmar_2fa():
    """
    Confirma a ativação do 2FA: o motorista digita o primeiro código gerado
    pelo app autenticador, validando que configurou certo.
    """
    dados = request.get_json()
    if not dados or not all(k in dados for k in ("usuario", "codigo")):
        return jsonify({"erro": "campos obrigatórios: usuario, codigo"}), 400

    motorista = buscar_motorista_por_usuario(dados["usuario"])
    if not motorista:
        return jsonify({"erro": "usuário não encontrado"}), 404

    if verificar_codigo_totp(motorista["totp_secret"], dados["codigo"]):
        confirmar_totp(motorista["id"])
        return jsonify({"mensagem": "2FA ativado com sucesso!"})
    else:
        return jsonify({"erro": "código inválido"}), 401

@app.route("/parada/<int:parada_id>/chegada", methods=["POST"])
def marcar_chegada(parada_id):
    """
    O motorista chama essa rota quando o ônibus chega na parada.
    Começa a contar o tempo de parada a partir daqui.
    """
    registrar_chegada_parada(parada_id)
    return jsonify({"mensagem": "Chegada registrada. Contagem da parada iniciada."})


@app.route("/parada/<int:parada_id>/status", methods=["GET"])
def ver_status_parada(parada_id):
    """
    Consulta quanto tempo falta para a parada acabar.
    O app do passageiro pode chamar essa rota periodicamente para saber
    se já deve mostrar o alerta de retorno.
    """
    resultado = status_parada(parada_id)
    if not resultado:
        return jsonify({"erro": "parada não encontrada"}), 404

    return jsonify(resultado)

# ---------------------- LOGIN DO MOTORISTA (SENHA + 2FA) ----------------------

@app.route("/motorista/login", methods=["POST"])
@limiter.limit("5 per minute")  # trava tentativas de força bruta na senha
def login_motorista():
    """
    Login em duas etapas: usuário/senha primeiro, depois o código 2FA.
    Ambos devem ser enviados juntos nesta versão simplificada.
    """
    dados = request.get_json()
    if not dados or not all(k in dados for k in ("usuario", "senha", "codigo")):
        return jsonify({"erro": "campos obrigatórios: usuario, senha, codigo"}), 400

    motorista = buscar_motorista_por_usuario(dados["usuario"])
    if not motorista:
        return jsonify({"erro": "usuário ou senha inválidos"}), 401

    if not verificar_senha(motorista, dados["senha"]):
        return jsonify({"erro": "usuário ou senha inválidos"}), 401

    if not motorista["totp_confirmado"]:
        return jsonify({"erro": "2FA ainda não foi configurado para este usuário"}), 403

    if not verificar_codigo_totp(motorista["totp_secret"], dados["codigo"]):
        return jsonify({"erro": "código 2FA inválido"}), 401

    return jsonify({"mensagem": f"Login realizado com sucesso. Bem-vindo, {motorista['nome']}!"})


# ---------------------- TRATAMENTO DE ERRO DE RATE LIMIT ----------------------

@app.errorhandler(429)
def limite_excedido(e):
    return jsonify({"erro": "Muitas requisições. Aguarde um momento e tente novamente."}), 429


if __name__ == '__main__':
    app.run(debug=True, port=5000)