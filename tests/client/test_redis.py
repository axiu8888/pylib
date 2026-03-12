import time

from src.pylib import logger, db, redis_client, JsonEncoder

log = logger.get_logger()

client = redis_client.connect(
    {
        # "host": "127.0.0.1",
        # "port": 6379,
        "host": "192.168.1.198",
        "port": 56379,
        "username": None,
        "password": None,
        "decode_responses": True,
        "max_connections": 10,
    }
)


def test_subscribe():
    redis_client.subscribe(client, "channel:test", lambda message: log.info(message))
    pass


# 使用示例
@redis_client.cache(client=client, key_prefix="user:", ttl=30)
def get_user_data(user_id):
    # 模拟数据库查询
    return {"id": user_id, "name": "John", "email": "john@example.com"}


def test_redis():

    client.set("test:123", "123", ex=60)

    log.info(f"test:123 {client.get('test:123')}")

    user_data = get_user_data("123")
    log.info(f"user_data :  {JsonEncoder.dumps2(user_data)}")

    test_subscribe()
    time.sleep(1)

    client.publish("channel:test", "test message 1")
    client.publish("channel:test", "test message 2")
    client.publish("channel:test", "test message 3")
    client.publish("channel:testIgnore", "testIgnore message ")

    time.sleep(1)

    pass


if __name__ == "__main__":
    print("\n")

    test_redis()

    pass
