# FastAPI: ToDo и Short URL

Два независимых FastAPI-сервиса с SQLite и Docker named volumes.

## Структура
- `todo_app/` — CRUD задач, БД `/app/data/todo.db`, порт контейнера 80.
- `shorturl_app/` — сокращение URL, БД `/app/data/shorturl.db`, порт контейнера 80.

## Локальный запуск
Для каждого сервиса отдельно:
```bash
cd todo_app
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Для Short URL повторите команды из `shorturl_app`, заменив порт, например на 8001.
SQLite-файл по умолчанию создаётся в `/app/data`. Для локального запуска задайте доступный путь:
- Windows PowerShell: `$env:DATA_DIR="./data"`
- Linux/macOS: `export DATA_DIR=./data`

Документация: `http://localhost:8000/docs` и `http://localhost:8001/docs`.

## Docker
Из корня проекта:
```bash
docker volume create todo_data
docker volume create shorturl_data
docker build -t YOUR_DOCKERHUB_LOGIN/todo-service:latest ./todo_app
docker build -t YOUR_DOCKERHUB_LOGIN/shorturl-service:latest ./shorturl_app

docker run -d --name todo -p 8000:80 -v todo_data:/app/data YOUR_DOCKERHUB_LOGIN/todo-service:latest
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data -e BASE_URL=http://localhost:8001 YOUR_DOCKERHUB_LOGIN/shorturl-service:latest
```
Замените `YOUR_DOCKERHUB_LOGIN` своим логином. Для короткой ссылки, доступной извне, задайте `BASE_URL` равным публичному адресу сервера.

## Проверка API
```bash
curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d "{\"title\":\"Изучить FastAPI\",\"description\":\"Практика CRUD\"}"
curl http://localhost:8000/items

curl -X POST http://localhost:8001/shorten -H "Content-Type: application/json" -d "{\"url\":\"https://fastapi.tiangolo.com/\"}"
# Возьмите short_id из ответа:
curl -i http://localhost:8001/SHORT_ID
curl http://localhost:8001/stats/SHORT_ID
```

## GitHub и Docker Hub
Создайте публичный GitHub-репозиторий, затем:
```bash
git init
git add .
git commit -m "Add FastAPI ToDo and Short URL microservices"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_LOGIN/my-fastapi-project.git
git push -u origin main
```
Публикация образов:
```bash
docker login
docker push YOUR_DOCKERHUB_LOGIN/todo-service:latest
docker push YOUR_DOCKERHUB_LOGIN/shorturl-service:latest
```
