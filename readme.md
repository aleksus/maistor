# Majstor.bg

**Majstor.bg** е уеб платформа за свързване на клиенти и майстори. Клиентите могат да публикуват заявки за ремонтни и строителни услуги, а майсторите – да разглеждат подходящи заявки и да изпращат оферти.

## Основни функционалности

- Регистрация, вход и изход от профил.
- Потребителски роли за клиенти и майстори.
- Профили на майстори и информация за предлаганите услуги.
- Създаване, редактиране и изтриване на заявки.
- Изпращане и управление на оферти.
- Оценки и отзиви.
- Добавяне на майстори към любими.
- Търсене, филтриране и сортиране.
- Имейл известия при получаване на нова оферта чрез Celery.
- REST API с Django REST Framework.

## Използвани технологии

- Python
- Django
- Django REST Framework
- PostgreSQL / SQLite
- Redis
- Celery
- HTML, CSS и JavaScript

## Структура на проекта

Основните Django приложения са:

- `accounts` – потребители, роли и профили.
- `job_requests` – заявки за услуги.
- `offers` – оферти от майстори.
- `reviews` – оценки и отзиви.
- `services` – категории и услуги.
- `favorites` – любими майстори.
- `api` – REST API.
- `common` – общи функционалности и задачи.

## Инсталация и стартиране

### 1. Клониране на хранилището

```bash
git clone https://github.com/aleksus/maistor.git
cd maistor
```

### 2. Създаване на виртуална среда

```bash
python -m venv venv
```

Активиране:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### 3. Инсталиране на зависимостите

```bash
pip install -r requirements.txt
```

### 4. Конфигурация на средата

Създай `.env` файл в основната директория, като използваш `.env.example` за шаблон.

Попълни необходимите настройки:

- `SECRET_KEY`
- `DEBUG`
- `ALLOWED_HOSTS`
- `DB_ENGINE`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `REDIS_HOST`
- `REDIS_PORT`
- `REDIS_PASSWORD`

За локална разработка може да използваш SQLite. За PostgreSQL задай `DB_ENGINE=postgresql` и попълни данните за връзка с базата.

**Не публикувай `.env` файла или реални пароли в GitHub.**

### 5. Миграции

```bash
python manage.py migrate
```

### 6. Създаване на потребителски групи

```bash
python manage.py setup_groups
```

### 7. Стартиране на сървъра

```bash
python manage.py runserver
```

Приложението ще бъде достъпно на:

`http://127.0.0.1:8000/`

## Celery и Redis

За изпълнение на фоновите задачи е необходимо Redis да работи и да е конфигуриран в `.env`.

В отделен терминал стартирай Celery worker:

```bash
celery -A maistor worker --loglevel=info
```

При Windows може да се използва:

```bash
celery -A maistor worker --loglevel=info --pool=solo
```

## Стартиране на тестовете

За изпълнение на целия тестов набор:

```bash
python manage.py test
```

## API

Проектът предоставя REST API, реализиран с Django REST Framework. API използва serializers, views и permissions за обработка и защита на заявките.

## Конфигурация за продукционна среда

За продукционна среда:

- Използвай `DEBUG=False`.
- Задай подходящи `ALLOWED_HOSTS`.
- Използвай силен и таен `SECRET_KEY`.
- Конфигурирай PostgreSQL.
- Конфигурирай Redis и Celery worker.
- Настрой реален имейл доставчик, ако искаш известията да се изпращат до потребителите.
- Конфигурирай събирането и обслужването на static и media файлове.
- Използвай HTTPS.

## Лиценз

Учебен проект, разработен с образователна цел.