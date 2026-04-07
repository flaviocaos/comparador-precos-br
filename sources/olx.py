"""
sources/olx.py
Scraping da OLX Brasil — anúncios de produtos usados.
Site: https://www.olx.com.br
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import json

BASE_URL = "https://www.olx.com.br"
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
    Busca anúncios na OLX por termo.
    Tenta extrair dados do JSON embutido na página.
    Retorna DataFrame com os resultados.
    """
    url = f"{BASE_URL}/brasil"
    params = {"q": query}

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=12)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
    except requests.RequestException as e:
        print(f"[OLX] Erro na requisição: {e}")
        return pd.DataFrame()

    # Tenta extrair JSON do estado da página (Next.js)
    script = soup.find("script", id="__NEXT_DATA__")
    if script:
        try:
            data   = json.loads(script.string)
            ads    = (data.get("props", {})
                         .get("pageProps", {})
                         .get("ads", []))
            return _parse_json_ads(ads[:limit])
        except (json.JSONDecodeError, KeyError):
            pass

    # Fallback: scraping HTML direto
    items = soup.find_all("li", class_=lambda c: c and "ad" in c.lower())[:limit]
    results = []
    for item in items:
        try:
            title_tag = item.find(["h2", "h3", "span"])
            title = title_tag.get_text(strip=True) if title_tag else "N/A"

            price_tag = item.find(class_=lambda c: c and "price" in c.lower())
            price_text = price_tag.get_text(strip=True) if price_tag else "0"
            price = _parse_price(price_text)

            link_tag = item.find("a", href=True)
            url_item = link_tag["href"] if link_tag else ""

            img_tag = item.find("img")
            image_url = img_tag.get("src", "") if img_tag else ""

            results.append({
                "source":        "OLX",
                "title":         title,
                "price":         price,
                "price_fmt":     f"R$ {price:.2f}",
                "condition":     "Usado",
                "seller":        "Anunciante OLX",
                "free_shipping": False,
                "image_url":     image_url,
                "url":           url_item,
            })
        except Exception:
            continue

    return pd.DataFrame(results)


def _parse_json_ads(ads: list) -> pd.DataFrame:
    results = []
    for ad in ads:
        price_raw = ad.get("price", "0")
        price = _parse_price(str(price_raw))
        results.append({
            "source":        "OLX",
            "title":         ad.get("subject", "N/A"),
            "price":         price,
            "price_fmt":     f"R$ {price:.2f}",
            "condition":     "Usado",
            "seller":        ad.get("user", {}).get("name", "N/A"),
            "free_shipping": False,
            "image_url":     ad.get("thumbnail", ""),
            "url":           ad.get("url", ""),
        })
    return pd.DataFrame(results)


def _parse_price(text: str) -> float:
    try:
        cleaned = text.replace("R$", "").replace(".", "").replace(",", ".").strip()
        return float(cleaned)
    except ValueError:
        return 0.0