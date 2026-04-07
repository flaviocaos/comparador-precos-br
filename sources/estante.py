"""
sources/estante.py
Scraping da Estante Virtual — livros novos e usados.
Site: https://www.estantevirtual.com.br
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd

BASE_URL = "https://www.estantevirtual.com.br"
HEADERS  = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def search(query: str, limit: int = 20) -> pd.DataFrame:
    """
    Busca livros na Estante Virtual por título/termo.
    Retorna DataFrame com os resultados.
    """
    url = f"{BASE_URL}/busca"
    params = {"q": query}

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
    except requests.RequestException as e:
        print(f"[Estante] Erro na requisição: {e}")
        return pd.DataFrame()

    items = soup.find_all("div", class_="busca-resultado")[:limit]
    if not items:
        # tenta seletor alternativo
        items = soup.find_all("article")[:limit]

    results = []
    for item in items:
        try:
            title_tag = item.find(["h2", "h3", "a"])
            title = title_tag.get_text(strip=True) if title_tag else "N/A"

            price_tag = item.find(class_=lambda c: c and "preco" in c.lower())
            price_text = price_tag.get_text(strip=True) if price_tag else "0"
            price = _parse_price(price_text)

            link_tag = item.find("a", href=True)
            url = BASE_URL + link_tag["href"] if link_tag and link_tag["href"].startswith("/") else (link_tag["href"] if link_tag else "")

            img_tag = item.find("img")
            image_url = img_tag.get("src", "") if img_tag else ""

            cond_tag = item.find(class_=lambda c: c and "condi" in c.lower())
            condition = cond_tag.get_text(strip=True) if cond_tag else "Usado"

            results.append({
                "source":        "Estante Virtual",
                "title":         title,
                "price":         price,
                "price_fmt":     f"R$ {price:.2f}",
                "condition":     condition,
                "seller":        "Sebo/Livraria",
                "free_shipping": False,
                "image_url":     image_url,
                "url":           url,
            })
        except Exception:
            continue

    return pd.DataFrame(results)


def _parse_price(text: str) -> float:
    """Converte texto de preço brasileiro para float."""
    try:
        cleaned = text.replace("R$", "").replace(".", "").replace(",", ".").strip()
        return float(cleaned)
    except ValueError:
        return 0.0