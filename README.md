# Домашнее задание к занятию «Очереди RabbitMQ»

Выполнил: VO

---

## Задание 1. Установка RabbitMQ

RabbitMQ был запущен через Docker Compose.

Файл `docker-compose.yml`:

```yaml
services:
  rabbitmq1:
    image: rabbitmq:3.13-management
    container_name: rabbitmq1
    hostname: rabbitmq1
    ports:
      - "5672:5672"
      - "15672:15672"
    environment:
      RABBITMQ_DEFAULT_USER: test
      RABBITMQ_DEFAULT_PASS: test
    volumes:
      - rabbitmq1_data:/var/lib/rabbitmq

volumes:
  rabbitmq1_data: {}
```

Запуск контейнера:

```bash
docker compose up -d
```

Проверка работы контейнера:

```bash
docker ps
```

Веб-интерфейс RabbitMQ был доступен по адресу:

```text
http://localhost:15672
```

Логин и пароль:

```text
test / test
```

Скриншот веб-интерфейса RabbitMQ:

![RabbitMQ Management](img/task1_rabbitmq_management.png)

---

## Задание 2. Отправка и получение сообщений

Для отправки и получения сообщений использовались Python-скрипты в директории `demo`.

Файл `requirements.txt`:

```text
pika==1.3.2
```

Файл `settings.py`:

```python
URI = "amqp://test:test@localhost:5672/"
```

Создание виртуального окружения и установка зависимости:

```bash
cd demo
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
```

Запуск producer:

```bash
python producer.py
```

Результат:

```text
Message sent to queue 'hello'
```

После запуска producer в RabbitMQ появилась очередь `hello`.

Скриншот очереди `hello`:

![Queue hello](img/task2_queue_hello.png)

Запуск consumer:

```bash
python consumer.py
```

Результат:

```text
Waiting for messages from queue 'hello'. Press Ctrl+C to stop.
Received: Hello RabbitMQ!
```

Скриншот результата выполнения consumer:

![Consumer result](img/task2_consumer_result.png)

---

## Задание 3. Подготовка HA кластера

Для задания был подготовлен кластер RabbitMQ из двух нод:

```text
rabbitmq1
rabbitmq2
```

Файл `docker-compose-cluster.yml`:

```yaml
services:
  rabbitmq1:
    image: rabbitmq:3.13-management
    container_name: rabbitmq1
    hostname: rabbitmq1
    ports:
      - "5672:5672"
      - "15672:15672"
    environment:
      RABBITMQ_DEFAULT_USER: test
      RABBITMQ_DEFAULT_PASS: test
      RABBITMQ_ERLANG_COOKIE: rabbitmq-cookie
    networks:
      rabbitmq_cluster:
        ipv4_address: 172.30.0.10
    extra_hosts:
      - "rabbitmq1:172.30.0.10"
      - "rabbitmq2:172.30.0.11"
    volumes:
      - rabbitmq1_cluster_data:/var/lib/rabbitmq

  rabbitmq2:
    image: rabbitmq:3.13-management
    container_name: rabbitmq2
    hostname: rabbitmq2
    ports:
      - "5673:5672"
      - "15673:15672"
    environment:
      RABBITMQ_DEFAULT_USER: test
      RABBITMQ_DEFAULT_PASS: test
      RABBITMQ_ERLANG_COOKIE: rabbitmq-cookie
    networks:
      rabbitmq_cluster:
        ipv4_address: 172.30.0.11
    extra_hosts:
      - "rabbitmq1:172.30.0.10"
      - "rabbitmq2:172.30.0.11"
    volumes:
      - rabbitmq2_cluster_data:/var/lib/rabbitmq

networks:
  rabbitmq_cluster:
    driver: bridge
    ipam:
      config:
        - subnet: 172.30.0.0/24

volumes:
  rabbitmq1_cluster_data: {}
  rabbitmq2_cluster_data: {}
```

Запуск контейнеров:

```bash
docker compose -f docker-compose-cluster.yml up -d
```

Проверка контейнеров:

```bash
docker ps
```

Вторая нода была добавлена в кластер командами:

```bash
docker exec -it rabbitmq2 rabbitmqctl stop_app
docker exec -it rabbitmq2 rabbitmqctl reset
docker exec -it rabbitmq2 rabbitmqctl join_cluster rabbit@rabbitmq1
docker exec -it rabbitmq2 rabbitmqctl start_app
```

Проверка статуса кластера с первой ноды:

```bash
docker exec -it rabbitmq1 rabbitmqctl cluster_status
```

Вывод:

```text
Disk Nodes

rabbit@rabbitmq1
rabbit@rabbitmq2

Running Nodes

rabbit@rabbitmq1
rabbit@rabbitmq2
```

Проверка статуса кластера со второй ноды:

```bash
docker exec -it rabbitmq2 rabbitmqctl cluster_status
```

Вывод:

```text
Disk Nodes

rabbit@rabbitmq1
rabbit@rabbitmq2

Running Nodes

rabbit@rabbitmq1
rabbit@rabbitmq2
```

Скриншот нод в кластере:

![Cluster nodes](img/task3_cluster_nodes.png)

Была создана политика `ha-all`:

```bash
docker exec -it rabbitmq1 rabbitmqctl set_policy ha-all "" '{"ha-mode":"all","ha-sync-mode":"automatic"}'
```

Проверка политики:

```bash
docker exec -it rabbitmq1 rabbitmqctl list_policies
```

Результат:

```text
/   ha-all      all     {"ha-mode":"all","ha-sync-mode":"automatic"}    0
```

Скриншот политики `ha-all`:

![HA policy](img/task3_ha_all_policy.png)

После этого был повторно запущен producer:

```bash
cd demo
python producer.py
```

Результат:

```text
Message sent to queue 'hello'
```

Проверка сообщения на первой ноде:

```bash
docker exec -it rabbitmq1 rabbitmqadmin -u test -p test get queue='hello' ackmode=ack_requeue_true
```

Скриншот результата:

![rabbitmqadmin rabbitmq1](img/task3_rabbitmqadmin_rabbitmq1.png)

Проверка сообщения на второй ноде:

```bash
docker exec -it rabbitmq2 rabbitmqadmin -u test -p test get queue='hello' ackmode=ack_requeue_true
```

Скриншот результата:

![rabbitmqadmin rabbitmq2](img/task3_rabbitmqadmin_rabbitmq2.png)

После этого первая нода была остановлена:

```bash
docker stop rabbitmq1
```

В файле `demo/settings.py` порт подключения был изменён на порт второй ноды:

```python
URI = "amqp://test:test@localhost:5673/"
```

После этого был запущен consumer:

```bash
python consumer.py
```

Результат:

```text
Waiting for messages from queue 'hello'. Press Ctrl+C to stop.
Received: Hello RabbitMQ!
```

Скриншот результата работы consumer через вторую ноду:

![Consumer rabbitmq2](img/task3_consumer_rabbitmq2.png)
