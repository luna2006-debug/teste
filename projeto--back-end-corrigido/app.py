import logging
import os
import bleach
from flask import Flask, g, jsonify, render_template, request
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_pydantic import validate
from pydantic import BaseModel, Field, field_validator
from werkzeug.exceptions import HTTPException

from models.conexaoBanco import get_connection
from models.produtos import Produtos
from models.users import Users

app = Flask(__name__)

# Configuração de logs, CORS restritivo (CSRF), JWT e Rate Limiter (DDoS/força bruta)
app.logger.setLevel(logging.INFO)
CORS(
    app,
    resources={
        r"/*": {
            "origins": [
                "http://localhost:3000",
                "http://127.0.0.1:3000",
            ]
        }
    },
)
app.config["JWT_SECRET_KEY"] = os.environ.get(
    "JWT_SECRET_KEY", "chave-super-secreta-pinkmercado-utfpr"
)
jwt = JWTManager(app)
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
)


def get_db():
    """Armazena e reutiliza a conexão MySQL por requisição via Flask g."""
    if "db" not in g:
        g.db = get_connection()
    return g.db


@app.teardown_appcontext
def close_db(exception):
    """Fecha automaticamente a conexão MySQL ao encerrar o contexto da requisição."""
    db = g.pop("db", None)
    if db is not None and db.is_connected():
        db.close()


@app.errorhandler(Exception)
def handle_exception(e):
    """Tratamento global de erros retornando JSON consistente."""
    app.logger.error(f"Erro na aplicação: {e}")
    if isinstance(e, HTTPException):
        return jsonify(error=str(e.description)), e.code
    return jsonify(error="Erro interno do servidor"), 500


# Schemas Pydantic para validação de entrada e sanitização contra XSS
def _sanitizar_texto(valor):
    return bleach.clean(valor, tags=[], strip=True).strip()


class UserCreateSchema(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=100)
    password: str = Field(min_length=6, max_length=100)

    @field_validator("nome")
    @classmethod
    def validar_nome(cls, valor):
        limpo = _sanitizar_texto(valor)
        if len(limpo) < 2:
            raise ValueError("O nome deve ter pelo menos 2 caracteres")
        return limpo

    @field_validator("email")
    @classmethod
    def validar_email(cls, valor):
        limpo = _sanitizar_texto(valor).lower()
        if "@" not in limpo or "." not in limpo.split("@")[-1]:
            raise ValueError("Informe um e-mail válido")
        return limpo


class LoginSchema(BaseModel):
    email: str = Field(min_length=5, max_length=100)
    password: str = Field(min_length=1, max_length=100)

    @field_validator("email")
    @classmethod
    def validar_email(cls, valor):
        limpo = _sanitizar_texto(valor).lower()
        if not limpo or "@" not in limpo:
            raise ValueError("Informe um e-mail válido")
        return limpo


