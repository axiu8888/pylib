from src.pylib import logger, db, mongodb_client, JsonEncoder

log = logger.get_logger()

client = mongodb_client.connect(
    {
        # "host": "127.0.0.1",
        # "port": 27017,
        # "username": "admin",
        # "password": "admin123",
        "host": "192.168.1.198",
        "port": 57017,
        "username": None,
        "password": None,
    }
)


def test():

    log.info(f"client: {client}")
    db = client["test"]
    collections = db.list_collections()
    log.info(f"collections: {collections}")

    pass


if __name__ == "__main__":
    print("\n")

    test()

    pass
