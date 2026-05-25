import json
import os
import sys
from datetime import datetime

from pymongo import MongoClient
from pymongo.errors import ConfigurationError, ConnectionFailure, OperationFailure
import redis
from redis.exceptions import ConnectionError as RedisConnectionError, ResponseError


def get_mongo_client(uri: str) -> MongoClient:
    if not uri:
        raise ValueError("MONGODB_URI environment variable is required")

    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        return client
    except (ConfigurationError, ConnectionFailure, OperationFailure) as exc:
        raise RuntimeError(f"Erro de conexão com MongoDB: {exc}") from exc


def get_redis_client(url: str) -> redis.Redis:
    if not url:
        raise ValueError("REDIS_URL environment variable is required")

    try:
        # Support TLS URLs from providers like Upstash. If using a rediss:// URL,
        # allow connecting without strict certificate verification to avoid
        # SSL version/verification errors in some environments.
        if url.startswith("rediss://"):
            import ssl as _ssl
            ssl_ctx = _ssl.create_default_context()
            ssl_ctx.check_hostname = False
            ssl_ctx.verify_mode = _ssl.CERT_NONE
            client = redis.from_url(
                url,
                socket_timeout=5,
                socket_connect_timeout=5,
                ssl=True,
                ssl_cert_reqs=None,
                ssl_context=ssl_ctx,
            )
        else:
            client = redis.from_url(url, socket_timeout=5, socket_connect_timeout=5)
        client.ping()
        return client
    except (RedisConnectionError, ResponseError) as exc:
        raise RuntimeError(f"Erro de conexão com Redis: {exc}") from exc


def ensure_products_collection(client: MongoClient, database: str, collection: str):
    db = client[database]
    return db[collection]


def insert_sample_products(collection):
    sample_products = [
        {"nome": "Camiseta", "preco": 25.0, "categoria": "Roupas"},
        {"nome": "Caneca", "preco": 12.5, "categoria": "Casa"},
        {"nome": "Fone de Ouvido", "preco": 89.9, "categoria": "Eletrônicos"},
    ]

    try:
        result = collection.insert_many(sample_products)
        print(f"Inseridos {len(result.inserted_ids)} produtos no MongoDB")
    except Exception as exc:
        raise RuntimeError(f"Falha ao inserir produtos no MongoDB: {exc}") from exc


def query_products_above_price(collection, min_price: float):
    try:
        docs = list(collection.find({"preco": {"$gt": min_price}}))
        print(f"Produtos com preço > {min_price}:")
        for doc in docs:
            print(f"- {doc.get('nome')} | R${doc.get('preco')} | {doc.get('categoria')}")
        return docs
    except Exception as exc:
        raise RuntimeError(f"Falha na consulta MongoDB: {exc}") from exc


def update_product_price(collection, nome: str, novo_preco: float):
    try:
        result = collection.update_one({"nome": nome}, {"$set": {"preco": novo_preco}})
        if result.matched_count:
            print(f"Preço do produto '{nome}' atualizado para R${novo_preco}")
        else:
            print(f"Produto '{nome}' não encontrado para atualizar")
    except Exception as exc:
        raise RuntimeError(f"Falha ao atualizar produto MongoDB: {exc}") from exc


def delete_products_by_category(collection, categoria: str):
    try:
        result = collection.delete_many({"categoria": categoria})
        print(f"Removidos {result.deleted_count} produto(s) da categoria '{categoria}'")
    except Exception as exc:
        raise RuntimeError(f"Falha ao remover produtos MongoDB: {exc}") from exc


def set_welcome_message(redis_client):
    try:
        redis_client.set("mensagem:inicio", "Bem-vindo ao desafio NoSQL com MongoDB e Redis")
        print("Chave Redis 'mensagem:inicio' gravada")
    except Exception as exc:
        raise RuntimeError(f"Falha ao gravar mensagem no Redis: {exc}") from exc


def set_user_hash(redis_client, user_id: str, nome: str, email: str):
    try:
        redis_client.hset(f"usuario:{user_id}", mapping={"nome": nome, "email": email})
        print(f"Hash do usuário '{user_id}' gravado em Redis")
    except Exception as exc:
        raise RuntimeError(f"Falha ao gravar hash de usuário no Redis: {exc}") from exc


def append_access_log(redis_client, action: str):
    timestamp = datetime.utcnow().isoformat()
    entry = f"{timestamp} - {action}"
    try:
        redis_client.rpush("logs:acesso", entry)
        print(f"Log adicionado: {entry}")
    except Exception as exc:
        raise RuntimeError(f"Falha ao adicionar log no Redis: {exc}") from exc


def get_access_logs(redis_client):
    try:
        entries = redis_client.lrange("logs:acesso", 0, -1)
        decoded = [entry.decode("utf-8") for entry in entries]
        print("Logs de acesso:")
        for log in decoded:
            print(f"- {log}")
        return decoded
    except Exception as exc:
        raise RuntimeError(f"Falha ao recuperar logs do Redis: {exc}") from exc


def get_product_cached(redis_client, mongo_collection, nome: str, ttl: int = 60):
    key = f"produto:{nome}"
    cached_value = redis_client.get(key)
    if cached_value:
        product = json.loads(cached_value.decode("utf-8"))
        print(f"Produto '{nome}' retornado do cache Redis")
        return product

    product = mongo_collection.find_one({"nome": nome}, {"_id": 0})
    if not product:
        print(f"Produto '{nome}' não encontrado no MongoDB")
        return None

    redis_client.setex(key, ttl, json.dumps(product, ensure_ascii=False))
    print(f"Produto '{nome}' buscado no MongoDB e gravado em cache Redis por {ttl}s")
    return product


def print_cached_product(product):
    if not product:
        return
    print("Produto encontrado:")
    print(f"- nome: {product.get('nome')}")
    print(f"- preco: {product.get('preco')}")
    print(f"- categoria: {product.get('categoria')}")


def main():
    mongodb_uri = os.getenv("MONGODB_URI")
    redis_url = os.getenv("REDIS_URL")
    database_name = os.getenv("MONGODB_DB", "desafio_nosql")
    collection_name = os.getenv("MONGODB_COLLECTION", "produtos")

    try:
        mongo_client = get_mongo_client(mongodb_uri)
        redis_client = get_redis_client(redis_url)
    except Exception as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)

    produtos = ensure_products_collection(mongo_client, database_name, collection_name)

    print("\n=== MongoDB: operações básicas ===")
    insert_sample_products(produtos)
    query_products_above_price(produtos, 10)
    update_product_price(produtos, "Camiseta", 29.9)
    delete_products_by_category(produtos, "Casa")

    print("\n=== Redis: operações básicas ===")
    set_welcome_message(redis_client)
    set_user_hash(redis_client, "1", "Ana Silva", "ana.silva@example.com")
    append_access_log(redis_client, "login")
    append_access_log(redis_client, "consulta de produto")
    get_access_logs(redis_client)

    print("\n=== Caso integrado: cache de produto ===")
    product_name = "Fone de Ouvido"
    product = get_product_cached(redis_client, produtos, product_name)
    print_cached_product(product)
    print("\nBuscando novamente para validar cache Redis")
    product_cached = get_product_cached(redis_client, produtos, product_name)
    print_cached_product(product_cached)

    mongo_client.close()
    print("\nExecução concluída com sucesso.")


if __name__ == "__main__":
    main()
