"""
Feuille de style CSS centralisée — Projet #22 ENSET Mohammedia.

Conçue pour une excellente **visibilité** (contrastes élevés, hiérarchie
typographique nette, chiffres alignés, thème clair forcé pour les contrôles)
et une **fluidité** visuelle maximale (transitions douces GPU, barre d'onglets
collante, zéro saut de mise en page, adaptation mobile/tablette).
"""

CSS_APPLICATION = """
<style>
    /* Défilement fluide et lisibilité de base */
    html {
        scroll-behavior: smooth;
    }
    .stApp {
        background: linear-gradient(180deg, #e7f1fc 0%, #f4f7fb 260px, #f7f9fc 100%);
        color: #0f172a;
        font-feature-settings: "cv02", "cv03", "cv04", "cv11";
    }
    .block-container {
        padding-top: 1.15rem !important;
        padding-bottom: 2.75rem !important;
        max-width: 1320px !important;
    }

    /* Animation d'apparition discrète et fluide (GPU uniquement) */
    @keyframes fadeSlideIn {
        from {
            opacity: 0;
            transform: translateY(6px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    /* Contraste garanti pour les labels natifs Streamlit */
    label,
    .stMarkdown p,
    .stRadio label,
    .stSelectbox label,
    .stNumberInput label,
    .stTextInput label,
    [data-testid="stCaptionContainer"] {
        color: #1e293b !important;
    }
    [data-testid="stCaptionContainer"] p {
        color: #475569 !important;
        font-size: 0.82rem !important;
    }
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #d5e0ec;
        border-radius: 14px;
        padding: 0.85rem 1rem !important;
        box-shadow: 0 3px 10px rgba(15, 53, 87, 0.045);
        transition: transform 0.16s ease, box-shadow 0.16s ease;
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(15, 53, 87, 0.09);
    }
    [data-testid="stMetricLabel"] p {
        font-size: 0.78rem !important;
        font-weight: 700 !important;
        color: #334155 !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.6rem !important;
        font-weight: 800 !important;
        color: #0b2540 !important;
        font-variant-numeric: tabular-nums;
    }

    /* Boutons nets et réactifs */
    .stButton > button,
    .stDownloadButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        border: 1px solid #cbd5e1 !important;
        transition: transform 0.14s ease, box-shadow 0.14s ease, background-color 0.14s ease !important;
    }
    .stButton > button:hover,
    .stDownloadButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 14px rgba(15, 53, 87, 0.12) !important;
    }
    .stDownloadButton > button[kind="primary"] {
        background: linear-gradient(135deg, #164069 0%, #0284c7 100%) !important;
        border-color: #164069 !important;
        color: #ffffff !important;
    }
    button:focus-visible,
    input:focus-visible {
        outline: 2px solid #0284c7 !important;
        outline-offset: 2px !important;
    }

    /* Tableaux plus lisibles et aérés */
    [data-testid="stDataFrame"] {
        border: 1px solid #d5e0ec;
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 3px 10px rgba(15, 53, 87, 0.04);
        background: #ffffff;
    }

    /* Graphiques Altair encadrés proprement */
    [data-testid="stVegaLiteChart"],
    [data-testid="stArrowVegaLiteChart"] {
        background: #ffffff;
        border: 1px solid #dde6f0;
        border-radius: 14px;
        padding: 0.75rem 0.9rem 0.45rem 0.9rem;
        box-shadow: 0 3px 12px rgba(15, 53, 87, 0.04);
    }

    /* Expanders épurés */
    [data-testid="stExpander"] {
        background: #ffffff;
        border: 1px solid #d5e0ec !important;
        border-radius: 12px !important;
        box-shadow: 0 2px 8px rgba(15, 53, 87, 0.03);
    }
    [data-testid="stExpander"] summary {
        font-weight: 700 !important;
        color: #0f3557 !important;
    }

    /* Barre latérale */
    section[data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #d5e0ec;
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.1rem !important;
    }
    .sidebar-brand {
        background: linear-gradient(135deg, #0b2944 0%, #1f4e79 68%, #0284c7 100%);
        color: #ffffff;
        padding: 1rem 1.08rem;
        border-radius: 14px;
        margin-bottom: 1rem;
        box-shadow: 0 8px 20px rgba(11, 41, 68, 0.18);
    }
    .sidebar-brand-title {
        font-size: 1.02rem;
        font-weight: 800;
        letter-spacing: 0.01em;
        margin: 0;
        color: #ffffff !important;
    }
    .sidebar-brand-sub {
        font-size: 0.76rem;
        color: rgba(240, 249, 255, 0.92) !important;
        margin: 0.25rem 0 0 0;
    }
    .sidebar-divider {
        height: 1px;
        background: #e2e8f0;
        margin: 0.85rem 0;
    }

    /* Bannière Hero */
    .hero-card {
        position: relative;
        overflow: hidden;
        background: linear-gradient(128deg, #09223a 0%, #1a4974 54%, #0284c7 100%);
        color: #ffffff;
        border-radius: 20px;
        padding: 1.6rem 2rem;
        margin-bottom: 1.15rem;
        box-shadow: 0 14px 36px rgba(9, 34, 58, 0.2);
        animation: fadeSlideIn 0.24s ease-out;
    }
    .hero-card::after {
        content: "";
        position: absolute;
        top: -70px;
        right: -50px;
        width: 290px;
        height: 290px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(255, 255, 255, 0.18) 0%, rgba(255, 255, 255, 0) 70%);
        pointer-events: none;
    }
    .hero-eyebrow {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.28);
        color: #e0f2fe !important;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        padding: 0.24rem 0.74rem;
        border-radius: 999px;
        margin-bottom: 0.65rem;
    }
    .hero-title {
        font-size: 1.92rem;
        font-weight: 800;
        line-height: 1.18;
        margin: 0 0 0.45rem 0;
        color: #ffffff !important;
        letter-spacing: -0.01em;
    }
    .hero-subtitle {
        font-size: 0.96rem;
        line-height: 1.52;
        color: rgba(248, 250, 252, 0.95) !important;
        max-width: 860px;
        margin: 0 0 1rem 0;
    }
    .hero-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .hero-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: rgba(255, 255, 255, 0.15);
        border: 1px solid rgba(255, 255, 255, 0.28);
        color: #ffffff !important;
        padding: 0.3rem 0.78rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .hero-pill-offline {
        background: rgba(16, 185, 129, 0.32);
        border-color: rgba(167, 243, 208, 0.65);
        color: #ecfdf5 !important;
    }
    .hero-pill-api {
        background: rgba(167, 139, 250, 0.32);
        border-color: rgba(221, 214, 254, 0.72);
        color: #f5f3ff !important;
    }

    /* Onglets collants, nets et très lisibles */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.38rem;
        background: rgba(255, 255, 255, 0.96);
        backdrop-filter: blur(8px);
        padding: 0.4rem;
        border-radius: 14px;
        border: 1px solid #d5e0ec;
        box-shadow: 0 4px 14px rgba(15, 53, 87, 0.06);
        margin-bottom: 1.2rem;
        flex-wrap: wrap;
    }
    .stTabs [data-baseweb="tab"] {
        height: 2.6rem;
        padding: 0 1.05rem;
        border-radius: 10px;
        font-weight: 700;
        font-size: 0.88rem;
        color: #1e293b;
        background: transparent;
        transition: background-color 0.16s ease, color 0.16s ease, transform 0.12s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background: #e8f1fb;
        color: #0b2944;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #164069 0%, #1f4e79 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(22, 64, 105, 0.24);
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none !important;
    }
    .stTabs [data-baseweb="tab-panel"] {
        animation: fadeSlideIn 0.2s ease-out;
    }

    /* Cartes KPI principales */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.95rem;
        margin-bottom: 1.1rem;
    }
    .kpi-card {
        background: #ffffff;
        border: 1px solid #d5e0ec;
        border-top: 4px solid #1f4e79;
        border-radius: 14px;
        padding: 1.05rem 1.15rem;
        box-shadow: 0 4px 14px rgba(15, 53, 87, 0.05);
        transition: transform 0.16s ease, box-shadow 0.16s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 24px rgba(15, 53, 87, 0.1);
    }
    .kpi-label {
        font-size: 0.76rem;
        font-weight: 800;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.6rem;
        font-weight: 800;
        color: #0b2540;
        font-variant-numeric: tabular-nums;
        line-height: 1.18;
    }
    .kpi-sub {
        font-size: 0.81rem;
        color: #334155;
        margin-top: 0.34rem;
    }

    /* Bandeau profil climatique compact */
    .climate-grid {
        display: grid;
        grid-template-columns: repeat(6, minmax(0, 1fr));
        gap: 0.7rem;
        margin: 0.45rem 0 1.2rem 0;
    }
    .climate-chip {
        background: #ffffff;
        border: 1px solid #d5e0ec;
        border-radius: 12px;
        padding: 0.75rem 0.88rem;
        box-shadow: 0 2px 8px rgba(15, 53, 87, 0.035);
        transition: border-color 0.15s ease, transform 0.15s ease;
    }
    .climate-chip:hover {
        border-color: #93c5fd;
        transform: translateY(-1px);
    }
    .climate-chip-label {
        font-size: 0.7rem;
        font-weight: 800;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .climate-chip-value {
        font-size: 1.14rem;
        font-weight: 800;
        color: #0b2540;
        font-variant-numeric: tabular-nums;
        margin-top: 0.2rem;
    }
    .climate-chip-sub {
        font-size: 0.74rem;
        color: #334155;
        margin-top: 0.14rem;
    }

    /* Cartes de prévision du lendemain */
    .forecast-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 1rem;
        margin: 0.55rem 0 1.25rem 0;
    }
    .forecast-card {
        background: #ffffff;
        border: 1px solid #d5e0ec;
        border-left: 5px solid #1f4e79;
        border-radius: 14px;
        padding: 1.2rem 1.3rem;
        box-shadow: 0 5px 16px rgba(15, 53, 87, 0.055);
        transition: transform 0.16s ease, box-shadow 0.16s ease;
    }
    .forecast-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 26px rgba(15, 53, 87, 0.1);
    }
    .forecast-badge {
        display: inline-block;
        font-size: 0.7rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        padding: 0.22rem 0.62rem;
        border-radius: 999px;
        margin-bottom: 0.52rem;
    }
    .badge-local-p {
        background: #ffedd5;
        color: #9a3412;
        border: 1px solid #fed7aa;
    }
    .badge-local-mm {
        background: #d1fae5;
        color: #065f46;
        border: 1px solid #a7f3d0;
    }
    .badge-api {
        background: #ede9fe;
        color: #5b21b6;
        border: 1px solid #ddd6fe;
    }
    .forecast-title {
        font-size: 0.94rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 0.35rem;
    }
    .forecast-temp-row {
        display: flex;
        align-items: baseline;
        flex-wrap: wrap;
        gap: 0.58rem;
    }
    .forecast-temp {
        font-size: 2.15rem;
        font-weight: 800;
        color: #0b2540;
        font-variant-numeric: tabular-nums;
        line-height: 1.15;
    }
    .forecast-delta {
        font-size: 0.77rem;
        font-weight: 700;
        padding: 0.16rem 0.56rem;
        border-radius: 999px;
        font-variant-numeric: tabular-nums;
    }
    .delta-up {
        background: #fee2e2;
        color: #991b1b;
    }
    .delta-down {
        background: #e0f2fe;
        color: #075985;
    }
    .delta-flat {
        background: #f1f5f9;
        color: #334155;
    }
    .forecast-note {
        font-size: 0.82rem;
        color: #334155;
        margin-top: 0.48rem;
        line-height: 1.44;
    }
    .forecast-alert-tag {
        display: inline-block;
        margin-top: 0.55rem;
        background: #fef2f2;
        color: #991b1b;
        border: 1px solid #fecaca;
        font-size: 0.76rem;
        font-weight: 700;
        padding: 0.18rem 0.56rem;
        border-radius: 6px;
    }

    /* En-tête de section */
    .section-heading {
        font-size: 1.18rem;
        font-weight: 800;
        color: #0b2944;
        margin: 1.25rem 0 0.22rem 0;
        padding-bottom: 0.34rem;
        border-bottom: 2px solid #cbd5e1;
        letter-spacing: -0.005em;
    }
    .section-caption {
        font-size: 0.86rem;
        color: #475569;
        margin: 0.24rem 0 0.88rem 0;
        line-height: 1.45;
    }

    /* Bandeau résultat MAE / meilleure méthode */
    .winner-banner {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        background: linear-gradient(90deg, #ecfdf5 0%, #eff6ff 100%);
        border: 1px solid #86efac;
        border-left: 5px solid #059669;
        border-radius: 12px;
        padding: 0.9rem 1.2rem;
        margin: 0.7rem 0 1rem 0;
    }
    .winner-banner-text {
        font-size: 0.95rem;
        color: #064e3b;
        font-weight: 600;
    }
    .winner-pill {
        background: #047857;
        color: #ffffff;
        font-size: 0.76rem;
        font-weight: 700;
        padding: 0.28rem 0.76rem;
        border-radius: 999px;
    }

    /* Bandeau info / scientifique */
    .info-banner {
        background: #eff6ff;
        border: 1px solid #93c5fd;
        border-left: 5px solid #0284c7;
        border-radius: 10px;
        padding: 0.84rem 1.08rem;
        font-size: 0.88rem;
        color: #102a43;
        margin: 0.75rem 0 1rem 0;
        line-height: 1.5;
    }

    /* Cartes d'alerte */
    .alert-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 5px solid #d97706;
        border-radius: 12px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.7rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }
    .alert-card-high {
        border-left-color: #dc2626;
        background: #fff9f9;
    }
    .alert-card-header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.48rem;
        margin-bottom: 0.34rem;
    }
    .alert-badge {
        font-size: 0.69rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        padding: 0.18rem 0.56rem;
        border-radius: 999px;
        text-transform: uppercase;
    }
    .alert-badge-high {
        background: #fee2e2;
        color: #991b1b;
    }
    .alert-badge-mod {
        background: #fef3c7;
        color: #92400e;
    }
    .alert-source-pill {
        background: #eef2f7;
        color: #1e293b;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 0.16rem 0.54rem;
        border-radius: 999px;
    }
    .alert-title {
        font-size: 0.94rem;
        font-weight: 700;
        color: #0b2540;
    }
    .alert-body {
        font-size: 0.86rem;
        color: #1e293b;
        line-height: 1.46;
    }

    /* Schéma pipeline architecture */
    .pipeline-row {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.75rem;
        margin: 0.8rem 0 1.25rem 0;
    }
    .pipeline-step {
        background: #ffffff;
        border: 1px solid #d5e0ec;
        border-top: 4px solid #1f4e79;
        border-radius: 12px;
        padding: 0.92rem 1rem;
        box-shadow: 0 3px 10px rgba(15, 53, 87, 0.04);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .pipeline-step:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 18px rgba(15, 53, 87, 0.08);
    }
    .pipeline-num {
        font-size: 0.7rem;
        font-weight: 800;
        color: #0284c7;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .pipeline-title {
        font-size: 0.94rem;
        font-weight: 700;
        color: #0b2540;
        margin: 0.22rem 0;
    }
    .pipeline-file {
        display: inline-block;
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.74rem;
        background: #eff6ff;
        color: #164069;
        border: 1px solid #dbeafe;
        padding: 0.12rem 0.45rem;
        border-radius: 5px;
        margin-bottom: 0.32rem;
    }
    .pipeline-desc {
        font-size: 0.81rem;
        color: #334155;
        line-height: 1.42;
    }

    /* Cartes formules */
    .formula-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.9rem;
        margin: 0.7rem 0 1rem 0;
    }
    .formula-card {
        background: #ffffff;
        border: 1px solid #d5e0ec;
        border-radius: 12px;
        padding: 1.05rem 1.15rem;
        box-shadow: 0 3px 10px rgba(15, 53, 87, 0.035);
    }
    .formula-card-title {
        font-size: 0.92rem;
        font-weight: 800;
        color: #0b2944;
        margin-bottom: 0.48rem;
    }
    .formula-card p {
        font-size: 0.84rem;
        color: #1e293b;
        margin: 0.3rem 0 0 0;
        line-height: 1.48;
    }
    .formula-code {
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.8rem;
        background: #f1f5f9;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        padding: 0.38rem 0.62rem;
        color: #0b2944;
        margin: 0.32rem 0;
        display: block;
    }

    /* Pied de page */
    .app-footer {
        margin-top: 2.3rem;
        padding: 1.05rem 1.25rem;
        border-top: 1px solid #cbd5e1;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 0.5rem;
        font-size: 0.81rem;
        color: #475569;
    }

    @media (max-width: 1120px) {
        .climate-grid {
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }
        .pipeline-row {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    @media (max-width: 900px) {
        .kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .forecast-grid,
        .formula-grid,
        .pipeline-row {
            grid-template-columns: 1fr;
        }
        .climate-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .hero-title {
            font-size: 1.48rem;
        }
    }
</style>
"""
