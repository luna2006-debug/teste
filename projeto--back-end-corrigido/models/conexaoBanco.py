import os
import mysql.connector


def get_db_config():
    """Retorna as configurações de conexão MySQL via variáveis de ambiente."""
    return {
        "host": os.environ.get("DB_HOST", "127.0.0.1"),
        "port": int(os.environ.get("DB_PORT", 3306)),
        "user": os.environ.get("DB_USER", "Larissa"),
        "password": os.environ.get("DB_PASSWORD", "Larissa.2006"),
        "database": os.environ.get("DB_NAME", "lojinha"),
    }


def get_connection():
    """Abre e retorna uma conexão ativa com o banco de dados MySQL."""
    return mysql.connector.connect(**get_db_config())
