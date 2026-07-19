from __future__ import annotations

from datetime import datetime

from app.config import load_config
from app.domain.doc_types import infer_doc_type


def _metadata_is_current(effective_date: str, today: datetime.date) -> bool:
    if not effective_date or effective_date == "unknown":
        return True
    try:
        published_on = datetime.fromisoformat(effective_date).date()
    except ValueError:
        return True
    return published_on <= today


def document_catalog_tool(include_content_hint: bool = True) -> dict:
    config = load_config()
    today = datetime.now().date()
    catalog = []

    for item in config["documents"]:
        effective_date = item.get("effective_date", "unknown")
        is_current = _metadata_is_current(effective_date, today)

        catalog.append(
            {
                "file": item["file"],
                "title": item["title"],
                "doc_type": item["doc_type"],
                "effective_date": effective_date,
                "is_current": is_current,
            }
        )

    lines = [
        f"- {entry['title']} ({entry['file']}) | típus: {entry['doc_type']} | "
        f"katalógus szerint aktuális: {'igen' if entry['is_current'] else 'ellenőrizendő'} | "
        f"hatály kezdete: {entry['effective_date']}"
        for entry in catalog
    ]
    output = "Elérhető compliance dokumentumok:\n" + "\n".join(lines)
    if include_content_hint:
        output += (
            "\n\nA részletes tartalomhoz tegyen fel konkrét szabályzati kérdést "
            "(RAG útvonal)."
        )
    return {
        "tool_name": "document_catalog",
        "catalog": catalog,
        "output": output,
    }


def policy_validity_tool(doc_type: str | None = None, query: str | None = None) -> dict:
    if doc_type is None and query:
        doc_type = infer_doc_type(query)

    catalog = document_catalog_tool(include_content_hint=False)["catalog"]
    matches = [item for item in catalog if item["doc_type"] == doc_type] if doc_type else catalog

    if doc_type and not matches:
        return {
            "tool_name": "policy_validity",
            "output": (
                f"A katalógusban nem található egyértelmű `{doc_type}` típusú dokumentum. "
                "Pontosítsa a kérdést, vagy kérjen dokumentumlistát."
            ),
            "matches": [],
        }

    if len(matches) == 1:
        item = matches[0]
        status = "igen, a metaadat szerint aktuális" if item["is_current"] else "ellenőrizendő"
        output = (
            f"A kérdés a(z) **{item['title']}** dokumentumra vonatkozik.\n\n"
            f"Válasz: **{status}** (hatály kezdete: {item['effective_date']}).\n\n"
            f"Megjegyzés: ez katalógus metaadat ellenőrzés, nem jogi minősítés.\n\n"
            f"Forrás metaadat: `{item['file']}`"
        )
    else:
        lines = [
            (
                f"{item['title']} -> "
                f"{'aktuális' if item['is_current'] else 'ellenőrizendő'} "
                f"(hatály: {item['effective_date']})"
            )
            for item in matches
        ]
        output = (
            "Az alábbi dokumentumok metaadat-szerinti státusza:\n\n"
            + "\n".join(f"- {line}" for line in lines)
            + "\n\nMegjegyzés: metaadat ellenőrzés, nem helyettesíti a teljes jogi értékelést."
        )

    return {
        "tool_name": "policy_validity",
        "matches": matches,
        "output": output,
    }
