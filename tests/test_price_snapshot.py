from __future__ import annotations

import json
import logging
from decimal import Decimal
from pathlib import Path

from arcelikPriceScrapper.models import ProductRow
from arcelikPriceScrapper.price_snapshot import update_price_snapshot
from arcelikPriceScrapper.report import Report


def _row(
    name: str,
    price: Decimal | None,
    *,
    product_id: str = "1",
    source: str = "listing",
    discounted_source: str | None = None,
    url: str = "https://example.test/1",
    discounted: Decimal | None = None,
) -> ProductRow:
    return ProductRow(
        name=name,
        product_id=product_id,
        price=price,
        discounted_price=discounted,
        kind="product" if source == "listing" else "explicit",
        price_source=source,
        discounted_source=discounted_source or source,
        url=url,
        scraped_at="2026-11-30T00:00:00Z",
    )


def test_snapshot_detects_new_changed_unchanged(tmp_path: Path) -> None:
    path = tmp_path / "price_snapshot.json"
    first = update_price_snapshot(
        path,
        [_row("A", Decimal("100"))],
        "2026-11-30T00:00:00Z",
        Report("prices"),
    )
    assert first.new == 1
    assert first.updated is True
    assert path.exists()

    report = Report("prices")
    second = update_price_snapshot(
        path,
        [_row("A", Decimal("120"))],
        "2026-11-30T01:00:00Z",
        report,
    )
    assert second.changed == 1
    assert second.unchanged == 0
    assert report.data["price_changed_count"] == 1
    assert report.data["price_live_count"] == 1

    third = update_price_snapshot(
        path,
        [_row("A", Decimal("120"))],
        "2026-11-30T02:00:00Z",
        Report("prices"),
    )
    assert third.changed == 0
    assert third.unchanged == 1
    assert third.updated is False

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["products"]["1"]["price"] == "120"


def test_snapshot_ignores_cached_explicit_price(tmp_path: Path) -> None:
    path = tmp_path / "price_snapshot.json"
    update_price_snapshot(
        path,
        [_row("A", Decimal("100"))],
        "2026-11-30T00:00:00Z",
        Report("prices"),
    )
    report = Report("prices")
    result = update_price_snapshot(
        path,
        [_row("A", Decimal("50"), source="cache")],
        "2026-11-30T01:00:00Z",
        report,
    )
    assert result.live == 0
    assert result.updated is False
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["products"]["1"]["price"] == "100"


def test_snapshot_ignores_cached_discount_change(tmp_path: Path) -> None:
    path = tmp_path / "price_snapshot.json"
    update_price_snapshot(
        path,
        [_row("A", Decimal("100"), discounted=Decimal("90"))],
        "2026-11-30T00:00:00Z",
        Report("prices"),
    )
    result = update_price_snapshot(
        path,
        [
            _row(
                "A",
                Decimal("100"),
                discounted=Decimal("70"),
                discounted_source="cache",
            )
        ],
        "2026-11-30T01:00:00Z",
        Report("prices"),
    )
    assert result.changed == 0
    assert result.unchanged == 1


def test_snapshot_removed_price_and_partial_run(tmp_path: Path) -> None:
    path = tmp_path / "price_snapshot.json"
    update_price_snapshot(
        path,
        [_row("A", Decimal("100"))],
        "2026-11-30T00:00:00Z",
        Report("prices"),
    )
    removed = update_price_snapshot(
        path,
        [_row("A", None)],
        "2026-11-30T01:00:00Z",
        Report("prices"),
    )
    assert removed.changed == 1
    assert removed.changes[0].kind == "removed"

    partial = update_price_snapshot(
        path,
        [_row("B", Decimal("200"), product_id="2")],
        "2026-11-30T02:00:00Z",
        Report("prices"),
        partial=True,
    )
    assert partial.updated is False
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert "2" not in payload["products"]


def test_snapshot_logs_initial_baseline(
    tmp_path: Path, caplog: logging.LogRecord
) -> None:
    path = tmp_path / "price_snapshot.json"
    with caplog.at_level(logging.INFO, logger="scrapper.price_snapshot"):
        update_price_snapshot(
            path,
            [_row("A", Decimal("100"))],
            "2026-11-30T00:00:00Z",
            Report("prices"),
        )
    assert "ilk fiyat snapshot'i: 1 fiyatli urun" in caplog.text
    assert (
        "fiyat guncellemesi: 0 guncellendi, 0 degismedi, 1 yeni"
        in caplog.text
    )
    assert "fiyat eklendi: A" in caplog.text


def test_snapshot_logs_unchanged_and_changed(
    tmp_path: Path, caplog: logging.LogRecord
) -> None:
    path = tmp_path / "price_snapshot.json"
    update_price_snapshot(
        path,
        [_row("A", Decimal("100"))],
        "2026-11-30T00:00:00Z",
        Report("prices"),
    )
    with caplog.at_level(logging.INFO, logger="scrapper.price_snapshot"):
        update_price_snapshot(
            path,
            [_row("A", Decimal("100"))],
            "2026-11-30T01:00:00Z",
            Report("prices"),
        )
    assert "fiyatlar degismedi" in caplog.text

    caplog.clear()
    with caplog.at_level(logging.INFO, logger="scrapper.price_snapshot"):
        update_price_snapshot(
            path,
            [_row("A", Decimal("120"))],
            "2026-11-30T02:00:00Z",
            Report("prices"),
        )
    assert "fiyat guncellendi: A" in caplog.text
