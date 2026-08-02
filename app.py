from rotas.passageiro import criar_passageiro, buscar_passageiro_por_cpf, listar_passageiros
from dotenv import load_dotenv
import os
load_dotenv()
from rotas.viagem import criar_viagem, criar_parada, listar_paradas, buscar_viagem, registrar_chegada_parada, status_parada
from rotas.auth import (
    criar_motorista, buscar_motorista_por_usuario, verificar_senha,
    verificar_codigo_totp, confirmar_totp, gerar_uri_qrcode
)
from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from rotas.embarque import registrar_embarque, passageiros_fora_do_onibus
import requests
from utils.auth_middleware import login_required
from utils.validators import validar_cpf, validar_campos_obrigatorios
from utils.error_handlers import registrar_handlers
from utils.logger import setup_logger
from flask_swagger_ui import get_swaggerui_blueprint
from flask_cors import CORS
import time
from werkzeug.utils import secure_filename
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from datetime import timedelta
import qrcode
import io
import base64

app = Flask(__name__)

_secret_key = os.getenv("FLASK_SECRET_KEY")
if not _secret_key:
    raise RuntimeError(
        "FLASK_SECRET_KEY não definida. Defina essa variável de ambiente antes de iniciar o servidor.\n"
        "Exemplo: export FLASK_SECRET_KEY=$(python -c \"import secrets; print(secrets.token_hex(32))\")"
    )
app.secret_key = _secret_key
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

registrar_handlers(app)
setup_logger(app)

# CORS — permite que o app .NET MAUI e outros clientes móveis/web consumam a API
# Rotas de API liberadas para qualquer origem; painel HTML restrito
_cors_origins = os.getenv("CORS_ORIGINS", "*")
CORS(app, resources={
    r"/autenticar":            {"origins": _cors_origins},
    r"/passageiro/*":          {"origins": _cors_origins},
    r"/viagem/*":              {"origins": _cors_origins},
    r"/viagem":                {"origins": _cors_origins},
    r"/parada/*":              {"origins": _cors_origins},
    r"/motorista/login":       {"origins": _cors_origins},
    r"/health":                {"origins": "*"},
}, supports_credentials=False)

# ── Swagger UI (/docs) ──────────────────────────────────────────
swaggerui = get_swaggerui_blueprint(
    "/docs",
    "/static/openapi.yaml",
    config={"app_name": "Sistema Ônibus Rodoviário — API"},
)
app.register_blueprint(swaggerui, url_prefix="/docs")


@app.before_request
def _iniciar_timer():
    request._start_time = time.time()


@app.after_request
def _log_requisicao(response):
    duracao_ms = round((time.time() - getattr(request, "_start_time", time.time())) * 1000)
    app.logger.info(
        "requisicao",
        extra={
            "method": request.method,
            "route": request.path,
            "status": response.status_code,
            "duration_ms": duracao_ms,
        }
    )
    return response
# Configuração do Rate Limiting: limite geral por IP
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"]
)


# ---------------------- LOGIN E APRESENTAÇÃO ----------------------

@app.route("/", methods=["GET"])
def login_page():
    if "motorista_id" in session:
        return redirect(url_for("painel_motorista"))
    return render_template("login.html", erro=None)


@app.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
@limiter.limit("20 per hour")
def fazer_login():
    usuario = request.form.get("usuario", "").strip()
    senha = request.form.get("senha", "")
    codigo = request.form.get("codigo", "").strip()

    ERRO_GENERICO = "Usuário, senha ou código 2FA inválidos."

    motorista = buscar_motorista_por_usuario(usuario)
    if not motorista or not verificar_senha(motorista, senha):
        app.logger.warning(
            "falha_autenticacao",
            extra={"ip_cliente": request.remote_addr, "motivo": "usuario_ou_senha_invalidos"}
        )
        return render_template("login.html", erro=ERRO_GENERICO), 401

    # 2FA sempre obrigatório se confirmado; bloqueia acesso se ainda não configurado
    if not motorista["totp_confirmado"]:
        app.logger.warning(
            "falha_autenticacao",
            extra={"ip_cliente": request.remote_addr, "motivo": "2fa_nao_configurado"}
        )
        return render_template("login.html", erro="2FA não configurado. Configure antes de acessar o painel."), 403

    if not codigo or not verificar_codigo_totp(motorista["totp_secret"], codigo):
        app.logger.warning(
            "falha_autenticacao",
            extra={"ip_cliente": request.remote_addr, "motivo": "codigo_2fa_invalido"}
        )
        return render_template("login.html", erro=ERRO_GENERICO), 401

    session.permanent = True
    session["motorista_id"] = motorista["id"]
    session["motorista_nome"] = motorista["nome"]
    return redirect(url_for("painel_motorista"))


