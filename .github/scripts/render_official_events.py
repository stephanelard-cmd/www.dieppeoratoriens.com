#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

BASE = "https://dieppeoratoriens.com"
SOURCE_URL = "https://www.dieppetourisme.com/agenda/tout-lagenda/"


def parse_generated_at(raw: str) -> datetime:
    return datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Paris"))


def add_text_tag(soup: BeautifulSoup, parent, name: str, text: str, **attrs):
    tag = soup.new_tag(name, **attrs)
    tag.string = text
    parent.append(tag)
    return tag


def build_card(soup: BeautifulSoup, event: dict) -> object:
    article = soup.new_tag("article")
    article["class"] = ["card", "event-card"]
    article["data-category"] = " ".join(event.get("categories") or ["culture"])
    article["data-event-end"] = event["end"]
    article["data-official-event"] = "true"
    article["data-event-id"] = str(event.get("id") or "")

    add_text_tag(soup, article, "p", event["date_label"], attrs={"class": "event-date"})
    add_text_tag(soup, article, "h3", event["title"])
    add_text_tag(soup, article, "p", event.get("place") or "Dieppe et ses environs", attrs={"class": "event-place"})
    add_text_tag(soup, article, "p", event.get("description") or "Consultez la fiche officielle pour les détails et les horaires.")

    link = soup.new_tag("a", href=event["url"])
    link["class"] = ["event-link"]
    link["rel"] = ["external", "noopener"]
    link["target"] = "_blank"
    link.string = "Consulter la fiche officielle"
    article.append(link)
    return article


def event_schema(event: dict) -> dict:
    address = event.get("address") or {}
    location = {
        "@type": "Place",
        "name": event.get("place") or "Dieppe et ses environs",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": address.get("street") or "",
            "postalCode": address.get("postal_code") or "",
            "addressLocality": address.get("city") or "Dieppe",
            "addressRegion": "Normandie",
            "addressCountry": address.get("country") or "FR",
        },
    }
    node = {
        "@type": "Event",
        "name": event["title"],
        "description": event.get("description") or "",
        "startDate": event["start"],
        "endDate": event["end"],
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "location": location,
        "url": event["url"],
        "sameAs": event["url"],
        "organizer": {"@type": "Organization", "name": "Dieppe-Normandie Tourisme", "url": SOURCE_URL},
    }
    if event.get("image"):
        node["image"] = [event["image"]]
    if event.get("free"):
        node["isAccessibleForFree"] = True
    return node


def remove_dynamic_schema(soup: BeautifulSoup) -> None:
    for script in list(soup.find_all("script", attrs={"type": "application/ld+json"})):
        text = script.string or script.get_text()
        if '"Event"' in text or "'Event'" in text or "agenda-dieppe.html#webpage" in text:
            script.decompose()


def run_multilingual_generator(site_root: Path) -> None:
    generator = Path(__file__).with_name("generate_multilingual_site.py")
    if not generator.exists():
        raise SystemExit(f"Générateur multilingue introuvable : {generator}")
    subprocess.run([sys.executable, str(generator), str(site_root)], check=True)

    flag_enhancer = Path(__file__).with_name("add_visible_language_flags.py")
    if not flag_enhancer.exists():
        raise SystemExit(f"Générateur de drapeaux introuvable : {flag_enhancer}")
    subprocess.run([sys.executable, str(flag_enhancer), str(site_root)], check=True)


