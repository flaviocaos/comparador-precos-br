"""
sources/zoom.py
Scraping do Zoom — comparador de preços.
Site: https://www.zoom.com.br
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd

BASE_URL = "https://www.zoom.com.br"
HEADERS  = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9",
}


def search(query: str, limit: int = 20) -> pd.DataFrame:
    """
    Busca produtos no Zoom por termo.
    Retorna DataFrame com os resultados.
    """
    url = f"{BASE_URL}/search"
    params = {"q": query}

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=12)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
    except requests.RequestException as e:
        print(f"[Zoom] Erro na requisição: {e}")
        return pd.DataFrame()

    items = soup.find_all("div", class_=lambda c: c and "product" in c.lower())[:limit]
    if not items:
        items = soup.find_all("article")[:limit]

    results = []
    for item in items:
        try:
            title_tag = item.find(["h2", "h3", "a"])
            title = title_tag.get_text(strip=True) if title_tag else "N/A"

            price_tag = item.find(class_=lambda c: c and "price" in c.lower())
            price_text = price_tag.get_text(strip=True) if price_tag else "0"
            price = _parse_price(price_text)

            link_tag = item.find("a", href=True)
            if link_tag:
                href = link_tag["href"]
                item_url = BASE_URL + href if href.startswith("/") else href
            else:
                item_url = ""

            img_tag = item.find("img")
            image_url = img_tag.get("src", img_tag.get("data-src", "")) if img_tag else ""

            seller_tag = item.find(class_=lambda c: c and "seller" in c.lower())
            seller = seller_tag.get_text(strip=True) if seller_tag else "Loja parceira"

            results.append({
                "source":        "Zoom",
                "title":         title,
                "price":         price,
                "price_fmt":     f"R$ {price:.2f}",
                "condition":     "Novo",
                "seller":        seller,
                "free_shipping": False,
                "image_url":     image_url,
                "url":           item_url,
            })
        except Exception:
            continue

    return pd.DataFrame(results)


def _parse_price(text: str) -> float:
    try:
        cleaned = text.replace("R$", "").replace(".", "").replace(",", ".").strip()
        return float(cleaned)
    except ValueError:
        return 0.0