class Produtos:
    """Camada de acesso a dados para produtos da loja."""

    def __init__(self, cursor):
        self._cursor = cursor

    def search(self, query="", page=1, limit=12):
        """Lista produtos paginados filtrando por nome ou categoria."""
        try:
            page = max(1, int(page))
            limit = max(1, min(50, int(limit)))
        except (ValueError, TypeError):
            page = 1
            limit = 12

        offset = (page - 1) * limit
        search_pattern = f"%{query}%"

        self._cursor.execute(
            """
            SELECT
                p.id,
                p.nome,
                p.preco,
                p.avaliacao,
                p.categoria,
                p.ID_user,
                u.nome AS user_nome
            FROM produtos p
            LEFT JOIN users u ON p.ID_user = u.ID_user
            WHERE p.nome LIKE %s OR COALESCE(p.categoria, '') LIKE %s
            ORDER BY p.id DESC
            LIMIT %s OFFSET %s
            """,
            (search_pattern, search_pattern, limit, offset),
        )
        rows = self._cursor.fetchall()

        return [
            {
                "id": row[0],
                "nome": row[1],
                "preco": float(row[2]),
                "avaliacao": row[3],
                "categoria": row[4],
                "user_id": row[5],
                "user_nome": row[6],
            }
            for row in rows
        ]

    def create(self, nome, preco, avaliacao, categoria, id_user):
        """Insere um novo produto vinculado ao usuário autenticado."""
        self._cursor.execute(
            """
            INSERT INTO produtos (nome, preco, avaliacao, categoria, ID_user)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (nome, preco, avaliacao, categoria, id_user),
        )
        return self._cursor.lastrowid
