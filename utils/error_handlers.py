"""Handlers centralizados de erro para a aplicação Flask."""
import traceback
from flask import jsonify


def registrar_handlers(app):
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"erro": str(e.description) if e.description else "Requisição inválida.", "codigo": 400}), 400

    @app.errorhandler(422)
    def unprocessable(e):
        return jsonify({"erro": str(e.description) if e.description else "Dados inválidos.", "codigo": 422}), 422

    @app.errorhandler(503)
    def service_unavailable(e):
        return jsonify({"erro": "Serviço de reconhecimento facial indisponível.", "codigo": 503}), 503

    @app.errorhandler(500)
    def internal_error(e):
        app.logger.error("Erro interno: %s", traceback.format_exc())
        return jsonify({"erro": "Erro interno. Contate o suporte.", "codigo": 500}), 500