# Titres, descriptions et H1 calés sur les requêtes réelles de Search Console (« agenda dieppe 2026 »,
# « sehenswürdigkeiten dieppe », « que ver en dieppe »…). {year} suit le calendrier : aucune retouche au 1er janvier.
AGENDA_COPY = {
    "fr": {
        "title": "Agenda Dieppe {year} : événements et sorties | Oratoriens",
        "description": "Que faire à Dieppe ? Marchés, expositions, spectacles et sorties nature {year}, d’après l’agenda de l’Office de Tourisme, mis à jour chaque jour.",
        "h1": "Agenda de Dieppe {year} : événements et sorties",
        "lead": "Marchés, expositions, spectacles et sorties nature à Dieppe et dans les environs, d’après l’agenda de l’Office de Tourisme Dieppe-Normandie. Les événements terminés disparaissent de la liste.",
        "months_label": "Aller à un mois",
    },
    "en": {
        "title": "What’s on in Dieppe {year}: events calendar | Oratoriens",
        "description": "Markets, exhibitions, shows and nature walks in Dieppe in {year}, from the official Tourist Office calendar and updated every day.",
        "h1": "What’s on in Dieppe {year}: events calendar",
        "lead": "Markets, exhibitions, shows and nature walks in and around Dieppe, from the Dieppe-Normandie Tourist Office calendar. Past events drop off the list.",
        "months_label": "Jump to a month",
    },
    "de": {
        "title": "Veranstaltungen in Dieppe {year}: Kalender | Oratoriens",
        "description": "Märkte, Ausstellungen, Aufführungen und Naturführungen in Dieppe {year}, aus dem offiziellen Kalender der Touristeninformation, täglich aktualisiert.",
        "h1": "Veranstaltungen in Dieppe {year}",
        "lead": "Märkte, Ausstellungen, Aufführungen und Naturführungen in Dieppe und Umgebung, aus dem Kalender der Touristeninformation Dieppe-Normandie. Vergangene Termine werden ausgeblendet.",
        "months_label": "Zu einem Monat springen",
    },
    "es": {
        "title": "Agenda de Dieppe {year}: eventos y mercados | Oratoriens",
        "description": "Mercados, exposiciones, espectáculos y salidas a la naturaleza en Dieppe en {year}, según la agenda de la Oficina de Turismo, actualizada cada día.",
        "h1": "Agenda de Dieppe {year}: eventos y mercados",
        "lead": "Mercados, exposiciones, espectáculos y salidas a la naturaleza en Dieppe y sus alrededores, según la agenda de la Oficina de Turismo Dieppe-Normandie. Los eventos finalizados se ocultan.",
        "months_label": "Ir a un mes",
    },
}
DISCOVER_COPY = {
    "fr": {
        "title": "Que faire à Dieppe : activités & restaurants | Oratoriens",
        "description": "Que faire à Dieppe ? Port, château-musée, marché, plage, Cité de la Mer, trois itinéraires à pied, idées pour la pluie, excursions et restaurants du port.",
        "h1": "Que faire à Dieppe et où manger près du port",
    },
    "en": {
        "title": "Things to do in Dieppe: sights & restaurants | Oratoriens",
        "description": "What to see in Dieppe: harbour, castle museum, market, beach, Cité de la Mer, three easy walks, rainy-day ideas, day trips and harbour restaurants.",
        "h1": "Things to do in Dieppe and where to eat near the harbour",
    },
    "de": {
        "title": "Dieppe Sehenswürdigkeiten & Restaurants | Oratoriens",
        "description": "Sehenswürdigkeiten in Dieppe: Hafen, Schlossmuseum, Markt, Strand, Cité de la Mer, drei Spaziergänge, Tipps bei Regen, Ausflüge und Restaurants.",
        "h1": "Sehenswürdigkeiten in Dieppe, Aktivitäten und Restaurants am Hafen",
    },
    "es": {
        "title": "Qué ver en Dieppe: visitas y restaurantes | Oratoriens",
        "description": "Qué ver en Dieppe: puerto, castillo-museo, mercado, playa, Cité de la Mer, tres paseos, ideas para la lluvia, excursiones y restaurantes del puerto.",
        "h1": "Qué ver y hacer en Dieppe, y dónde comer cerca del puerto",
    },
}
MONTHS = {
    "fr": ("Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"),
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"),
    "de": ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"),
    "es": ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"),
}
MAX_MONTH_LINKS = 8
MONTH_LINKS_JS = (
    'document.querySelector(".agenda-months").addEventListener("click",(event)=>{'
    'const link=event.target.closest("a");if(!link)return;'
    'const month=link.hash.replace("#agenda-","");'
    'const target=[...document.querySelectorAll(".event-card:not([hidden])")].find((card)=>card.dataset.eventMonth>=month);'
    'if(target){event.preventDefault();target.scrollIntoView();}});'
)


def year_label(today: date) -> str:
    """Dès novembre, les visiteurs cherchent déjà l’année suivante."""
    return f"{today.year}-{today.year + 1}" if today.month >= 11 else str(today.year)


