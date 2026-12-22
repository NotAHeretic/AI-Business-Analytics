import os
import json
import urllib.parse
import urllib.request

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def resolve_hostname(hostname):
    """Resolve hostname using Cloudflare DNS-over-HTTPS."""

    url = (
        "https://cloudflare-dns.com/dns-query"
        f"?name={urllib.parse.quote(hostname)}&type=A"
    )

    request = urllib.request.Request(
        url,
        headers={"accept": "application/dns-json"}
    )

    with urllib.request.urlopen(request, timeout=10) as response:
        data = json.load(response)

    if data.get("Status") != 0:
        raise ConnectionError("Cloudflare DNS lookup failed.")

    for record in data.get("Answer", []):
        if record.get("type") == 1:
            return record["data"]

    raise ConnectionError("No IPv4 address found for database host.")


def get_db_connection():
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL not found in .env")

    hostname = urllib.parse.urlparse(DATABASE_URL).hostname

    if not hostname:
        raise ValueError("Invalid DATABASE_URL hostname.")

    ip_address = resolve_hostname(hostname)

    conn = psycopg.connect(
        DATABASE_URL,
        hostaddr=ip_address
    )

    register_vector(conn)

    return conn