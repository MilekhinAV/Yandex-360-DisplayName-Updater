# Yandex 360 DisplayName Updater

Скрипт для массового изменения `displayName` пользователей в организации Яндекс 360 через API.

Скрипт читает входной `.csv` или `.xlsx` файл, где:

* колонка 1 — `userId` пользователя;
* колонка 2 — новое отображаемое имя `displayName`.

После обновления скрипт дополнительно проверяет результат через API и сохраняет итоговый JSON-файл с полями:

* `id`;
* `displayName`;
* `email`.

---

## Возможности

* Чтение входных файлов `.csv` и `.xlsx`.
* Массовое обновление `displayName` через метод:

```http
PATCH /directory/v1/org/{orgId}/users/{userId}
```

* Проверка результата через метод:

```http
GET /directory/v1/org/{orgId}/users/{userId}
```

* Поддержка Linux, macOS и Windows.
* Режим безопасной проверки `--dry-run` без изменения пользователей.
* Сохранение технического лога обновлений.
* Сохранение результата проверки в JSON.
* Удобный вывод результата через `jq`.

---

## Требования

* Python 3.9+
* Доступ к API Яндекс 360
* OAuth-токен с правами на чтение и изменение пользователей
* `orgId` организации Яндекс 360
* `userId` пользователей, которым нужно изменить `displayName`

---

## Необходимые права токена

Для работы скрипта токен должен иметь права на чтение и изменение пользователей организации.

Минимально требуются права для работы с пользователями Directory API:

```text
directory:read_users
directory:write_users
```

Если токен был выпущен до добавления нужных прав в приложение, перевыпустите токен.

---

## Установка

Склонируйте репозиторий:

```bash
git clone https://github.com/your-org/yandex-360-displayname-updater.git
cd yandex-360-displayname-updater
```

Установите зависимости:

```bash
python3 -m pip install requests openpyxl
```

Для Windows PowerShell:

```powershell
py -m pip install requests openpyxl
```

---

## Формат входного файла

Скрипт ожидает файл `.csv` или `.xlsx`.

Первая колонка:

```text
userId
```

Вторая колонка:

```text
Новое отображаемое имя
```

Пример CSV без заголовков:

```csv
1130000069717324,Иван Иванов
1130000069717325,Петр Петров
```

Пример CSV с заголовками:

```csv
user_id,display_name
1130000069717324,Иван Иванов
1130000069717325,Петр Петров
```

Пример XLSX:

```text
user_id             | display_name
1130000069717324    | Иван Иванов
1130000069717325    | Петр Петров
```

Скрипт умеет пропускать первую строку, если она похожа на заголовок.

---

## Настройка переменных окружения

Перед запуском нужно задать OAuth-токен и `orgId`.

### Linux / macOS

```bash
export OAUTH_TOKEN="<укажите токен>"
export ORG_ID="<укажите orgID>"
```

### Windows PowerShell

```powershell
$env:OAUTH_TOKEN="<укажите токен>"
$env:ORG_ID="<укажите orgID>"
```

### Windows CMD

```cmd
set OAUTH_TOKEN=<укажите токен>
set ORG_ID=<укажите orgID>
```

---

## Запуск

### Обновление из XLSX

Linux / macOS:

```bash
python3 update_display_names.py users.xlsx
```

Windows PowerShell:

```powershell
py update_display_names.py users.xlsx
```

### Обновление из CSV

Linux / macOS:

```bash
python3 update_display_names.py users.csv
```

Windows PowerShell:

```powershell
py update_display_names.py users.csv
```

---

## Безопасная проверка без изменений

Перед реальным запуском можно проверить, как скрипт прочитал файл:

```bash
python3 update_display_names.py users.xlsx --dry-run
```

Для Windows PowerShell:

```powershell
py update_display_names.py users.xlsx --dry-run
```

В этом режиме скрипт не выполняет `PATCH`-запросы и не меняет пользователей. Он только выводит пары:

```text
userId    displayName
```

---

## Результаты работы

После выполнения скрипт создает два файла:

```text
update_log.json
verification.json
```

### `update_log.json`

Технический лог выполнения `PATCH`-запросов.

Содержит:

* `userId`;
* запрошенное значение `displayName`;
* HTTP-статус;
* признак успешности;
* полный ответ API.

### `verification.json`

Итоговая проверка пользователей через `GET /users/{userId}`.

Содержит:

* `id`;
* `displayName`;
* `email`;
* HTTP-статус;
* полный ответ API.

---

## Вывод результата через jq

После выполнения можно красиво вывести итоговую проверку.

### Linux / macOS

```bash
cat verification.json | jq '.[] | {id, displayName, email}'
```

### Windows PowerShell

```powershell
Get-Content verification.json | jq '.[] | {id, displayName, email}'
```

Пример результата:

```json
{
  "id": "1130000069717324",
  "displayName": "Иван Иванов",
  "email": "ivan.ivanov@example.ru"
}
{
  "id": "1130000069717325",
  "displayName": "Петр Петров",
  "email": "petr.petrov@example.ru"
}
```

---

## Дополнительные параметры запуска

### Указать имя файла для результата проверки

```bash
python3 update_display_names.py users.xlsx --output result.json
```

### Указать имя файла для технического лога

```bash
python3 update_display_names.py users.xlsx --update-log patch_log.json
```

### Указать паузу между запросами

