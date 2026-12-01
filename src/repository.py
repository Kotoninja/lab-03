from __future__ import annotations

import json
from dataclasses import fields
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.constans import FORMAT_VERSION, LOAD_DIR, RESULTS_DIR
from src.errors import (
    CatalogError,
    DamagedFile,
    InvalidEssence,
    UnsupportedFormatVersion,
)
from src.models import BookModel


def save(file_path: Path, catalog):
    """Сохранить каталог в JSON"""
    if not RESULTS_DIR.is_dir():
        RESULTS_DIR.mkdir()

    books: dict[str, dict[str, str | None]] = {}
    for book in catalog.data.values():
        timestamp = book.timestamp
        books[book.id] = {
            "id": book.id,
            "title": book.title,
            "category": book.category,
            "author": book.author,
            "timestamp": (
                timestamp.isoformat() if isinstance(timestamp, datetime) else timestamp
            ),
            "price": str(book.price),
        }
    with open(
        RESULTS_DIR / file_path,
        mode="w",
        encoding="utf-8",
    ) as file:
        json.dump({"format_version": FORMAT_VERSION, "data": books}, file, indent=4)


def check_instance(obj: dict, file_path: Path):
    if not isinstance(obj, dict):
        raise DamagedFile(file_path=file_path)

    for field in fields(BookModel):
        if field.name not in obj:
            raise DamagedFile(file_path=file_path)


def load(file_path: Path) -> list[BookModel]:
    from src.catalog import Catalog

    """Загрузить каталог из JSON"""

    document: dict | None = None
    try:
        with open(LOAD_DIR / file_path, mode="r", encoding="utf-8") as f:
            try:
                document = json.load(f)
            except json.JSONDecodeError:
                raise DamagedFile(file_path=file_path)
    except FileNotFoundError:
        raise CatalogError("Файла не существует")
    if document is None or not isinstance(document, dict):
        raise DamagedFile(file_path=file_path)


    if (
        "format_version" not in document or not (isinstance(document["format_version"], int) and not isinstance(document["format_version"], bool))
    ) or ("data" not in document or not isinstance(document["data"], dict)):
        raise DamagedFile(file_path=file_path)

    format_version = document["format_version"]

    if not isinstance(format_version, int) or format_version != FORMAT_VERSION:
        raise UnsupportedFormatVersion

    buffer_catalog: Catalog = Catalog()

    for book in document["data"].values():
        check_instance(book, file_path)


        try:
            essence_book: BookModel = BookModel(
                id=book["id"],
                title=book["title"],
                category=book["category"],
                timestamp=(
                    datetime.fromisoformat(book["timestamp"]) if book["timestamp"] else None
                ),
                author=book["author"],
                price=Decimal(book["price"]),
            )
        except (InvalidOperation, ValueError, TypeError, InvalidEssence):
            raise DamagedFile(file_path)

        buffer_catalog.add(essence_book)

    return list(buffer_catalog.data.values())
