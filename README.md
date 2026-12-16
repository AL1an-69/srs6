# СРС № 6. Менеджер учебных данных через REST API

Продолжение учебного реестра ПЗ № 6. Новый раздел `/workspace/` использует Django REST Framework и Tabler. Факультет связан с курсами через внешний ключ.

## Локальный запуск

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py loaddata registry_demo
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```

В Windows вместо `.venv/bin/python` используется `.venv\Scripts\python.exe`. Фикстура предназначена для новой учебной базы и содержит 2 факультета, 2 группы, 4 курса и роль «Методист». В админке создайте два учебных аккаунта и добавьте один из них в группу «Методист». Суперпользователь может настроить группы в админке. Право изменять данные через менеджер определяется участием в группе «Методист».

Откройте http://127.0.0.1:8000/workspace/. Защищённые действия используют сессию Django и CSRF. Приложение рассчитано на учебный локальный запуск.

## API

| Маршрут | Методы |
| --- | --- |
| `/api/departments/` | GET, POST |
| `/api/departments/<id>/` | GET, PUT, PATCH, DELETE |
| `/api/courses/` | GET, POST |
| `/api/courses/<id>/` | GET, PUT, PATCH, DELETE |

Пример фильтра: `/api/courses/?search=Python&department=2&ordering=-title&description=filled`. Доступны поиск по названию или описанию, фильтр факультета, сортировка, фильтр заполненности описания и пагинация. Интерфейс загружает список факультетов через API и отправляет ID выбранного факультета в данных курса. Удаление факультета с зависимыми данными через API возвращает 409. Для двух связанных сущностей реализовано создание, редактирование и удаление через интерфейс.

Проверки API: `python manage.py test accounts`. Документация: [Django REST Framework](https://www.django-rest-framework.org/api-guide/viewsets/) · [Tabler](https://github.com/tabler/tabler).
