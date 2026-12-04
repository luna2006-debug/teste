import bcrypt


class Users:
    """Camada de acesso a dados para usuários e autenticação."""

    def __init__(self, cursor):
        self._cursor = cursor

    @staticmethod
    def _map_produto(row):
        return {
            "id": row[0],
            "nome": row[1],
            "preco": float(row[2]),
            "avaliacao": row[3],
            "categoria": row[4],
            "user_id": row[5],
        }

    def get_by_id(self, user_id):
        """Busca um usuário pelo ID e lista os produtos cadastrados por ele."""
        self._cursor.execute(
            """
            SELECT ID_user, nome
            FROM users
            WHERE ID_user = %s
            LIMIT 1
            """,
            (user_id,),
        )
        user_row = self._cursor.fetchone()
        if not user_row:
            return None

        self._cursor.execute(
            """
            SELECT id, nome, preco, avaliacao, categoria, ID_user
            FROM produtos
            WHERE ID_user = %s
            ORDER BY id DESC
            """,
            (user_id,),
        )
        produtos_rows = self._cursor.fetchall()

        return {
            "id": user_row[0],
            "nome": user_row[1],
            "produtos": [self._map_produto(row) for row in produtos_rows],
        }

    def search(self, query="", page=1, limit=5):
        """Busca usuários paginados por nome e anexa seus produtos sem N+1."""
        try:
            page = max(1, int(page))
            limit = max(1, min(50, int(limit)))
        except (ValueError, TypeError):
            page = 1
            limit = 5

        offset = (page - 1) * limit
        search_pattern = f"%{query}%"

        self._cursor.execute(
            """
            SELECT ID_user, nome
            FROM users
            WHERE nome LIKE %s
            ORDER BY ID_user ASC
            LIMIT %s OFFSET %s
            """,
            (search_pattern, limit, offset),
        )
        user_rows = self._cursor.fetchall()
        if not user_rows:
            return []

        user_ids = [row[0] for row in user_rows]
        placeholders = ", ".join(["%s"] * len(user_ids))
        self._cursor.execute(
            f"""
            SELECT id, nome, preco, avaliacao, categoria, ID_user
            FROM produtos
            WHERE ID_user IN ({placeholders})
            ORDER BY id DESC
            """,
            tuple(user_ids),
        )
        produtos_rows = self._cursor.fetchall()

        produtos_por_user = {uid: [] for uid in user_ids}
        for row in produtos_rows:
            uid = row[5]
            if uid in produtos_por_user:
                produtos_por_user[uid].append(self._map_produto(row))

        return [
            {
                "id": row[0],
                "nome": row[1],
                "produtos": produtos_por_user.get(row[0], []),
            }
            for row in user_rows
        ]

    def exists_by_email(self, email):
        """Verifica se já existe um usuário cadastrado com o e-mail informado."""
        self._cursor.execute(
            "SELECT ID_user FROM users WHERE email = %s LIMIT 1",
            (email,),
        )
        return self._cursor.fetchone() is not None

    def create(self, nome, email, password):
        """Cadastra um novo usuário com senha protegida por hash bcrypt."""
        senha_hash = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

        self._cursor.execute(
            """
            INSERT INTO users (nome, email, senha_hash)
            VALUES (%s, %s, %s)
            """,
            (nome, email, senha_hash),
        )
        new_id = self._cursor.lastrowid
        return {
            "id": new_id,
            "nome": nome,
            "email": email,
        }

    def login(self, email, password):
        """Valida credenciais por e-mail e hash bcrypt armazenado."""
        self._cursor.execute(
            """
            SELECT ID_user, nome, email, senha_hash
            FROM users
            WHERE email = %s
            LIMIT 1
            """,
            (email,),
        )
        user_row = self._cursor.fetchone()
        if not user_row or not user_row[3]:
            return None

        try:
            senha_confere = bcrypt.checkpw(
                password.encode("utf-8"), user_row[3].encode("utf-8")
            )
        except (ValueError, TypeError):
            return None

        if not senha_confere:
            return None

        return {
            "id": user_row[0],
            "nome": user_row[1],
            "email": user_row[2],
        }
