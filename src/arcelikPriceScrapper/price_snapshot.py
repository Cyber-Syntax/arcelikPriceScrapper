"""Canli fiyat degisimlerini onceki snapshot ile karsilastirir."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from .models import ProductRow
    from .report import Report

log = logging.getLogger("scrapper.price_snapshot")

SNAPSHOT_VERSION = 1
LIVE_PRICE_SOURCES = {"listing", "pdp"}
LOG_CHANGE_LIMIT = 20


@dataclass
class PriceChange:
    """Tek bir urunun onceki ve yeni fiyatini tasir."""

    kind: str  # new | changed | removed
    name: str
    url: str
    old_price: str | None
    new_price: str | None
    old_discounted: str | None
    new_discounted: str | None


@dataclass
class PriceSnapshotResult:
    """Fiyat karsilastirma ozeti."""

    live: int = 0
    listing: int = 0
    pdp: int = 0
    priced: int = 0
    changed: int = 0
    unchanged: int = 0
    new: int = 0
    changes: list[PriceChange] = field(default_factory=list)
    updated: bool = False


def _decimal(value: object) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _has_price(record: dict[str, object]) -> bool:
    return (
        _decimal(record.get("price")) is not None
        or _decimal(record.get("discounted_price")) is not None
    )


def _key(row: ProductRow) -> str:
    return (row.product_id or row.url or "").strip()


def _record(row: ProductRow) -> dict[str, object]:
    return {
        "name": row.name,
        "url": row.url,
        "price": str(row.price) if row.price is not None else None,
        "discounted_price": (
            str(row.discounted_price)
            if row.discounted_price is not None
            else None
        ),
        "price_source": row.price_source,
        "discounted_source": row.discounted_source,
    }


def _load(path: Path, report: Report) -> dict[str, dict[str, object]]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        report.warn(f"fiyat snapshot okunamadi: {exc}")
        return {}
    products = data.get("products") if isinstance(data, dict) else None
    if not isinstance(products, dict):
        report.warn("fiyat snapshot gecersiz (products objesi bekleniyordu)")
        return {}
    return {
        str(key): value
        for key, value in products.items()
        if isinstance(value, dict)
    }


def _same(
    previous: dict[str, object], current: dict[str, object]
) -> bool:
    if _decimal(previous.get("price")) != _decimal(current.get("price")):
        return False
    discounted_live = (
        previous.get("discounted_source") in LIVE_PRICE_SOURCES
        and current.get("discounted_source") in LIVE_PRICE_SOURCES
    )
    if not discounted_live:
        return True
    return _decimal(previous.get("discounted_price")) == _decimal(
        current.get("discounted_price")
    )


def _change(
    kind: str,
    current: dict[str, object],
    previous: dict[str, object] | None,
) -> PriceChange:
    old = previous or {}
    return PriceChange(
        kind=kind,
        name=str(current.get("name") or old.get("name") or ""),
        url=str(current.get("url") or old.get("url") or ""),
        old_price=_text(old.get("price")),
        new_price=_text(current.get("price")),
        old_discounted=_text(old.get("discounted_price")),
        new_discounted=_text(current.get("discounted_price")),
    )


def _text(value: object) -> str | None:
    return None if value is None or value == "" else str(value)


def _fmt(price: str | None, discounted: str | None) -> str:
    regular = price if price is not None else "yok"
    if discounted is None:
        return regular
    return f"{regular} (indirimli: {discounted})"


def _log_changes(changes: list[PriceChange]) -> None:
    for change in changes:
        old = _fmt(change.old_price, change.old_discounted)
        new = _fmt(change.new_price, change.new_discounted)
        if change.kind == "new":
            log.info("fiyat eklendi: %s -> %s", change.name, new)
        elif change.kind == "removed":
            log.info("fiyat kaldirildi: %s (%s)", change.name, old)
        else:
            log.info("fiyat guncellendi: %s %s -> %s", change.name, old, new)


def update_price_snapshot(  # noqa: C901, PLR0912, PLR0915
    path: Path,
    rows: list[ProductRow],
    scraped_at: str,
    report: Report,
    *,
    partial: bool = False,
) -> PriceSnapshotResult:
    """Canli fiyatlari onceki snapshot ile karsilastir ve guncelle."""
    previous = _load(path, report)
    current: dict[str, dict[str, object]] = {}
    result = PriceSnapshotResult()

    for row in rows:
        if row.price_source not in LIVE_PRICE_SOURCES:
            continue
        key = _key(row)
        if not key:
            continue
        result.live += 1
        if row.price_source == "listing":
            result.listing += 1
        elif row.price_source == "pdp":
            result.pdp += 1
        record = _record(row)
        if not _has_price(record) and key not in previous:
            continue
        current[key] = record

    result.priced = sum(1 for record in current.values() if _has_price(record))
    report.set("price_live_count", result.live)
    report.set("price_listing_count", result.listing)
    report.set("price_pdp_count", result.pdp)

    if partial:
        log.info(
            "fiyatlar canli cekildi (kismi): %d urun; snapshot guncellenmedi",
            result.live,
        )
        result.updated = False
        report.set("price_snapshot_updated", result.updated)
        return result

    if not current:
        log.info("canli fiyat bulunamadi; fiyat snapshot'i degismedi")
        report.set("price_changed_count", 0)
        report.set("price_unchanged_count", 0)
        report.set("price_new_count", 0)
        report.set("price_snapshot_updated", result.updated)
        report.set("price_changes", [])
        return result

    for key, record in current.items():
        old = previous.get(key)
        if old is None:
            if _has_price(record):
                result.new += 1
                result.changes.append(_change("new", record, None))
            continue
        if not _has_price(old) and not _has_price(record):
            continue
        if _same(old, record):
            result.unchanged += 1
            continue
        kind = (
            "removed"
            if _has_price(old) and not _has_price(record)
            else "changed"
        )
        result.changed += 1
        result.changes.append(_change(kind, record, old))

    merged = dict(previous)
    merged.update(current)
    dirty = not path.exists() or merged != previous
    if dirty and current:
        payload = {
            "version": SNAPSHOT_VERSION,
            "updated_at": scraped_at,
            "products": merged,
        }
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            tmp.replace(path)
            result.updated = True
        except OSError as exc:
            report.warn(f"fiyat snapshot yazilamadi: {exc}")

    report.set("price_changed_count", result.changed)
    report.set("price_unchanged_count", result.unchanged)
    report.set("price_new_count", result.new)
    report.set("price_snapshot_updated", result.updated)
    report.set(
        "price_changes",
        [asdict(change) for change in result.changes],
    )

    if result.changed or result.new:
        log.info(
            "fiyatlar canli cekildi: %d urun (%d listing, %d PDP)",
            result.live,
            result.listing,
            result.pdp,
        )
        if not previous:
            log.info(
                "ilk fiyat snapshot'i: %d fiyatli urun",
                result.priced,
            )
        log.info(
            "fiyat guncellemesi: %d guncellendi, %d degismedi, %d yeni",
            result.changed,
            result.unchanged,
            result.new,
        )
        _log_changes(result.changes[:LOG_CHANGE_LIMIT])
        if len(result.changes) > LOG_CHANGE_LIMIT:
            log.info(
                "fiyat guncellemesi: %d degisiklik daha "
                "(tamami rapora yazildi)",
                len(result.changes) - LOG_CHANGE_LIMIT,
            )
    else:
        log.info(
            "fiyatlar canli cekildi: %d urun; fiyatlar degismedi "
            "(%d fiyatli urun dogrulandi)",
            result.live,
            result.unchanged,
        )

    return result