По умолчанию пауза между запросами — `0.2` секунды.

```bash
python3 update_display_names.py users.xlsx --delay 0.5
```

### Указать timeout HTTP-запроса

По умолчанию timeout — `30` секунд.

```bash
python3 update_display_names.py users.xlsx --timeout 60
```

---

## Пример полного запуска

### Linux / macOS

```bash
export OAUTH_TOKEN="<укажите токен>"
export ORG_ID="<укажите orgID>"

python3 update_display_names.py users.xlsx --dry-run

python3 update_display_names.py users.xlsx

cat verification.json | jq '.[] | {id, displayName, email}'
```

### Windows PowerShell

```powershell
$env:OAUTH_TOKEN="<укажите токен>"
$env:ORG_ID="<укажите orgID>"

py update_display_names.py users.xlsx --dry-run

py update_display_names.py users.xlsx

Get-Content verification.json | jq '.[] | {id, displayName, email}'
```

---

## Прямой API-запрос для одного пользователя

Для одного пользователя изменение `displayName` можно выполнить без скрипта.

### Linux / macOS

```bash
export OAUTH_TOKEN="<укажите токен>"
export ORG_ID="<укажите orgID>"
export USER_ID="<укажите ID пользователя>"

curl -i -X PATCH \
  "https://api360.yandex.net/directory/v1/org/${ORG_ID}/users/${USER_ID}" \
  -H "Authorization: OAuth ${OAUTH_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "displayName": "Новое отображаемое имя"
  }'
```

### Windows PowerShell

```powershell
$env:OAUTH_TOKEN="<укажите токен>"
$env:ORG_ID="<укажите orgID>"
$env:USER_ID="<укажите ID пользователя>"

curl.exe -i -X PATCH `
  "https://api360.yandex.net/directory/v1/org/$env:ORG_ID/users/$env:USER_ID" `
  -H "Authorization: OAuth $env:OAUTH_TOKEN" `
  -H "Content-Type: application/json" `
  -d '{
    "displayName": "Новое отображаемое имя"
  }'
```

---

## Проверка одного пользователя через API

### Linux / macOS

```bash
curl -sS -X GET \
  "https://api360.yandex.net/directory/v1/org/${ORG_ID}/users/${USER_ID}" \
  -H "Authorization: OAuth ${OAUTH_TOKEN}" \
  -H "Content-Type: application/json" \
| jq '{id, displayName, email}'
```

### Windows PowerShell

```powershell
curl.exe -sS -X GET `
  "https://api360.yandex.net/directory/v1/org/$env:ORG_ID/users/$env:USER_ID" `
  -H "Authorization: OAuth $env:OAUTH_TOKEN" `
  -H "Content-Type: application/json" `
| jq '{id, displayName, email}'
```

---

## Частые ошибки

### `401 Unauthorized`

Причины:

* неверный OAuth-токен;
* токен истек;
* токен выпущен без нужных прав;
* после добавления прав токен не был перевыпущен.

Что сделать:

1. Проверьте токен.
2. Проверьте права приложения.
3. Перевыпустите токен.

---

### `403 Forbidden`

Причины:

* у токена нет прав на изменение пользователей;
* учетная запись не имеет нужных административных полномочий в организации.

Что сделать:

1. Проверьте права токена.
2. Проверьте роль администратора.
3. Проверьте, что используется правильный `orgId`.

---

### `404 Not Found`

Причины:

* неверный `orgId`;
* неверный `userId`;
* пользователь не принадлежит указанной организации.

Что сделать:

1. Получите список пользователей через API.
2. Проверьте ID пользователя.
3. Проверьте ID организации.

---

### В Windows не работает `export`

`export` — это команда Linux/macOS shell.

В Windows PowerShell используйте:

```powershell
$env:OAUTH_TOKEN="<укажите токен>"
$env:ORG_ID="<укажите orgID>"
```

В Windows CMD используйте:

```cmd
set OAUTH_TOKEN=<укажите токен>
set ORG_ID=<укажите orgID>
```

---

### В PowerShell не работает `curl`

В PowerShell команда `curl` может быть алиасом на `Invoke-WebRequest`.

Используйте:

```powershell
curl.exe
```

---

## Рекомендации перед массовым запуском

1. Сначала запустите скрипт с параметром `--dry-run`.
2. Проверьте, что ID пользователей и новые имена прочитались корректно.
3. Протестируйте обновление на 1–2 пользователях.
4. После успешного теста запускайте массовое обновление.
5. После выполнения проверьте файл `verification.json`.
6. Сохраните `update_log.json` как технический лог операции.

---

## Структура проекта

```text
.
├── README.md
├── update_display_names.py
├── users.csv
├── users.xlsx
├── update_log.json
└── verification.json
```

Файлы `users.csv`, `users.xlsx`, `update_log.json` и `verification.json` являются рабочими файлами и могут не храниться в репозитории.

---

## Безопасность

Не публикуйте OAuth-токен в GitHub.

Не добавляйте в репозиторий файлы с реальными токенами, персональными данными пользователей или внутренними ID организации, если репозиторий публичный.

Рекомендуется добавить в `.gitignore`:

```gitignore
.env
*.log
update_log.json
verification.json
users.csv
users.xlsx
```

---

## Лицензия

MIT

---

## Автор

Скрипт подготовлен для автоматизации административных операций в Яндекс 360 через Directory API.