class ProdutoCreateSchema(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    preco: float = Field(gt=0)
    avaliacao: int = Field(ge=1, le=5)
    categoria: str = Field(min_length=1, max_length=50)

    @field_validator("nome", "categoria")
    @classmethod
    def validar_texto(cls, valor):
        limpo = _sanitizar_texto(valor)
        if not limpo:
            raise ValueError("Campo obrigatório")
        return limpo


def _extrair_paginacao(default_limit=12):
    """Lê parâmetros de paginação de forma segura evitando valores inválidos."""
    raw_page = request.args.get("page") or request.args.get("pagina") or "1"
    raw_limit = request.args.get("limit") or request.args.get("limite") or str(default_limit)
    try:
        page = max(1, int(raw_page))
    except (ValueError, TypeError):
        page = 1
    try:
        limit = max(1, min(50, int(raw_limit)))
    except (ValueError, TypeError):
        limit = default_limit
    return page, limit


@app.route("/")
def home():
    """Entrega o front-end da loja PinkMercado."""
    return render_template("index.html")


@app.route("/users", methods=["GET"])
def listar_users():
    """Lista e busca usuários paginados com seus respectivos produtos."""
    termo = (request.args.get("termo") or request.args.get("q") or "").strip()
    page, limit = _extrair_paginacao(default_limit=8)

    cursor = get_db().cursor()
    users_model = Users(cursor)
    results = users_model.search(query=termo, page=page, limit=limit)
    cursor.close()

    return (
        jsonify(
            {
                "page": page,
                "limit": limit,
                "termo_buscado": termo,
                "total_results": len(results),
                "results": results,
            }
        ),
        200,
    )


@app.route("/users/<int:user_id>", methods=["GET"])
def get_user_profile(user_id):
    """Retorna os dados de um usuário específico e seus produtos."""
    cursor = get_db().cursor()
    users_model = Users(cursor)
    user_data = users_model.get_by_id(user_id)
    cursor.close()

    if user_data is None:
        return jsonify({"error": "Usuário não encontrado"}), 404
    return jsonify(user_data), 200


@app.route("/users", methods=["POST"])
@limiter.limit("5 per minute")
@validate()
def create_user(body: UserCreateSchema):
    """Cadastra um novo usuário com validação, sanitização e senha bcrypt."""
    db = get_db()
    cursor = db.cursor()
    users_model = Users(cursor)

    if users_model.exists_by_email(body.email):
        cursor.close()
        return jsonify({"error": "E-mail já cadastrado"}), 409

    new_user = users_model.create(
        nome=body.nome,
        email=body.email,
        password=body.password,
    )
    db.commit()
    cursor.close()

    app.logger.info(f"Novo usuário cadastrado: {new_user['nome']} (ID: {new_user['id']})")
    return (
        jsonify(
            {
                "message": "Usuário cadastrado com sucesso!",
                "user": new_user,
            }
        ),
        201,
    )


@app.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
@validate()
def login(body: LoginSchema):
    """Autentica o usuário com bcrypt e emite token JWT."""
    cursor = get_db().cursor()
    users_model = Users(cursor)
    user = users_model.login(body.email, body.password)
    cursor.close()

    if not user:
        return jsonify({"error": "E-mail ou senha incorretos"}), 401

    token = create_access_token(
        identity=str(user["id"]),
        additional_claims={"email": user["email"], "nome": user["nome"]},
    )
    app.logger.info(f"Login bem-sucedido para usuário ID {user['id']}")
    return (
        jsonify(
            {
                "message": "Login bem-sucedido",
                "token": token,
                "user": user,
            }
        ),
        200,
    )


@app.route("/produtos", methods=["GET"])
def listar_produtos():
    """Lista e busca produtos com paginação."""
    termo = (request.args.get("termo") or request.args.get("q") or "").strip()
    page, limit = _extrair_paginacao(default_limit=12)

    cursor = get_db().cursor()
    produtos_model = Produtos(cursor)
    results = produtos_model.search(query=termo, page=page, limit=limit)
    cursor.close()

    return (
        jsonify(
            {
                "page": page,
                "limit": limit,
                "termo_buscado": termo,
                "total_results": len(results),
                "results": results,
            }
        ),
        200,
    )


@app.route("/produtos/search/<string:termo>", methods=["GET"])
def buscar_produtos_por_termo(termo):
    """Busca produtos usando parâmetro de rota REST."""
    page, limit = _extrair_paginacao(default_limit=12)

    cursor = get_db().cursor()
    produtos_model = Produtos(cursor)
    results = produtos_model.search(query=termo.strip(), page=page, limit=limit)
    cursor.close()

    return (
        jsonify(
            {
                "page": page,
                "limit": limit,
                "termo_buscado": termo,
                "total_results": len(results),
                "results": results,
            }
        ),
        200,
    )


@app.route("/produtos", methods=["POST"])
@jwt_required()
@validate()
def cadastrar_produto(body: ProdutoCreateSchema):
    """Cadastra um novo produto (somente usuário autenticado via JWT)."""
    user_id = int(get_jwt_identity())
    claims = get_jwt()

    db = get_db()
    cursor = db.cursor()
    produtos_model = Produtos(cursor)
    novo_id = produtos_model.create(
        nome=body.nome,
        preco=body.preco,
        avaliacao=body.avaliacao,
        categoria=body.categoria,
        id_user=user_id,
    )
    db.commit()
    cursor.close()

    app.logger.info(
        f"Produto ID {novo_id} ('{body.nome}') cadastrado por {claims.get('nome')} (ID: {user_id})"
    )
    return (
        jsonify(
            {
                "message": "Produto cadastrado com sucesso",
                "id": novo_id,
            }
        ),
        201,
    )


if __name__ == "__main__":
    app.run(debug=True, port=3000, host="0.0.0.0")
