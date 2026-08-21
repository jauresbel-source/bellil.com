"""Construction et envoi de l'email quotidien récapitulatif."""

from __future__ import annotations

import os
import smtplib
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

from scrapers.generic import Listing


def _listing_html(listing: Listing) -> str:
    meta_bits = [b for b in (listing.date, listing.price) if b]
    meta = " · ".join(escape(b) for b in meta_bits)
    return f"""
    <li style="margin-bottom:14px;">
      <a href="{escape(listing.url)}" style="font-weight:bold;color:#1a4d8f;text-decoration:none;">
        {escape(listing.title)}
      </a><br>
      <span style="color:#555;">{escape(listing.commune)}</span>
      {f'<br><span style="color:#888;font-size:13px;">{meta}</span>' if meta else ''}
      <br><span style="color:#aaa;font-size:12px;">Source : {escape(listing.source)}</span>
    </li>
    """


def build_email(
    new_listings: list[Listing],
    total_scanned: int,
    errors: list[str],
) -> tuple[str, str]:
    today = date.today().strftime("%d/%m/%Y")

    if new_listings:
        subject = f"🏠 {len(new_listings)} nouvelle(s) enchère(s) immobilière(s) - {today}"
    else:
        subject = f"🏠 Enchères immobilières - aucune nouveauté - {today}"

    by_commune: dict[str, list[Listing]] = {}
    for listing in new_listings:
        by_commune.setdefault(listing.commune, []).append(listing)

    sections = []
    for commune, items in sorted(by_commune.items()):
        items_html = "\n".join(_listing_html(i) for i in items)
        sections.append(f"""
        <h3 style="margin-top:24px;">{escape(commune)} ({len(items)})</h3>
        <ul style="list-style:none;padding-left:0;">{items_html}</ul>
        """)

    body_html = "\n".join(sections) if sections else (
        "<p>Aucune nouvelle enchère détectée aujourd'hui pour "
        "Bagnolet, Montreuil et Courbevoie.</p>"
    )

    diagnostics_html = ""
    if errors:
        error_items = "".join(f"<li>{escape(e)}</li>" for e in errors)
        diagnostics_html = f"""
        <hr style="margin-top:32px;">
        <p style="color:#b00;font-size:13px;">
          ⚠️ Certaines sources n'ont pas pu être lues aujourd'hui :
        </p>
        <ul style="color:#b00;font-size:13px;">{error_items}</ul>
        """

    html = f"""
    <html>
    <body style="font-family:Arial,Helvetica,sans-serif;color:#222;max-width:640px;margin:0 auto;">
      <h2>Veille enchères immobilières - {today}</h2>
      <p style="color:#666;font-size:13px;">
        Communes suivies : Bagnolet, Montreuil, Courbevoie ·
        {total_scanned} annonce(s) analysée(s) au total aujourd'hui.
      </p>
      {body_html}
      {diagnostics_html}
    </body>
    </html>
    """

    text_lines = [f"Veille enchères immobilières - {today}", ""]
    if new_listings:
        for commune, items in sorted(by_commune.items()):
            text_lines.append(f"{commune} ({len(items)})")
            for i in items:
                meta = " / ".join(b for b in (i.date, i.price) if b)
                text_lines.append(f"  - {i.title} [{i.source}] {meta}".rstrip())
                text_lines.append(f"    {i.url}")
            text_lines.append("")
    else:
        text_lines.append("Aucune nouvelle enchère détectée aujourd'hui.")

    if errors:
        text_lines.append("")
        text_lines.append("Sources en erreur :")
        text_lines.extend(f"  - {e}" for e in errors)

    return subject, html, "\n".join(text_lines)


def send_email(subject: str, html_body: str, text_body: str) -> None:
    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ["SMTP_USER"]
    smtp_password = os.environ["SMTP_PASSWORD"]
    mail_from = os.environ.get("MAIL_FROM", smtp_user)
    mail_to = os.environ["MAIL_TO"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = mail_from
    msg["To"] = mail_to
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.sendmail(mail_from, [mail_to], msg.as_string())
