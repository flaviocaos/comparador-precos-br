"""
app.py
Comparador de Preços BR — app principal Streamlit.
Busca produtos em tempo real em múltiplas fontes brasileiras.

Execução:
    streamlit run app.py
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import concurrent.futures

from sources.mercadolivre import search as ml_search
from sources.estante      import search as estante_search
from sources.enjoei       import search as enjoei_search
from sources.olx          import search as olx_search
from sources.elo7         import search as elo7_search
from sources.buscape      import search as buscape_search
from sources.zoom         import search as zoom_search
from utils import (merge_results, filter_results, sort_results,
                   df_to_csv, build_product_card, SOURCE_COLORS, SOURCE_ICONS)

# ─────────────────────────────────────────────
# Mapa de fontes disponíveis
# ─────────────────────────────────────────────
SOURCES = {
    "Mercado Livre": ml_search,
    "Estante Virtual": estante_search,
    "Enjoei":        enjoei_search,
    "OLX":           olx_search,
    "Elo7":          elo7_search,
    "Buscapé":       buscape_search,
    "Zoom":          zoom_search,
}

# ─────────────────────────────────────────────
# Configuração da página
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="🛒 Comparador de Preços BR",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# CSS Global
# ─────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #f0f4f8; }
    .block-container { padding-top: 0 !important; }

    .hero {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        border-radius: 0 0 36px 36px;
        padding: 44px 32px 36px;
        margin: -1rem -1rem 2rem -1rem;
        text-align: center;
    }
    .hero h1 { color: #fff; font-size: 2.8rem; font-weight: 900; margin: 0;
               text-shadow: 0 2px 8px rgba(0,0,0,0.15); }
    .hero p  { color: rgba(255,255,255,0.9); font-size: 1.05rem; margin: 8px 0 0; }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #11998e 0%, #0f7a72 100%);
    }
    section[data-testid="stSidebar"] * { color: #e0f7f4 !important; }
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 { color: #fff !important; }

    div[data-testid="metric-container"] {
        background: #fff; border-radius: 16px; padding: 20px;
        box-shadow: 0 4px 16px rgba(0,0,0,0.08);
        border-left: 5px solid #11998e;
    }
    div[data-testid="metric-container"] label { color: #11998e !important; font-weight: 700; }
    div[data-testid="stMetricValue"] { font-size: 2rem !important; font-weight: 900; color: #1a1a2e !important; }

    .section-title {
        font-size: 1.3rem; font-weight: 800; color: #1a1a2e;
        margin: 20px 0 12px; border-left: 5px solid #11998e; padding-left: 12px;
    }
    .stButton > button {
        border-radius: 10px !important; font-weight: 700 !important; border: none !important;
        background: linear-gradient(135deg, #11998e, #38ef7d) !important; color: #1a1a2e !important;
    }
    .stDownloadButton > button {
        border-radius: 10px !important; font-weight: 700 !important; border: none !important;
        background: linear-gradient(135deg, #667eea, #764ba2) !important; color: white !important;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Hero Header
# ─────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>🛒 Comparador de Preços BR</h1>
    <p>Busque qualquer produto e compare preços em tempo real nas principais plataformas do Brasil</p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Sidebar — filtros
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🛒 Comparador BR")
    st.markdown("---")

    st.markdown("### 🏪 Fontes de busca")
    selected_sources = []
    for src, fn in SOURCES.items():
        icon = SOURCE_ICONS.get(src, "🛍️")
        if st.checkbox(f"{icon} {src}", value=True):
            selected_sources.append(src)

    st.markdown("---")
    st.markdown("### 📦 Condição")
    condition = st.radio("", ["Todos", "Novo", "Usado"], label_visibility="collapsed")

    st.markdown("### 💰 Faixa de preço (R$)")
    col_min, col_max = st.columns(2)
    with col_min:
        min_price = st.number_input("Mín", min_value=0.0, value=0.0, step=10.0)
    with col_max:
        max_price = st.number_input("Máx", min_value=0.0, value=10000.0, step=10.0)

    st.markdown("### ↕️ Ordenar por")
    sort_by = st.selectbox("", ["Menor preço", "Maior preço", "Título A-Z"], label_visibility="collapsed")

    st.markdown("### 📄 Resultados por fonte")
    limit = st.slider("", min_value=5, max_value=30, value=10, label_visibility="collapsed")

    st.markdown("---")
    st.caption("📌 Apenas fins educacionais · Preços em R$")


# ─────────────────────────────────────────────
# Campo de busca principal
# ─────────────────────────────────────────────
search_col, btn_col = st.columns([5, 1])
with search_col:
    query = st.text_input("", placeholder="🔍 Digite o produto que deseja buscar… ex: iPhone 15, Air Fryer, Harry Potter",
                          label_visibility="collapsed")
with btn_col:
    buscar = st.button("🔍 Buscar", use_container_width=True)

# Histórico de buscas na sessão
if "historico" not in st.session_state:
    st.session_state.historico = []


# ─────────────────────────────────────────────
# Busca paralela em todas as fontes
# ─────────────────────────────────────────────
@st.cache_data(ttl=600, show_spinner=False)
def run_search(query: str, sources: tuple, limit: int) -> pd.DataFrame:
    """Executa buscas em paralelo em todas as fontes selecionadas."""
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as executor:
        futures = {
            executor.submit(SOURCES[src], query, limit): src
            for src in sources
        }
        for future in concurrent.futures.as_completed(futures):
            try:
                df = future.result()
                if not df.empty:
                    results.append(df)
            except Exception as e:
                print(f"Erro em {futures[future]}: {e}")
    return merge_results(results)


if buscar and query.strip():
    if query not in st.session_state.historico:
        st.session_state.historico.insert(0, query)
        st.session_state.historico = st.session_state.historico[:10]

    if not selected_sources:
        st.warning("⚠️ Selecione ao menos uma fonte na sidebar.")
        st.stop()

    with st.spinner(f"🔄 Buscando **{query}** em {len(selected_sources)} fonte(s)…"):
        df_raw = run_search(query, tuple(selected_sources), limit)

    if df_raw.empty:
        st.warning("😕 Nenhum resultado encontrado. Tente outro termo.")
        st.stop()

    # Remove produtos com preço zero ou nulo
    df_raw = df_raw[df_raw["price"] > 0].reset_index(drop=True)

    # Filtros e ordenação
    df = filter_results(df_raw, condition=condition,
                        min_price=min_price if min_price > 0 else None,
                        max_price=max_price if max_price < 10000 else None)

    sort_map = {"Menor preço": ("price", True), "Maior preço": ("price", False), "Título A-Z": ("title", True)}
    sf, asc = sort_map[sort_by]
    df = sort_results(df, sf, asc)

    # ── Métricas ──
    total      = len(df)
    min_p      = df["price"].min() if total else 0
    max_p      = df["price"].max() if total else 0
    avg_p      = df["price"].mean() if total else 0
    n_sources  = df["source"].nunique() if total else 0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("🛍️ Resultados",    total)
    c2.metric("💰 Menor preço",   f"R$ {min_p:.2f}")
    c3.metric("📈 Maior preço",   f"R$ {max_p:.2f}")
    c4.metric("📊 Preço médio",   f"R$ {avg_p:.2f}")
    c5.metric("🏪 Fontes",        n_sources)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Tabs ──
    tab1, tab2, tab3 = st.tabs(["🛍️ Resultados", "📊 Gráficos", "🏆 Top 10"])

    # ── TAB 1: Cards ──
    with tab1:
        exp1, exp2 = st.columns([4, 1])
        with exp2:
            st.download_button("📥 Exportar CSV", data=df_to_csv(df),
                               file_name=f"comparador_{query.replace(' ','_')}.csv",
                               mime="text/csv")

        COLS = 4
        rows = [df.iloc[i: i + COLS] for i in range(0, len(df), COLS)]
        for row in rows:
            cards_html = ""
            for _, item in row.iterrows():
                cards_html += f'<div style="flex:1;min-width:0;padding:8px;">{build_product_card(item.to_dict())}</div>'
            empty = COLS - len(row)
            for _ in range(empty):
                cards_html += '<div style="flex:1;min-width:0;padding:8px;"></div>'
            components.html(f"""<!DOCTYPE html><html><head>
            <style>body{{margin:0;padding:0;background:transparent;font-family:sans-serif;}}*{{box-sizing:border-box;}}</style>
            </head><body><div style="display:flex;gap:0;width:100%;">{cards_html}</div></body></html>""",
            height=450, scrolling=False)

    # ── TAB 2: Gráficos ──
    with tab2:
        st.markdown('<div class="section-title">📊 Preços por Fonte</div>', unsafe_allow_html=True)

        source_stats = df.groupby("source")["price"].agg(["min", "mean", "max"]).reset_index()
        max_val = source_stats["max"].max() if not source_stats.empty else 1

        bars = ""
        for i, r in source_stats.iterrows():
            color = SOURCE_COLORS.get(r["source"], "#667eea")
            icon  = SOURCE_ICONS.get(r["source"], "")
            bw_min  = int((r["min"]  / max_val) * 380)
            bw_mean = int((r["mean"] / max_val) * 380)
            bw_max  = int((r["max"]  / max_val) * 380)
            y = 40 + i * 80
            bars += f"""
            <text x="5" y="{y+12}" font-size="12" font-weight="700" fill="#1a1a2e">{r['source']}</text>
            <rect x="150" y="{y}" width="{bw_max}" height="14" fill="{color}" opacity="0.25" rx="4"/>
            <rect x="150" y="{y+16}" width="{bw_mean}" height="14" fill="{color}" opacity="0.6" rx="4"/>
            <rect x="150" y="{y+32}" width="{bw_min}" height="14" fill="{color}" opacity="1.0" rx="4"/>
            <text x="{155+bw_max}" y="{y+12}" font-size="9" fill="#555">max R${r['max']:.0f}</text>
            <text x="{155+bw_mean}" y="{y+28}" font-size="9" fill="#555">med R${r['mean']:.0f}</text>
            <text x="{155+bw_min}" y="{y+44}" font-size="9" fill="#555">min R${r['min']:.0f}</text>
            """

        h = 60 + len(source_stats) * 80
        svg_code = f"""<svg viewBox="0 0 580 {h}" xmlns="http://www.w3.org/2000/svg"
             style="width:100%;max-width:700px;display:block;margin:0 auto;">
          <text x="290" y="22" text-anchor="middle" font-size="14"
                font-weight="800" fill="#1a1a2e">Comparativo de Precos por Fonte</text>
          {bars}
        </svg>"""

        components.html(f"""<!DOCTYPE html><html><head>
        <style>body{{margin:0;padding:0;background:transparent;}}</style>
        </head><body>{svg_code}</body></html>""", height=h+20, scrolling=False)

    # ── TAB 3: Ranking ──
    with tab3:
        st.markdown('<div class="section-title">🏆 Top 10 Menores Preços</div>', unsafe_allow_html=True)
        top10 = df[df["price"] > 0].nsmallest(10, "price").reset_index(drop=True)
        medal = {0:"🥇", 1:"🥈", 2:"🥉"}

        for i, row in top10.iterrows():
            icon  = medal.get(i, f"#{i+1}")
            color = SOURCE_COLORS.get(row["source"], "#667eea")
            src_icon = SOURCE_ICONS.get(row["source"], "🛍️")
            c_rank, c_img, c_info = st.columns([0.5, 1, 6])
            with c_rank:
                st.markdown(f'<div style="font-size:26px;text-align:center;padding-top:16px;">{icon}</div>',
                            unsafe_allow_html=True)
            with c_img:
                if row.get("image_url"):
                    st.image(row["image_url"], width=60)
            with c_info:
                free = "✅ Frete grátis" if row.get("free_shipping") else ""
                st.markdown(f"""
                <div style="padding:8px 0;">
                    <span style="background:{color};color:#222;padding:2px 8px;border-radius:12px;
                          font-size:11px;font-weight:700;">{src_icon} {row['source']}</span>
                    <p style="margin:4px 0 0;font-weight:800;font-size:14px;color:#1a1a2e;">{row['title']}</p>
                    <p style="margin:2px 0;">
                        <span style="font-size:20px;font-weight:900;color:#27ae60;">{row['price_fmt']}</span>
                        &nbsp;
                        <span style="font-size:12px;color:#777;">🏪 {row['seller']}</span>
                        &nbsp;
                        <span style="font-size:12px;color:#27ae60;">{free}</span>
                        &nbsp;
                        <a href="{row['url']}" target="_blank"
                           style="font-size:12px;color:#667eea;font-weight:700;">Ver oferta →</a>
                    </p>
                </div>
                """, unsafe_allow_html=True)
            st.divider()

        st.download_button("📥 Exportar Top 10 CSV", data=df_to_csv(top10),
                           file_name=f"top10_{query.replace(' ','_')}.csv", mime="text/csv")

elif not query and buscar:
    st.warning("⚠️ Digite um produto para buscar.")

# ─────────────────────────────────────────────
# Histórico de buscas
# ─────────────────────────────────────────────
if st.session_state.historico:
    st.markdown("---")
    st.markdown('<div class="section-title">🕘 Buscas recentes</div>', unsafe_allow_html=True)
    cols = st.columns(len(st.session_state.historico))
    for col, term in zip(cols, st.session_state.historico):
        with col:
            if st.button(f"🔍 {term}", use_container_width=True):
                st.session_state["_query"] = term

# ─────────────────────────────────────────────
# Rodapé
# ─────────────────────────────────────────────
st.divider()
st.markdown("""
<div style="text-align:center;color:#95a5a6;font-size:12px;padding:8px 0;">
    🛒 <b>Comparador de Preços BR</b> · Dados coletados em tempo real ·
    Projeto educacional — sem fins comerciais · Licença MIT
</div>
""", unsafe_allow_html=True)