#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Массовое изменение displayName пользователей Яндекс 360.

Что делает:
1. Читает CSV или XLSX.
2. Берет из 1-й колонки userId.
3. Берет из 2-й колонки новый displayName.
4. Делает PATCH /directory/v1/org/{orgId}/users/{userId}.
5. После обновления делает GET по каждому userId.
6. Сохраняет результат проверки в JSON-файл.
7. Печатает краткую сводку в консоль.

Переменные окружения:
- OAUTH_TOKEN
- ORG_ID

Пример запуска:
python3 update_display_names.py users.csv
python3 update_display_names.py users.xlsx --output verification.json
"""

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import requests


API_BASE_URL = "https://api360.yandex.net/directory/v1"


def fail(message: str, exit_code: int = 1) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(exit_code)


def get_env_required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        fail(f"Не задана переменная окружения {name}")
    return value


def normalize_cell(value: Any) -> str:
    if value is None:
        return ""

    text = str(value).strip()

    # Частый случай после Excel: числовой ID превращается в "1130000069717324.0"
    if text.endswith(".0") and text.replace(".0", "", 1).isdigit():
        text = text[:-2]

    return text


def looks_like_header(user_id: str, display_name: str) -> bool:
    left = user_id.strip().lower()
    right = display_name.strip().lower()

    header_words_left = {
        "id",
        "user_id",
        "userid",
        "user id",
        "id пользователя",
        "ид",
        "идентификатор",
        "идентификатор пользователя",
    }

    header_words_right = {
        "displayname",
        "display_name",
        "display name",
        "новое отображаемое имя",
        "отображаемое имя",
        "публичное имя",
    }

    return left in header_words_left or right in header_words_right


def read_csv_rows(file_path: Path) -> List[Tuple[str, str]]:
    rows: List[Tuple[str, str]] = []

    with file_path.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)

        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel

        reader = csv.reader(f, dialect)

        for line_number, row in enumerate(reader, start=1):
            if not row:
                continue

            if len(row) < 2:
                print(f"WARNING: строка {line_number} пропущена: меньше 2 колонок", file=sys.stderr)
                continue

            user_id = normalize_cell(row[0])
            display_name = normalize_cell(row[1])

            if line_number == 1 and looks_like_header(user_id, display_name):
                continue

            if not user_id and not display_name:
                continue

            if not user_id:
                print(f"WARNING: строка {line_number} пропущена: пустой userId", file=sys.stderr)
                continue

            if not display_name:
                print(f"WARNING: строка {line_number} пропущена: пустой displayName для userId={user_id}", file=sys.stderr)
                continue

            rows.append((user_id, display_name))

    return rows


def read_xlsx_rows(file_path: Path) -> List[Tuple[str, str]]:
    try:
        from openpyxl import load_workbook
    except ImportError:
        fail("Для чтения .xlsx установи зависимость: python3 -m pip install openpyxl")

    rows: List[Tuple[str, str]] = []

    workbook = load_workbook(filename=file_path, read_only=True, data_only=True)
    sheet = workbook.active

    for line_number, row in enumerate(sheet.iter_rows(values_only=True), start=1):
        if not row:
            continue

        if len(row) < 2:
            print(f"WARNING: строка {line_number} пропущена: меньше 2 колонок", file=sys.stderr)
            continue

        user_id = normalize_cell(row[0])
        display_name = normalize_cell(row[1])

        if line_number == 1 and looks_like_header(user_id, display_name):
            continue

        if not user_id and not display_name:
            continue

        if not user_id:
            print(f"WARNING: строка {line_number} пропущена: пустой userId", file=sys.stderr)
            continue

        if not display_name:
            print(f"WARNING: строка {line_number} пропущена: пустой displayName для userId={user_id}", file=sys.stderr)
            continue

        rows.append((user_id, display_name))

    workbook.close()
    return rows


def read_input_rows(file_path: Path) -> List[Tuple[str, str]]:
    suffix = file_path.suffix.lower()

    if suffix == ".csv":
        return read_csv_rows(file_path)

    if suffix == ".xlsx":
        return read_xlsx_rows(file_path)

    fail("Поддерживаются только файлы .csv и .xlsx")
    return []


def request_headers(oauth_token: str) -> Dict[str, str]:
    return {
        "Authorization": f"OAuth {oauth_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def parse_response_json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return {
            "raw": response.text
        }


def update_display_name(
    session: requests.Session,
    oauth_token: str,
    org_id: str,
    user_id: str,
    display_name: str,
    timeout: int,
) -> Dict[str, Any]:
    url = f"{API_BASE_URL}/org/{org_id}/users/{user_id}"
    payload = {
        "displayName": display_name
    }

    response = session.patch(
        url,
        headers=request_headers(oauth_token),
        json=payload,
        timeout=timeout,
    )

    result: Dict[str, Any] = {
        "userId": user_id,
        "requestedDisplayName": display_name,
        "httpStatus": response.status_code,
        "ok": 200 <= response.status_code < 300,
        "response": parse_response_json(response),
    }

    return result


def get_user(
    session: requests.Session,
    oauth_token: str,
    org_id: str,
    user_id: str,
    timeout: int,
) -> Dict[str, Any]:
    url = f"{API_BASE_URL}/org/{org_id}/users/{user_id}"

    response = session.get(
        url,
        headers=request_headers(oauth_token),
        timeout=timeout,
    )

    body = parse_response_json(response)

    if isinstance(body, dict):
        return {
            "id": body.get("id"),
            "displayName": body.get("displayName"),
            "email": body.get("email"),
            "httpStatus": response.status_code,
            "ok": 200 <= response.status_code < 300,
            "raw": body,
        }

    return {
        "id": user_id,
        "displayName": None,
        "email": None,
        "httpStatus": response.status_code,
        "ok": False,
        "raw": body,
    }


def save_json(file_path: Path, data: Any) -> None:
    with file_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Массовое изменение displayName пользователей Яндекс 360 из CSV/XLSX."
    )

    parser.add_argument(
        "input_file",
        help="Путь к CSV или XLSX. Колонка 1 — userId, колонка 2 — новый displayName.",
    )

    parser.add_argument(
        "--output",
        default="verification.json",
        help="Файл для сохранения результата проверки. По умолчанию verification.json",
    )

    parser.add_argument(
        "--update-log",
        default="update_log.json",
        help="Файл для сохранения технического лога PATCH-запросов. По умолчанию update_log.json",
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="Пауза между запросами в секундах. По умолчанию 0.2",
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Timeout HTTP-запроса в секундах. По умолчанию 30",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Только прочитать файл и показать, что было бы обновлено, без PATCH-запросов.",
    )

    args = parser.parse_args()

    oauth_token = get_env_required("OAUTH_TOKEN")
    org_id = get_env_required("ORG_ID")

    input_path = Path(args.input_file).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()
    update_log_path = Path(args.update_log).expanduser().resolve()

    if not input_path.exists():
        fail(f"Файл не найден: {input_path}")

    rows = read_input_rows(input_path)

    if not rows:
        fail("Во входном файле не найдено строк для обработки")

    print(f"Найдено строк для обработки: {len(rows)}")

    if args.dry_run:
        print("DRY RUN: PATCH-запросы выполняться не будут.")
        for user_id, display_name in rows:
            print(f"{user_id}\t{display_name}")
        return

    update_log: List[Dict[str, Any]] = []
    verification: List[Dict[str, Any]] = []

    with requests.Session() as session:
        for index, (user_id, display_name) in enumerate(rows, start=1):
            print(f"[{index}/{len(rows)}] PATCH userId={user_id} displayName={display_name}")

            update_result = update_display_name(
                session=session,
                oauth_token=oauth_token,
                org_id=org_id,
                user_id=user_id,
                display_name=display_name,
                timeout=args.timeout,
            )

            update_log.append(update_result)

            if update_result["ok"]:
                print(f"  OK: HTTP {update_result['httpStatus']}")
            else:
                print(f"  FAIL: HTTP {update_result['httpStatus']}", file=sys.stderr)
                print(f"  RESPONSE: {json.dumps(update_result['response'], ensure_ascii=False)}", file=sys.stderr)

            time.sleep(args.delay)

        print("Проверяем результат через GET /users/{userId}...")

        for index, (user_id, _) in enumerate(rows, start=1):
            print(f"[{index}/{len(rows)}] GET userId={user_id}")

            user_info = get_user(
                session=session,
                oauth_token=oauth_token,
                org_id=org_id,
                user_id=user_id,
                timeout=args.timeout,
            )

            verification.append(user_info)

            time.sleep(args.delay)

    save_json(update_log_path, update_log)
    save_json(output_path, verification)

    success_updates = sum(1 for item in update_log if item["ok"])
    failed_updates = len(update_log) - success_updates

    success_gets = sum(1 for item in verification if item["ok"])
    failed_gets = len(verification) - success_gets

    print("")
    print("Готово.")
    print(f"PATCH успешно: {success_updates}")
    print(f"PATCH с ошибкой: {failed_updates}")
    print(f"GET успешно: {success_gets}")
    print(f"GET с ошибкой: {failed_gets}")
    print(f"Лог обновлений: {update_log_path}")
    print(f"Результат проверки: {output_path}")
    print("")
    print("Команда для красивого вывода результата через jq:")
    print(f"cat '{output_path}' | jq '.[] | {{id, displayName, email}}'")


if __name__ == "__main__":
    main()