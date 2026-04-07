# 🛒 Comparador de Preços BR

Aplicativo web em **Streamlit** que busca e compara preços de qualquer produto
em tempo real nas principais plataformas do Brasil.

---

## 🏪 Fontes de dados

| Fonte | Método | Tipo de produto |
|---|---|---|
| **Mercado Livre** | API oficial | Novos e usados |
| **Estante Virtual** | Scraping | Livros e sebos |
| **Enjoei** | Scraping | Usados e brechó |
| **OLX** | Scraping | Anúncios gerais |
| **Elo7** | Scraping | Artesanato e personalizados |
| **Buscapé** | Scraping | Varejistas (novos) |
| **Zoom** | Scraping | Varejistas (novos) |

---

## 🗂️ Estrutura do Projeto

```
comparador-precos-br/
├── app.py                    # App principal Streamlit
├── sources/
│   ├── mercadolivre.py       # API Mercado Livre
│   ├── estante.py            # Scraping Estante Virtual
│   ├── enjoei.py             # Scraping Enjoei
│   ├── olx.py                # Scraping OLX
│   ├── elo7.py               # Scraping Elo7
│   ├── buscape.py            # Scraping Buscapé
│   └── zoom.py               # Scraping Zoom
├── utils.py                  # Funções auxiliares e cards
├── requirements.txt
└── README.md
```

---

## 🚀 Instalação e Execução

### 1. Clone o repositório

```bash
git clone https://github.com/flaviocaos/comparador-precos-br.git
cd comparador-precos-br
```

### 2. Crie um ambiente virtual

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Execute o app

```bash
streamlit run app.py
```

Acesse em `http://localhost:8501`

---

## ✨ Funcionalidades

| Funcionalidade | Descrição |
|---|---|
| 🔍 Busca unificada | Um campo busca em todas as fontes simultaneamente |
| ⚡ Busca paralela | Todas as fontes são consultadas ao mesmo tempo |
| 🏪 Filtro por fonte | Ative/desative cada fonte individualmente |
| 📦 Filtro por condição | Novo, Usado ou Todos |
| 💰 Faixa de preço | Filtre por preço mínimo e máximo em R$ |
| ↕️ Ordenação | Menor preço, maior preço ou título |
| 🃏 Cards visuais | Grade de 4 colunas com foto, preço e link |
| 📊 Gráficos | Comparativo de preços mínimo/médio/máximo por fonte |
| 🏆 Ranking | Top 10 menores preços com medalhas |
| 📥 Exportar CSV | Exporta resultados e Top 10 em CSV |
| 🕘 Histórico | Últimas 10 buscas da sessão |
| ⚡ Cache | Resultados cacheados por 10 minutos |

---

## 🌐 Deploy no Streamlit Cloud

1. Suba o projeto no GitHub
2. Acesse [share.streamlit.io](https://share.streamlit.io)
3. Conecte o repositório `comparador-precos-br`
4. Main file: `app.py`
5. Clique **Deploy**

---

## ⚖️ Licença

MIT License — uso livre, inclusive comercial, com atribuição.

---

## 📌 Observações

- Scraping apenas em sites públicos e para fins educacionais
- Alguns sites podem bloquear requisições — o app trata erros silenciosamente
- Para uso em produção, considere proxies rotativos e respeite os `robots.txt`