# ---------------------- RECONHECIMENTO FACIAL (PASSAGEIRO) ----------------------
@app.route("/passageiro/cadastrar", methods=["POST"])
@limiter.limit("10 per hour")
def cadastrar_passageiro():
    """
    Cadastra um passageiro novo, com nome, CPF, telefone e foto de referência.
    A foto é salva na pasta 'usuarios/', nomeada com o ID do passageiro,
    e o serviço de reconhecimento facial é avisado para recarregar.
    """
    nome = request.form.get('nome')
    cpf = request.form.get('cpf')
    telefone = request.form.get('telefone')
    foto = request.files.get('foto')

    if not nome or not cpf or not foto:
        return jsonify({"erro": "campos obrigatórios: nome, cpf, foto"}), 400

    if not foto.content_type.startswith('image/'):
        return jsonify({"erro": "o arquivo enviado não é uma imagem válida"}), 400

    if len(nome) > 120:
        return jsonify({"erro": "Campo 'nome' excede 120 caracteres"}), 422

    if telefone and len(telefone) > 20:
        return jsonify({"erro": "Campo 'telefone' excede 20 caracteres"}), 422

    if not validar_cpf(cpf):
        return jsonify({"erro": "CPF inválido: formato ou dígitos verificadores incorretos"}), 422

    if buscar_passageiro_por_cpf(cpf):
        return jsonify({"erro": "já existe um passageiro cadastrado com esse CPF"}), 400

    # Cadastra primeiro sem a foto, para obter o ID gerado
    passageiro_id = criar_passageiro(nome, cpf, telefone, foto_referencia="")

    # Salva a foto usando o ID do passageiro como nome do arquivo
    caminho_foto = f"usuarios/{passageiro_id}.jpg"
    foto.save(caminho_foto)

    # Atualiza o registro com o caminho da foto salva
    conexao = __import__('database.conexao', fromlist=['conectar']).conectar()
    cursor = conexao.cursor()
    cursor.execute("UPDATE passageiro SET foto_referencia = ? WHERE id = ?", (caminho_foto, passageiro_id))
    conexao.commit()
    conexao.close()

    # Avisa o serviço de reconhecimento facial para recarregar as fotos
    try:
        requests.post("http://localhost:5001/recarregar")
    except requests.RequestException:
        pass  # o cadastro já foi salvo; a recarga pode ser feita manualmente depois

    return jsonify({
        "passageiro_id": passageiro_id,
        "mensagem": "Passageiro cadastrado com sucesso."
    }), 201


@app.route("/passageiro/listar", methods=["GET"])
def listar_passageiros_rota():
    return jsonify(listar_passageiros())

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
    except requests.exceptions.ConnectionError:
        return jsonify({'erro': 'Serviço de reconhecimento facial indisponível.'}), 503
    except requests.RequestException as e:
        return jsonify({'erro': f'Falha na comunicação com o serviço externo: {str(e)}'}), 500


# ---------------------- VIAGENS E PARADAS ----------------------
@app.route("/painel")
@login_required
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

    session.permanent = True
    session["motorista_id"] = motorista["id"]
    session["motorista_nome"] = motorista["nome"]
    return jsonify({"mensagem": f"Login realizado com sucesso. Bem-vindo, {motorista['nome']}!"})


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))


@app.route("/health")
def health_check():
    """Health check para Render, Railway e sistemas de monitoramento."""
    from database.conexao import conectar
    try:
        con = conectar()
        con.cursor().execute("SELECT 1")
        con.close()
        db_status = "ok"
    except Exception:
        db_status = "error"

    status = "ok" if db_status == "ok" else "degraded"
    return jsonify({
        "status": status,
        "banco": db_status,
        "versao": "1.0.0"
    }), 200 if status == "ok" else 503


# ---------------------- TRATAMENTO DE ERRO DE RATE LIMIT ----------------------

@app.errorhandler(429)
def limite_excedido(e):
    return jsonify({"erro": "Muitas requisições. Aguarde um momento e tente novamente."}), 429


if __name__ == '__main__':
    debug = os.getenv("FLASK_DEBUG", "True").lower() not in ("false", "0", "no")
    port = int(os.getenv("PORT", 5000))
    app.run(debug=debug, port=port)