# Изменение контраста изображений
ТУСУР, лабораторная работа № 1, вариант 2. С. А. Яцына, группа з-434П8-4.

## Локальный запуск (Python 3.11)
```bash
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```
Открыть http://127.0.0.1:5000. Проверка: http://127.0.0.1:5000/verify.

## GitHub и Render
Загрузите содержимое папки проекта в репозиторий (включая .github). В Render создайте Web Service из репозитория, выберите Python, Build Command `pip install -r requirements.txt`, Start Command `gunicorn app:app --workers 1 --timeout 120`. Установите SECRET_KEY (случайная строка) и PYTHON_VERSION=3.11.11 либо используйте Blueprint render.yaml. После публикации откройте /verify по публичному адресу и выполните `curl -i https://ВАШ-АДРЕС/verify` (Windows: curl.exe). Вставьте реальный вывод и скриншот в отчет.

Изображения передаются как PNG в HTML, не сохраняются на сервере. Хэш метки времени сокращен до 8 символов, хэш верификации полный (64 символа). GIF обрабатывается как статическое изображение (первый кадр).
