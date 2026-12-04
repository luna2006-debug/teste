import bcrypt
import mysql.connector
from models.conexaoBanco import get_db_config


def create_tables_and_populate():
    """Recria e popula as tabelas users e produtos no MySQL com senhas bcrypt."""
    config = get_db_config()
    db_name = config.pop("database")

    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()

    cursor.execute(
        f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
    )
    cursor.execute(f"USE `{db_name}`")

    cursor.execute("DROP TABLE IF EXISTS produtos")
    cursor.execute("DROP TABLE IF EXISTS users")

    cursor.execute(
        """
        CREATE TABLE users (
            ID_user INT NOT NULL AUTO_INCREMENT,
            nome VARCHAR(100) NOT NULL,
            email VARCHAR(100) NOT NULL UNIQUE,
            senha_hash VARCHAR(255) NOT NULL,
            PRIMARY KEY (ID_user)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
        """
    )

    cursor.execute(
        """
        CREATE TABLE produtos (
            id INT NOT NULL AUTO_INCREMENT,
            nome VARCHAR(100) NOT NULL,
            preco DECIMAL(8, 2) NOT NULL,
            avaliacao INT DEFAULT NULL,
            categoria VARCHAR(50) DEFAULT NULL,
            ID_user INT DEFAULT NULL,
            PRIMARY KEY (id),
            KEY fk_do_user (ID_user),
            CONSTRAINT fk_do_user FOREIGN KEY (ID_user)
                REFERENCES users (ID_user) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
        """
    )

    senha_padrao = bcrypt.hashpw(b"senha123", bcrypt.gensalt()).decode("utf-8")

    usuarios_iniciais = [
        ("Ana", "ana@email.com", senha_padrao),
        ("Bia", "bia@email.com", senha_padrao),
    ]
    cursor.executemany(
        "INSERT INTO users (nome, email, senha_hash) VALUES (%s, %s, %s)",
        usuarios_iniciais,
    )

    produtos_iniciais = [
        ("Samsung Galaxy A16", 1500.00, 5, "Eletrônicos", 2),
        ("Notebook Dell Inspiron 15", 3499.90, 5, "Eletrônicos", 2),
        ("Smartphone Samsung Galaxy S23", 4199.00, 4, "Eletrônicos", 2),
        ("Monitor LG 29 UltraWide", 1250.50, 5, "Periféricos", 2),
        ("Teclado Mecânico Redragon", 229.90, 4, "Periféricos", 1),
        ("Mouse Gamer Logitech G203", 139.90, 5, "Periféricos", 1),
        ("Cadeira Ergonômica Executive", 899.00, 3, "Móveis", 1),
        ("Mesa para Escritório L", 450.00, 4, "Móveis", 1),
        ("Headset HyperX Cloud II", 549.90, 5, "Áudio", 1),
        ("Webcam Logitech C920", 389.00, 4, "Acessórios", 1),
        ("SSD Kingston NV2 1TB", 399.90, 5, "Hardware", 1),
    ]
    cursor.executemany(
        """
        INSERT INTO produtos (nome, preco, avaliacao, categoria, ID_user)
        VALUES (%s, %s, %s, %s, %s)
        """,
        produtos_iniciais,
    )

    conn.commit()
    cursor.close()
    conn.close()
    print(
        f"Banco '{db_name}' inicializado com sucesso! "
        "Usuários iniciais: ana@email.com / bia@email.com (senha: senha123)."
    )


if __name__ == "__main__":
    create_tables_and_populate()
