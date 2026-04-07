"""
sources/mercadolivre.py
Integração com a API pública do Mercado Livre.
Documentação: https://developers.mercadolivre.com.br
"""

import requests
import pandas as pd

BASE_URL = "https://api.mercadolivre.com.br"
SITE_ID  = "MLB"  # Brasil

HEADERS = {"User-Agent": "comparador-precos-br/1.0"}


def search(query: str, limit: int = 20) -> pd.DataFrame:
    """
    Busca produtos no Mercado Livre via API oficial.
    Retorna DataFrame com os resultados.
    """
    url = f"{BASE_URL}/sites/{SITE_ID}/search"
    params = {"q": query, "limit": limit}

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as e:
        print(f"[ML] Erro na requisição: {e}")
        return pd.DataFrame()

    results = data.get("results", [])
    if not results:
        return pd.DataFrame()

    books = []
    for item in results:
        shipping = item.get("shipping", {})
        books.append({
            "source":       "Mercado Livre",
            "title":        item.get("title", ""),
            "price":        item.get("price", 0.0),
            "price_fmt":    f"R$ {item.get('price', 0):.2f}",
            "condition":    "Novo" if item.get("condition") == "new" else "Usado",
            "seller":       item.get("seller", {}).get("nickname", "N/A"),
            "free_shipping": shipping.get("free_shipping", False),
            "image_url":    item.get("thumbnail", ""),
            "url":          item.get("permalink", ""),
        })

    return pd.DataFrame(books)