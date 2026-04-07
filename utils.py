"""
utils.py
Funções auxiliares para o Comparador de Preços BR.
"""

import pandas as pd


SOURCE_COLORS = {
    "Mercado Livre": "#fff159",
    "Estante Virtual": "#2980b9",
    "Enjoei":        "#ff6b9d",
    "OLX":           "#f47920",
    "Elo7":          "#7b2d8b",
    "Buscapé":       "#e8192c",
    "Zoom":          "#00aaff",
}

SOURCE_ICONS = {
    "Mercado Livre": "🛒",
    "Estante Virtual": "📚",
    "Enjoei":        "♻️",
    "OLX":           "📋",
    "Elo7":          "🎨",
    "Buscapé":       "🔍",
    "Zoom":          "🔎",
}


def merge_results(dfs: list[pd.DataFrame]) -> pd.DataFrame:
    """Combina resultados de múltiplas fontes em um único DataFrame."""
    valid = [df for df in dfs if not df.empty]
    if not valid:
        return pd.DataFrame()
    return pd.concat(valid, ignore_index=True)


def filter_results(df: pd.DataFrame,
                   sources: list[str] | None = None,
                   condition: str = "Todos",
                   max_price: float | None = None,
                   min_price: float | None = None) -> pd.DataFrame:
    """Aplica filtros de fonte, condição e faixa de preço."""
    if df.empty:
        return df

    if sources:
        df = df[df["source"].isin(sources)]

    if condition != "Todos":
        df = df[df["condition"] == condition]

    if min_price is not None:
        df = df[df["price"] >= min_price]

    if max_price is not None:
        df = df[df["price"] <= max_price]

    return df.reset_index(drop=True)


def sort_results(df: pd.DataFrame, by: str = "price", ascending: bool = True) -> pd.DataFrame:
    if by not in df.columns or df.empty:
        return df
    return df.sort_values(by, ascending=ascending).reset_index(drop=True)


def df_to_csv(df: pd.DataFrame) -> bytes:
    cols = ["source", "title", "price_fmt", "condition", "seller", "free_shipping", "url"]
    cols = [c for c in cols if c in df.columns]
    return df[cols].rename(columns={
        "source": "Fonte",
        "title": "Título",
        "price_fmt": "Preço",
        "condition": "Condição",
        "seller": "Vendedor",
        "free_shipping": "Frete Grátis",
        "url": "Link",
    }).to_csv(index=False).encode("utf-8")


def build_product_card(item: dict) -> str:
    """Gera HTML de card de produto para exibição via components.html."""
    source  = item.get("source", "")
    color   = SOURCE_COLORS.get(source, "#667eea")
    icon    = SOURCE_ICONS.get(source, "🛍️")
    free_ship = "✅ Frete grátis" if item.get("free_shipping") else ""
    cond_color = "#27ae60" if item.get("condition") == "Novo" else "#e67e22"
    img = item.get("image_url", "") or "https://via.placeholder.com/120x120?text=Sem+Foto"

    return f"""
    <div style="
        border-radius:14px;overflow:hidden;background:#fff;
        box-shadow:0 4px 18px rgba(0,0,0,0.10);
        display:flex;flex-direction:column;height:100%;
        transition:transform 0.2s,box-shadow 0.2s;
    " onmouseover="this.style.transform='translateY(-5px)';this.style.boxShadow='0 12px 32px rgba(0,0,0,0.18)'"
       onmouseout="this.style.transform='translateY(0)';this.style.boxShadow='0 4px 18px rgba(0,0,0,0.10)'">

        <!-- Badge fonte -->
        <div style="background:{color};padding:6px 12px;display:flex;align-items:center;gap:6px;">
            <span style="font-size:14px;">{icon}</span>
            <span style="font-weight:800;font-size:12px;color:#222;">{source}</span>
        </div>

        <!-- Imagem -->
        <div style="background:#f8f9fa;padding:16px;text-align:center;">
            <img src="{img}" style="width:110px;height:110px;object-fit:contain;border-radius:8px;"
                 onerror="this.src='https://via.placeholder.com/110x110?text=Sem+Foto'"/>
        </div>

        <!-- Conteúdo -->
        <div style="padding:14px;display:flex;flex-direction:column;gap:6px;flex:1;">
            <p style="font-weight:700;font-size:12px;color:#1a1a2e;margin:0;
                      overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;
                      -webkit-box-orient:vertical;min-height:32px;">
                {item.get('title','')}
            </p>
            <p style="font-size:22px;font-weight:900;color:#27ae60;margin:0;">
                {item.get('price_fmt','R$ --')}
            </p>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <span style="background:{cond_color};color:white;padding:2px 8px;
                      border-radius:20px;font-size:10px;font-weight:700;">
                    {item.get('condition','')}
                </span>
                {f'<span style="background:#27ae60;color:white;padding:2px 8px;border-radius:20px;font-size:10px;font-weight:700;">{free_ship}</span>' if free_ship else ''}
            </div>
            <p style="font-size:11px;color:#777;margin:0;">🏪 {item.get('seller','')}</p>
            <a href="{item.get('url','#')}" target="_blank" style="
                display:block;margin-top:auto;padding:8px 0;
                background:linear-gradient(135deg,#667eea,#764ba2);
                color:white;border-radius:10px;text-decoration:none;
                font-size:12px;font-weight:700;text-align:center;">
                Ver oferta →
            </a>
        </div>
    </div>
    """