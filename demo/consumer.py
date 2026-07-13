import pika

from settings import URI

params = pika.URLParameters(URI)
conn = pika.BlockingConnection(params)
channel = conn.channel()

channel.queue_declare(queue="hello")


def callback(ch, method, properties, body):
    print(f"Received: {body.decode()}")


channel.basic_consume(
    queue="hello",
    on_message_callback=callback,
    auto_ack=True,
)

print("Waiting for messages from queue 'hello'. Press Ctrl+C to stop.")

channel.start_consuming()