def set_page_copy(soup: BeautifulSoup, copy: dict[str, str]) -> None:
    title, description = copy["title"], copy["description"]
    if soup.title is None:
        raise SystemExit("Balise <title> introuvable")
    soup.title.string = title
    for attribute, key, value in (
        ("name", "description", description),
        ("property", "og:title", title),
        ("property", "og:description", description),
        ("name", "twitter:title", title),
        ("name", "twitter:description", description),
    ):
        tag = soup.find("meta", attrs={attribute: key})
        if tag is None:
            tag = soup.new_tag("meta")
            tag[attribute] = key
            soup.head.append(tag)
        tag["content"] = value
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        payload = json.loads(script.string or script.get_text())
        nodes = payload.get("@graph", [payload]) if isinstance(payload, dict) else []
        for node in nodes:
            if node.get("@type") == "WebPage":
                node["name"], node["description"] = title, description
        script.string = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def add_month_links(soup: BeautifulSoup, language: str, events: list[dict], today: date) -> None:
    """Ancre le premier rendez-vous commençant dans chaque mois à venir (cartes et événements ont le même ordre)."""
    for old in soup.select(".agenda-months"):
        old.decompose()
    grid = soup.select_one(".event-grid")
    cards = grid.select("[data-official-event]") if grid else []
    if len(cards) != len(events):
        raise SystemExit("Cartes et événements désynchronisés")
    current = f"{today:%Y-%m}"
    months: dict[str, str] = {}
    for card, event in zip(cards, events):
        month = event["start"][:7]
        card["data-event-month"] = month
        card["style"] = "scroll-margin-top:110px"  # sous l’en-tête fixe
        if month >= current and event["end"] >= today.isoformat() and month not in months:
            months[month] = f"agenda-{month}"
            card["id"] = months[month]
    if len(months) < 2:
        return
    nav = soup.new_tag("nav", attrs={"class": "event-filters agenda-months", "aria-label": AGENDA_COPY[language]["months_label"]})
    for month in sorted(months)[:MAX_MONTH_LINKS]:
        year, number = month.split("-")
        link = soup.new_tag("a", href=f"#{months[month]}", attrs={"class": "filter-button"})
        link.string = f"{MONTHS[language][int(number) - 1]} {year}"
        nav.append(link)
    grid.insert_before(nav)
    # Un filtre peut masquer la carte visée : viser alors la première carte visible du mois, ou du mois suivant.
    script = soup.new_tag("script")
    script.string = MONTH_LINKS_JS
    nav.append(script)


def apply_search_copy(site_root: Path, events: list[dict]) -> None:
    today = datetime.now(ZoneInfo("Europe/Paris")).date()
    for language in AGENDA_COPY:
        folder = site_root if language == "fr" else site_root / language
        agenda_path = folder / "agenda-dieppe.html"
        soup = BeautifulSoup(agenda_path.read_text(encoding="utf-8"), "html.parser")
        copy = {key: value.format(year=year_label(today)) for key, value in AGENDA_COPY[language].items()}
        set_page_copy(soup, copy)
        soup.select_one(".page-hero h1").string = copy["h1"]
        lead = soup.select_one(".page-hero .lead")
        if lead is not None:
            lead.string = copy["lead"]
        add_month_links(soup, language, events, today)
        agenda_path.write_text(str(soup), encoding="utf-8")

        discover_path = folder / "decouvrir-dieppe.html"
        soup = BeautifulSoup(discover_path.read_text(encoding="utf-8"), "html.parser")
        set_page_copy(soup, DISCOVER_COPY[language])
        soup.select_one("main h1").string = DISCOVER_COPY[language]["h1"]
        discover_path.write_text(str(soup), encoding="utf-8")


STAY_LINKS = {
    "fr": ("Séjournez sur le quai Henri IV, face au port de Dieppe.", "Voir les disponibilités",
           "Découvrir le logement", "Classement et équipements"),
    "en": ("Stay on Quai Henri IV, overlooking Dieppe harbour.", "Check availability",
           "Explore the apartment", "Classification and facilities"),
    "de": ("Übernachten Sie am Quai Henri IV mit Blick auf den Hafen von Dieppe.", "Verfügbarkeit prüfen",
           "Unterkunft ansehen", "Klassifizierung und Ausstattung"),
    "es": ("Alójate en el Quai Henri IV, frente al puerto de Dieppe.", "Consultar disponibilidad",
           "Ver el alojamiento", "Clasificación y equipamiento"),
}


def add_stay_links(site_root: Path) -> None:
    for language, (intro, availability, accommodation, classification) in STAY_LINKS.items():
        prefix = "" if language == "fr" else f"/{language}"
        page_path = site_root / prefix.lstrip("/") / "agenda-dieppe.html"
        soup = BeautifulSoup(page_path.read_text(encoding="utf-8"), "html.parser")
        hero = soup.select_one(".page-hero .wrap")
        heading = hero.find("h1") if hero else None
        if heading is None:
            raise SystemExit(f"Titre H1 de l’agenda introuvable : {page_path}")
        for old in hero.select(".agenda-stay-link"):
            old.decompose()
        stay = soup.new_tag("div", attrs={"class": "agenda-stay-link"})
        context = soup.new_tag("p")
        context.string = intro
        actions = soup.new_tag("div", attrs={"class": "actions"})
        for filename, label, style in (
            ("disponibilites.html", availability, "btn-primary"),
            ("hebergement.html", accommodation, "btn-outline"),
            ("classement-equipements.html", classification, "btn-outline"),
        ):
            link = soup.new_tag("a", href=f"{prefix}/{filename}", attrs={"class": f"btn {style}"})
            link.string = label
            actions.append(link)
        stay.extend([context, actions])
        hero.append(stay)
        page_path.write_text(str(soup), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Injecte l’agenda officiel importé dans la page publique")
    parser.add_argument("--site-root", required=True, type=Path)
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    events = payload.get("events")
    if not isinstance(events, list) or len(events) < 5:
        raise SystemExit("Le fichier d’agenda ne contient pas assez d’événements valides.")

    page_path = args.site_root / "agenda-dieppe.html"
    if not page_path.exists():
        raise SystemExit(f"Page agenda introuvable : {page_path}")
    soup = BeautifulSoup(page_path.read_text(encoding="utf-8"), "html.parser")

    grid = soup.select_one(".event-grid")
    if grid is None:
        raise SystemExit("Grille des événements introuvable.")
    grid.clear()
    for event in events:
        grid.append(build_card(soup, event))

    section = soup.select_one("#manifestations")
    if section:
        section["data-agenda-source"] = "dieppe-normandie-tourisme"
        section["data-agenda-generated-at"] = payload["generated_at"]
        eyebrow = section.select_one(".eyebrow")
        if eyebrow:
            eyebrow.string = "Import automatique de l’agenda officiel"
        heading = section.find("h2")
        if heading:
            old = section.select_one(".agenda-source-status")
            if old:
                old.decompose()
            generated = parse_generated_at(payload["generated_at"])
            status = soup.new_tag("p")
            status["class"] = ["lead", "agenda-source-status"]
            source_link = soup.new_tag("a", href=payload.get("source_url") or SOURCE_URL)
            source_link["rel"] = ["external", "noopener"]
            source_link["target"] = "_blank"
            source_link.string = "Dieppe-Normandie Tourisme"
            status.append(f"{len(events)} manifestations importées automatiquement depuis ")
            status.append(source_link)
            status.append(
                f". Dernière synchronisation : {generated.strftime('%d/%m/%Y à %H h %M')}. "
                "Les horaires et éventuelles annulations restent à vérifier sur chaque fiche officielle."
            )
            heading.insert_after(status)

    hero_lead = soup.select_one(".page-hero .lead")
    if hero_lead:
        hero_lead.string = (
            "Les manifestations publiées par l’Office de Tourisme Dieppe-Normandie sont importées automatiquement. "
            "Les événements terminés sont masqués et les nouvelles publications apparaissent lors de la prochaine synchronisation."
        )

    remove_dynamic_schema(soup)
    graph = [
        {
            "@type": "WebPage",
            "@id": BASE + "/agenda-dieppe.html#webpage",
            "url": BASE + "/agenda-dieppe.html",
            "name": "Agenda des manifestations à Dieppe et ses environs",
            "description": "Manifestations importées automatiquement depuis l’agenda officiel de Dieppe-Normandie Tourisme.",
            "inLanguage": "fr-FR",
            "dateModified": payload["generated_at"],
            "isBasedOn": payload.get("source_url") or SOURCE_URL,
        },
        *[event_schema(event) for event in events],
    ]
    structured = soup.new_tag("script")
    structured["type"] = "application/ld+json"
    structured.string = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    soup.head.append(structured)

    for tag in list(soup.find_all("meta", attrs={"name": "dieppe-events-generated-at"})):
        tag.decompose()
    marker = soup.new_tag("meta")
    marker["name"] = "dieppe-events-generated-at"
    marker["content"] = payload["generated_at"]
    soup.head.append(marker)

    page_path.write_text(str(soup), encoding="utf-8")

    public_json = args.site_root / "assets" / "data" / "dieppe-events.json"
    public_json.parent.mkdir(parents=True, exist_ok=True)
    public_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    run_multilingual_generator(args.site_root)
    add_stay_links(args.site_root)
    apply_search_copy(args.site_root, events)
    print(f"Agenda public rendu avec {len(events)} événements officiels importés.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
