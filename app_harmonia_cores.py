import hmac
import io
import json
import math
import re
from typing import Dict, List, Optional, Tuple

import streamlit as st

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        Flowable,
        KeepTogether,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

# =============================================================================
# CONFIGURAÇÃO DA PÁGINA (MOBILE-FIRST)
# =============================================================================
st.set_page_config(
    page_title="Harmonia Cromática, Feng Shui & Sanzo Wada",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def clean_html(html_str: str) -> str:
    """Remove indentação e linhas vazias para impedir que o Markdown converta HTML em bloco de código."""
    return "\n".join(line.strip() for line in html_str.splitlines() if line.strip())


# =============================================================================
# CSS RESPONSIVO (CELULAR + DESKTOP)
# =============================================================================
st.markdown(
    clean_html(
        """
        <style>
          .block-container {
            padding-top: 1.1rem;
            padding-bottom: 2.5rem;
            padding-left: 1rem;
            padding-right: 1rem;
            max-width: 1180px;
          }
          [data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
          }
          .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            overflow-x: auto;
            flex-wrap: nowrap;
            scrollbar-width: none;
            padding-bottom: 4px;
          }
          .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {
            display: none;
          }
          .stTabs [data-baseweb="tab"] {
            white-space: nowrap;
            padding: 8px 14px;
            border-radius: 10px;
            font-size: 0.92rem;
          }
          .stButton > button, .stDownloadButton > button {
            min-height: 44px;
            border-radius: 10px;
            font-weight: 600;
          }
          .palette-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(152px, 1fr));
            gap: 10px;
            margin: 0.6rem 0 1rem 0;
          }
          .swatch-card {
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid rgba(128, 128, 128, 0.22);
            background: rgba(128, 128, 128, 0.04);
            display: flex;
            flex-direction: column;
          }
          .swatch-top {
            padding: 12px 10px;
            min-height: 98px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
          }
          .swatch-meta {
            padding: 8px 10px;
            font-size: 11.5px;
            line-height: 1.42;
          }
          .val-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 10px;
            margin: 0.5rem 0 1rem 0;
          }
          .val-card {
            border-radius: 12px;
            padding: 12px 13px;
            border: 1px solid rgba(128, 128, 128, 0.24);
            background: rgba(128, 128, 128, 0.05);
            display: flex;
            flex-direction: column;
            gap: 4px;
          }
          .val-head {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
          }
          .val-title {
            font-size: 12.5px;
            font-weight: 700;
            opacity: 0.85;
          }
          .val-badge {
            font-size: 11px;
            font-weight: 700;
            padding: 2px 9px;
            border-radius: 999px;
            letter-spacing: 0.2px;
          }
          .val-value {
            font-size: 1.42rem;
            font-weight: 800;
            line-height: 1.2;
            margin-top: 2px;
          }
          .val-range {
            font-size: 12px;
            font-weight: 700;
            opacity: 0.92;
          }
          .val-desc {
            font-size: 11.8px;
            line-height: 1.42;
            opacity: 0.88;
          }
          .missing-box {
            border-radius: 12px;
            padding: 13px 15px;
            margin: 0.65rem 0 0.95rem 0;
            border: 1px solid rgba(217, 119, 6, 0.42);
            border-left: 5px solid #D97706;
            background: rgba(217, 119, 6, 0.10);
          }
          .missing-title {
            font-size: 13.5px;
            font-weight: 700;
            margin-bottom: 4px;
          }
          .missing-sub {
            font-size: 12.2px;
            opacity: 0.9;
            margin-bottom: 8px;
            line-height: 1.4;
          }
          .missing-list {
            margin: 0 0 8px 0;
            padding-left: 18px;
            font-size: 12.3px;
            line-height: 1.48;
          }
          .missing-meta {
            font-size: 11.5px;
            opacity: 0.85;
            line-height: 1.4;
          }
          .login-header {
            text-align: center;
            padding: 0.6rem 0 1rem 0;
          }
          .login-header h2 {
            margin-bottom: 0.25rem;
          }
          .login-header p {
            opacity: 0.78;
            font-size: 0.92rem;
            margin: 0;
          }
          @media (max-width: 780px) {
            .val-grid {
              grid-template-columns: 1fr;
            }
          }
          @media (max-width: 640px) {
            h1 { font-size: 1.45rem !important; }
            h2 { font-size: 1.22rem !important; }
            h3 { font-size: 1.08rem !important; }
            .palette-grid {
              grid-template-columns: repeat(2, minmax(0, 1fr));
              gap: 8px;
            }
            .swatch-top {
              min-height: 86px;
              padding: 10px 8px;
            }
            .swatch-meta {
              font-size: 11px;
              padding: 7px 8px;
            }
          }
        </style>
        """
    ),
    unsafe_allow_html=True,
)


# =============================================================================
# AUTENTICAÇÃO VIA st.secrets
# =============================================================================
def get_configured_password() -> Optional[str]:
    """
    Busca a senha nos secrets do Streamlit.
    Reconhece chaves comuns: app_password, password, APP_PASSWORD, senha
    (na raiz ou dentro de uma seção [auth]).
    """
    candidate_keys = ("app_password", "password", "APP_PASSWORD", "senha", "SENHA")
    try:
        for key in candidate_keys:
            if key in st.secrets and st.secrets[key]:
                return str(st.secrets[key])
        if "auth" in st.secrets:
            auth_section = st.secrets["auth"]
            for key in candidate_keys:
                if key in auth_section and auth_section[key]:
                    return str(auth_section[key])
    except Exception:
        return None
    return None


def require_login() -> bool:
    """Exibe tela de login otimizada para celular até a senha ser validada."""
    if st.session_state.get("autenticado", False):
        return True

    secret_pwd = get_configured_password()

    _, center_col, _ = st.columns([0.5, 2.2, 0.5])
    with center_col:
        st.markdown(
            clean_html(
                """
                <div class="login-header">
                  <div style="font-size:2.4rem;">🎨</div>
                  <h2>Harmonia Cromática &amp; Feng Shui</h2>
                  <p>Acesso restrito — informe a senha configurada no Streamlit Secrets</p>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        if not secret_pwd:
            st.error(
                "Nenhuma senha foi encontrada em `st.secrets`.\n\n"
                "No painel do Streamlit Cloud (**Settings → Secrets**), adicione por exemplo:\n"
                '```toml\napp_password = "sua_senha_aqui"\n```'
            )
            return False

        with st.form("login_form", clear_on_submit=False):
            typed_pwd = st.text_input(
                "Senha de acesso",
                type="password",
                placeholder="Digite sua senha...",
            )
            submitted = st.form_submit_button("🔓 Entrar", use_container_width=True)

            if submitted:
                if hmac.compare_digest(typed_pwd.strip(), secret_pwd.strip()):
                    st.session_state["autenticado"] = True
                    st.rerun()
                else:
                    st.error("Senha incorreta. Tente novamente.")

    return False


if not require_login():
    st.stop()


# =============================================================================
# 1. MOTOR MATEMÁTICO DE CORES (sRGB, Linear RGB, XYZ, CIELAB, OKLCH, CIEDE2000)
# =============================================================================

PHI_ANGLE = 360.0 / (1.618033988749895 ** 2)  # Ângulo Áureo (~137.507764°)


def clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, val))


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    r, g, b = (int(clamp(round(c), 0, 255)) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def srgb_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1.0 / 2.4)) - 0.055


def rgb_to_cmyk(rgb: Tuple[int, int, int]) -> Tuple[int, int, int, int]:
    """Conversão matemática direta (aproximação sem perfil ICC específico)."""
    r, g, b = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0
    k = 1.0 - max(r, g, b)
    if k >= 0.9999:
        return 0, 0, 0, 100
    c = (1.0 - r - k) / (1.0 - k)
    m = (1.0 - g - k) / (1.0 - k)
    y = (1.0 - b - k) / (1.0 - k)
    return round(c * 100), round(m * 100), round(y * 100), round(k * 100)


def relative_luminance(rgb: Tuple[int, int, int]) -> float:
    """Luminância relativa (Y no espaço XYZ D65), entre 0.0 e 1.0."""
    r = srgb_to_linear(rgb[0] / 255.0)
    g = srgb_to_linear(rgb[1] / 255.0)
    b = srgb_to_linear(rgb[2] / 255.0)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def lrv_percent(rgb: Tuple[int, int, int]) -> float:
    """Light Reflectance Value (LRV %) usado em arquitetura e fachadas."""
    return relative_luminance(rgb) * 100.0


def wcag_contrast(rgb1: Tuple[int, int, int], rgb2: Tuple[int, int, int]) -> float:
    l1 = relative_luminance(rgb1)
    l2 = relative_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def max_palette_wcag(hex_colors: List[str]) -> float:
    if len(hex_colors) < 2:
        return 1.0
    rgbs = [hex_to_rgb(h) for h in hex_colors]
    return max(
        wcag_contrast(a, b)
        for i, a in enumerate(rgbs)
        for b in rgbs[i + 1 :]
    )


def ideal_text_color(bg_hex: str) -> str:
    rgb = hex_to_rgb(bg_hex)
    return "#111111" if relative_luminance(rgb) > 0.34 else "#F7F7F7"


# --- Espaço Perceptual OKLab / OKLCH (Björn Ottosson) ---

def rgb_to_oklab(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
    r = srgb_to_linear(rgb[0] / 255.0)
    g = srgb_to_linear(rgb[1] / 255.0)
    b = srgb_to_linear(rgb[2] / 255.0)

    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_ = math.copysign(abs(l) ** (1.0 / 3.0), l)
    m_ = math.copysign(abs(m) ** (1.0 / 3.0), m)
    s_ = math.copysign(abs(s) ** (1.0 / 3.0), s)

    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b_ = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return L, a, b_


def oklab_to_linear_rgb(L: float, a: float, b_: float) -> Tuple[float, float, float]:
    l_ = L + 0.3963377774 * a + 0.2158037573 * b_
    m_ = L - 0.1055613458 * a - 0.0638541728 * b_
    s_ = L - 0.0894841775 * a - 1.2914855480 * b_

    l = l_ ** 3
    m = m_ ** 3
    s = s_ ** 3

    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return r, g, b


def rgb_to_oklch(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
    L, a, b_ = rgb_to_oklab(rgb)
    C = math.hypot(a, b_)
    H = math.degrees(math.atan2(b_, a)) % 360.0
    return L, C, H


def _in_srgb_gamut(r: float, g: float, b: float, eps: float = 1e-4) -> bool:
    return (-eps <= r <= 1.0 + eps) and (-eps <= g <= 1.0 + eps) and (-eps <= b <= 1.0 + eps)


def oklch_to_rgb(L: float, C: float, H: float) -> Tuple[int, int, int]:
    """
    Converte OKLCH para sRGB com Gamut Mapping por bisseção de Croma.
    Preserva Luminosidade (L) e Matiz (H) perceptuais mesmo fora do gamute sRGB.
    """
    L = clamp(L, 0.0, 1.0)
    C = max(0.0, C)
    rad = math.radians(H % 360.0)
    cos_h, sin_h = math.cos(rad), math.sin(rad)

    r, g, b = oklab_to_linear_rgb(L, C * cos_h, C * sin_h)
    if not _in_srgb_gamut(r, g, b):
        lo, hi = 0.0, C
        for _ in range(22):
            mid = 0.5 * (lo + hi)
            rm, gm, bm = oklab_to_linear_rgb(L, mid * cos_h, mid * sin_h)
            if _in_srgb_gamut(rm, gm, bm):
                lo = mid
            else:
                hi = mid
        r, g, b = oklab_to_linear_rgb(L, lo * cos_h, lo * sin_h)

    sr = clamp(linear_to_srgb(clamp(r, 0.0, 1.0)), 0.0, 1.0)
    sg = clamp(linear_to_srgb(clamp(g, 0.0, 1.0)), 0.0, 1.0)
    sb = clamp(linear_to_srgb(clamp(b, 0.0, 1.0)), 0.0, 1.0)
    return round(sr * 255), round(sg * 255), round(sb * 255)


def oklch_to_hex(L: float, C: float, H: float) -> str:
    return rgb_to_hex(oklch_to_rgb(L, C, H))


# --- CIELAB (D65) e Distância Perceptual CIEDE2000 ---

def rgb_to_lab(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
    r = srgb_to_linear(rgb[0] / 255.0)
    g = srgb_to_linear(rgb[1] / 255.0)
    b = srgb_to_linear(rgb[2] / 255.0)

    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = (0.2126729 * r + 0.7151522 * g + 0.0721750 * b) / 1.00000
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t + 16.0 / 116.0)

    fx, fy, fz = f(x), f(y), f(z)
    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    b_ = 200.0 * (fy - fz)
    return L, a, b_


def ciede2000(lab1: Tuple[float, float, float], lab2: Tuple[float, float, float]) -> float:
    """Fórmula completa CIEDE2000 (Sharma, Wu, Dalal, 2005)."""
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2

    C1 = math.hypot(a1, b1)
    C2 = math.hypot(a2, b2)
    C_bar = 0.5 * (C1 + C2)

    C_bar7 = C_bar ** 7
    G = 0.5 * (1.0 - math.sqrt(C_bar7 / (C_bar7 + 25.0 ** 7)))

    a1p = (1.0 + G) * a1
    a2p = (1.0 + G) * a2
    C1p = math.hypot(a1p, b1)
    C2p = math.hypot(a2p, b2)

    h1p = 0.0 if C1p == 0 else math.degrees(math.atan2(b1, a1p)) % 360.0
    h2p = 0.0 if C2p == 0 else math.degrees(math.atan2(b2, a2p)) % 360.0

    dLp = L2 - L1
    dCp = C2p - C1p

    if C1p * C2p == 0.0:
        dhp = 0.0
    elif abs(h2p - h1p) <= 180.0:
        dhp = h2p - h1p
    elif h2p - h1p > 180.0:
        dhp = (h2p - h1p) - 360.0
    else:
        dhp = (h2p - h1p) + 360.0

    dHp = 2.0 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2.0))

    Lp_bar = 0.5 * (L1 + L2)
    Cp_bar = 0.5 * (C1p + C2p)

    if C1p * C2p == 0.0:
        hp_bar = h1p + h2p
    elif abs(h1p - h2p) <= 180.0:
        hp_bar = 0.5 * (h1p + h2p)
    elif (h1p + h2p) < 360.0:
        hp_bar = 0.5 * (h1p + h2p + 360.0)
    else:
        hp_bar = 0.5 * (h1p + h2p - 360.0)

    T = (
        1.0
        - 0.17 * math.cos(math.radians(hp_bar - 30.0))
        + 0.24 * math.cos(math.radians(2.0 * hp_bar))
        + 0.32 * math.cos(math.radians(3.0 * hp_bar + 6.0))
        - 0.20 * math.cos(math.radians(4.0 * hp_bar - 63.0))
    )

    d_theta = 30.0 * math.exp(-(((hp_bar - 275.0) / 25.0) ** 2))
    Cp_bar7 = Cp_bar ** 7
    RC = 2.0 * math.sqrt(Cp_bar7 / (Cp_bar7 + 25.0 ** 7))

    Lp_m50_sq = (Lp_bar - 50.0) ** 2
    SL = 1.0 + (0.015 * Lp_m50_sq) / math.sqrt(20.0 + Lp_m50_sq)
    SC = 1.0 + 0.045 * Cp_bar
    SH = 1.0 + 0.015 * Cp_bar * T
    RT = -math.sin(math.radians(2.0 * d_theta)) * RC

    term_L = dLp / SL
    term_C = dCp / SC
    term_H = dHp / SH

    return math.sqrt(term_L ** 2 + term_C ** 2 + term_H ** 2 + RT * term_C * term_H)


# --- Simulação de Temperatura de Cor (Kelvin) ---

def kelvin_to_rgb_whitepoint(kelvin: int) -> Tuple[float, float, float]:
    """Aproximação de Tanner Helland para ponto branco de corpo negro (2000K-10000K)."""
    temp = kelvin / 100.0
    if temp <= 66:
        r = 255.0
        g = 99.4708025861 * math.log(max(temp, 1.0)) - 161.1195681661
        b = 0.0 if temp <= 19 else 138.5177312231 * math.log(temp - 10.0) - 305.0447927307
    else:
        r = 329.698727446 * ((temp - 60.0) ** -0.1332047592)
        g = 288.1221695283 * ((temp - 60.0) ** -0.0755148492)
        b = 255.0
    return clamp(r / 255.0), clamp(g / 255.0), clamp(b / 255.0)


def apply_lighting_simulation(hex_color: str, kelvin: int, adaptation: float = 0.35) -> str:
    """Simula a aparência da cor sob iluminação Kelvin com adaptação cromática suave."""
    if kelvin == 5500:
        return hex_color
    r, g, b = hex_to_rgb(hex_color)
    wr, wg, wb = kelvin_to_rgb_whitepoint(kelvin)
    avg = (wr + wg + wb) / 3.0
    fr = 1.0 + (wr / avg - 1.0) * adaptation
    fg = 1.0 + (wg / avg - 1.0) * adaptation
    fb = 1.0 + (wb / avg - 1.0) * adaptation

    nr = clamp(round(r * fr), 0, 255)
    ng = clamp(round(g * fg), 0, 255)
    nb = clamp(round(b * fb), 0, 255)
    return rgb_to_hex((int(nr), int(ng), int(nb)))


# --- Lei de Proporção de Áreas de Goethe (Adaptada para OKLCH) ---

def goethe_area_proportions(hex_colors: List[str]) -> List[float]:
    weights = []
    for hx in hex_colors:
        L, C, _ = rgb_to_oklch(hex_to_rgb(hx))
        brilliance = 0.25 + (L ** 1.15) * 0.65 + (C * 2.4)
        weights.append(1.0 / max(brilliance, 0.12))
    total = sum(weights)
    return [round((w / total) * 100.0, 1) for w in weights]


# --- Gerador de Harmonias Geométricas em OKLCH ---

HARMONY_DEFINITIONS = {
    "Complementar (180°)": {
        "offsets": [0, 180],
        "desc": "Máximo contraste de matiz no círculo perceptual. Exige equilíbrio de área (60-30-10) ou redução de croma na cor dominante.",
        "roles": ["Dominante / Base", "Destaque / Contraste"],
    },
    "Análoga (0°, ±30°)": {
        "offsets": [0, 30, -30],
        "desc": "Cores vizinhas no círculo OKLCH. Produz continuidade serena e orgânica, muito presente na natureza e em jardins.",
        "roles": ["Dominante (60%)", "Secundária (30%)", "Apoio / Transição (10%)"],
    },
    "Tríade Equilibrada (0°, 120°, 240°)": {
        "offsets": [0, 120, 240],
        "desc": "Triângulo equilátero em OKLCH. Dinâmica e rica; em arquitetura funciona melhor com duas cores dessaturadas e uma de acento.",
        "roles": ["Dominante (60%)", "Secundária (30%)", "Acento (10%)"],
    },
    "Complementar Dividida (0°, 150°, 210°)": {
        "offsets": [0, 150, 210],
        "desc": "Mantém tensão visual parecida com a complementar, porém mais sofisticada e menos agressiva aos olhos.",
        "roles": ["Dominante (60%)", "Contraste Suave A (25%)", "Contraste Suave B (15%)"],
    },
    "Tétrade Retangular (0°, 60°, 180°, 240°)": {
        "offsets": [0, 60, 180, 240],
        "desc": "Dois pares complementares. Excelente para projetos amplos que integram interior, varanda e jardim.",
        "roles": ["Base (50%)", "Secundária (25%)", "Contraste (15%)", "Detalhe (10%)"],
    },
    "Quadrada (0°, 90°, 180°, 270°)": {
        "offsets": [0, 90, 180, 270],
        "desc": "Quatro matizes equidistantes. Pede uma cor neutra/clara como âncora arquitetônica para não sobrecarregar o olhar.",
        "roles": ["Base (50%)", "Secundária (25%)", "Apoio (15%)", "Acento (10%)"],
    },
    "Proporção Áurea (φ ≈ 137,5°)": {
        "offsets": [0, PHI_ANGLE, 2 * PHI_ANGLE, 3 * PHI_ANGLE],
        "desc": "Usa o ângulo áureo da filotaxia vegetal (disposição de folhas e pétalas), gerando dispersão harmônica não-repetitiva.",
        "roles": ["Base Natural", "Plano Médio", "Plano Complementar", "Ponto Focal"],
    },
    "Monocromática Escalonada (Mesmo Matiz)": {
        "offsets": [0, 0, 0, 0],
        "desc": "Variação matemática de Luminosidade (L) e Croma (C) mantendo o mesmo ângulo H. Sofisticada, atemporal e de fácil execução.",
        "roles": ["Fundo Claro (60%)", "Plano Médio (25%)", "Profundidade (10%)", "Acento Escuro (5%)"],
    },
}


def generate_harmony_oklch(
    base_hex: str,
    harmony_name: str,
    chroma_scale: float = 1.0,
    lightness_spread: float = 0.14,
    add_architectural_neutral: bool = True,
) -> List[Dict]:
    L0, C0, H0 = rgb_to_oklch(hex_to_rgb(base_hex))
    spec = HARMONY_DEFINITIONS[harmony_name]
    offsets = spec["offsets"]
    roles = spec["roles"]

    palette = []
    if harmony_name.startswith("Monocromática"):
        L_levels = [
            clamp(max(L0, 0.84), 0.78, 0.94),
            clamp(L0, 0.48, 0.72),
            clamp(L0 - 0.18, 0.32, 0.56),
            clamp(L0 - 0.34, 0.20, 0.40),
        ]
        C_factors = [0.35, 0.90, 1.05, 0.75]
        for idx, (Lv, cf) in enumerate(zip(L_levels, C_factors)):
            Cv = clamp(C0 * cf * chroma_scale, 0.005, 0.32)
            hx = oklch_to_hex(Lv, Cv, H0)
            palette.append({"hex": hx, "role": roles[idx], "angle_offset": 0.0})
    else:
        for idx, off in enumerate(offsets):
            Hn = (H0 + off) % 360.0
            if idx == 0:
                Ln, Cn = L0, clamp(C0 * chroma_scale, 0.0, 0.32)
            else:
                shift = lightness_spread * (1 if idx % 2 == 1 else -0.8)
                Ln = clamp(L0 + shift, 0.26, 0.88)
                Cn = clamp(C0 * chroma_scale * (0.88 if idx > 1 else 0.95), 0.01, 0.30)
            hx = oklch_to_hex(Ln, Cn, Hn)
            palette.append({"hex": hx, "role": roles[idx], "angle_offset": round(off, 1)})

    if add_architectural_neutral and len(palette) < 5:
        neutral_hex = oklch_to_hex(0.92, min(C0 * 0.12, 0.018), H0)
        palette.append(
            {
                "hex": neutral_hex,
                "role": "Neutro Arquitetônico",
                "angle_offset": 0.0,
            }
        )

    return palette


# =============================================================================
# 2. FENG SHUI (WU XING - 5 ELEMENTOS) & MATERIAIS NATURAIS
# =============================================================================

WU_XING_ORDER = ["Madeira", "Fogo", "Terra", "Metal", "Água"]

WU_XING_DATA = {
    "Madeira": {
        "hanzi": "木 (Mù)",
        "pinyin": "Mu",
        "emoji": "🌿",
        "swatch": "#4F7752",
        "energia": "Crescimento, vitalidade, expansão, flexibilidade e criatividade.",
        "direcao": "Leste e Sudeste",
        "formas": "Retângulos verticais, colunas, ripados, linhas ascendentes.",
        "yin_yang": "Yang suave (crescimento ascendente)",
        "cores_chave": "Verdes (musgo, sálvia, oliva, folha), verde-azulado orgânico e tons amadeirados.",
        "materiais_interior": [
            "Madeiras maciças e lâminas naturais (freijó, carvalho, tauari, cumaru, bambu)",
            "Painéis ripados, forro em lambril de madeira, móveis em marcenaria natural",
            "Fibras vegetais: linho cru, algodão orgânico, palhinha indiana, sisal, rattan",
            "Plantas de sombra/meia-sombra (jiboia, pacová, costela-de-adão, zamioculca)",
        ],
        "materiais_exterior": [
            "Decks e pergolados em madeira de lei (ipê, itaúba, garapeira, cumaru)",
            "Maciços arbustivos, cercas vivas, bambu-mossô, palmeiras, clúsia e pleomele",
            "Jardins verticais naturais e trepadeiras sobre pórticos",
            "Dormentes, cruzetas de madeira tratada e mobiliário em teca",
        ],
        "oklch_seed": (0.56, 0.095, 145.0),
    },
    "Fogo": {
        "hanzi": "火 (Huǒ)",
        "pinyin": "Huo",
        "emoji": "🔥",
        "swatch": "#B8513A",
        "energia": "Calor, entusiasmo, acolhimento social, clareza e transformação.",
        "direcao": "Sul",
        "formas": "Triângulos, pirâmides, diagonais, pontos focais luminosos.",
        "yin_yang": "Yang intenso (expansão e calor)",
        "cores_chave": "Terracota, vermelho-telha, laranja queimado, coral, bordô, magenta e púrpuras quentes.",
        "materiais_interior": [
            "Tijolo maciço aparente, revestimentos em terracota e cerâmica esmaltada quente",
            "Couro natural (conhaque/caramelo), lãs quentes e veludo em almofadas",
            "Iluminação quente (2700K–3000K), perfis de LED indiretos, lareiras e velas",
            "Obras de arte com acentos quentes ou cerâmica artesanal queimada",
        ],
        "materiais_exterior": [
            "Piso em lajota colonial / tijolinho refratário e telhas cerâmicas naturais",
            "Fogo de chão (fire pit), churrasqueira e iluminação cênica quente em árvores (2700K)",
            "Espécies floríferas quentes (helicônia, hibisco, bougainvillea, ixora, bromélia vermelha)",
            "Vasos vietnamitas ou de barro cozido sem esmalte",
        ],
        "oklch_seed": (0.55, 0.145, 34.0),
    },
    "Terra": {
        "hanzi": "土 (Tǔ)",
        "pinyin": "Tu",
        "emoji": "🪨",
        "swatch": "#C6A87C",
        "energia": "Estabilidade, nutrição, aterramento, conforto e permanência.",
        "direcao": "Centro, Sudoeste e Nordeste",
        "formas": "Quadrados, planos horizontais baixos, superfícies sólidas e contínuas.",
        "yin_yang": "Equilíbrio entre Yin e Yang (centro estabilizador)",
        "cores_chave": "Areia, bege, ocre, argila, marrom-terra, greige quente, amarelo-mostarda suave.",
        "materiais_interior": [
            "Porcelanatos de grande formato com estética de pedra natural ou cimento quente",
            "Pedras sedimentares e calcárias: travertino romano, arenito, limestone",
            "Reboco mineral, pintura de cal (limewash), barro, taipa e cimento queimado quente",
            "Tapetes de lã crua, cerâmicas foscas e bancadas em quartzito bege/creme",
        ],
        "materiais_exterior": [
            "Pedra São Tomé, arenito, pedra mineira, blocos de terra comprimida (BTC)",
            "Seixos rolados bege/mel, pedrisco palha e pisos drenantes cimentícios claros",
            "Muros com textura mineral ou reboco terroso (bom desempenho de LRV térmico)",
            "Cactos, agaves, capins ornamentais (capim-do-texas) e forrações de solo",
        ],
        "oklch_seed": (0.74, 0.068, 78.0),
    },
    "Metal": {
        "hanzi": "金 (Jīn)",
        "pinyin": "Jin",
        "emoji": "⚙️",
        "swatch": "#B8BEC4",
        "energia": "Precisão, clareza mental, organização, foco e sofisticação.",
        "direcao": "Oeste e Noroeste",
        "formas": "Círculos, arcos, ovais, geometria precisa e limpa.",
        "yin_yang": "Yin estruturado (contração e refinamento)",
        "cores_chave": "Branco, off-white, cinzas frios, prata, champagne, ouro fosco, bronze e pastéis frios.",
        "materiais_interior": [
            "Esquadrias de alumínio (anodizado, champanhe ou cinza metálico), aço inox escovado",
            "Metais sanitários e luminárias em latão escovado, cobre, bronze ou níquel",
            "Mármores brancos/acinzentados (Carrara, Paraná, Piguês) e granitos claros",
            "Paredes branco-gelo ou cinza mineral com acabamento acetinado",
        ],
        "materiais_exterior": [
            "Estruturas metálicas aparentes, brises em alumínio, aço corten (Metal + Terra/Fogo)",
            "Pedra portuguesa branca, brita dolomita, granito cinza andorinha e concreto aparente",
            "Esculturas metálicas, luminárias balizadoras em alumínio",
            "Plantas de folhagem prateada/acinzentada (lavanda, cinerária, agave-azul, oliveira)",
        ],
        "oklch_seed": (0.81, 0.014, 245.0),
    },
    "Água": {
        "hanzi": "水 (Shuǐ)",
        "pinyin": "Shui",
        "emoji": "💧",
        "swatch": "#284B63",
        "energia": "Profundidade, calma, introspecção, fluidez e renovação.",
        "direcao": "Norte",
        "formas": "Linhas sinuosas, curvas orgânicas, superfícies reflexivas e transparentes.",
        "yin_yang": "Yin profundo (repouso e fluidez)",
        "cores_chave": "Azul-marinho, índigo, azul-petróleo, carvão, grafite profundo e preto fosco.",
        "materiais_interior": [
            "Grandes panos de vidro, espelhos e superfícies reflexivas bem posicionadas",
            "Pedras escuras: granito São Gabriel escovado, ardósia preta, basalto",
            "Esquadrias em alumínio preto fosco (toque contemporâneo de Água + Metal)",
            "Tecidos em azul-índigo, petróleo ou grafite em dormitórios e áreas de leitura",
        ],
        "materiais_exterior": [
            "Espelhos d'água, fontes com som suave, lagos ornamentais e piscinas (pedra hijau/azul)",
            "Pedra basalto, ardósia grafite, seixo preto (rio) e caminhos sinuosos no jardim",
            "Painéis de vidro laminado integrando interior e paisagem",
            "Plantas aquáticas e de sombra úmida (papiro, lírio-da-paz, sombrinha-chinesa, samambaias)",
        ],
        "oklch_seed": (0.37, 0.072, 238.0),
    },
}


def classify_color_wuxing(hex_color: str) -> str:
    """Classifica matematicamente qualquer cor no sistema dos 5 elementos (Wu Xing) via OKLCH."""
    L, C, H = rgb_to_oklch(hex_to_rgb(hex_color))

    if C < 0.028:
        if L < 0.34:
            return "Água"
        if L >= 0.72:
            if C > 0.012 and 45.0 <= H <= 105.0:
                return "Terra"
            return "Metal"
        if 40.0 <= H <= 100.0 and C > 0.012:
            return "Terra"
        return "Metal"

    if H >= 325.0 or H < 46.0:
        if L < 0.30 and C < 0.07:
            return "Água"
        if 35.0 <= H < 46.0 and C < 0.085:
            return "Terra"
        return "Fogo"
    elif 46.0 <= H < 112.0:
        if L > 0.80 and C < 0.045:
            return "Metal"
        if 52.0 <= H < 72.0 and C > 0.16 and L > 0.62:
            return "Fogo"
        return "Terra"
    elif 112.0 <= H < 192.0:
        return "Madeira"
    elif 192.0 <= H < 292.0:
        if L > 0.78 and C < 0.06:
            return "Metal"
        return "Água"
    else:
        return "Fogo" if (C > 0.09 or L > 0.45) else "Água"


def analyze_wuxing_balance(hex_colors: List[str]) -> Dict:
    counts = {el: 0 for el in WU_XING_ORDER}
    per_color = []
    lum_sum = 0.0

    for hx in hex_colors:
        el = classify_color_wuxing(hx)
        counts[el] += 1
        per_color.append(el)
        lum_sum += relative_luminance(hex_to_rgb(hx))

    present = [el for el in WU_XING_ORDER if counts[el] > 0]
    missing = [el for el in WU_XING_ORDER if counts[el] == 0]
    sheng_pairs = []
    ke_pairs = []

    for i, e1 in enumerate(WU_XING_ORDER):
        if counts[e1] == 0:
            continue
        e_next = WU_XING_ORDER[(i + 1) % 5]
        e_ctrl = WU_XING_ORDER[(i + 2) % 5]
        if counts[e_next] > 0:
            sheng_pairs.append(f"{e1} → {e_next}")
        if counts[e_ctrl] > 0:
            ke_pairs.append(f"{e1} ⊣ {e_ctrl}")

    avg_lum = lum_sum / max(len(hex_colors), 1)
    if avg_lum > 0.55:
        yin_yang_status = "Predominância Yang (luminoso, ativo, expansivo)"
    elif avg_lum < 0.25:
        yin_yang_status = "Predominância Yin (introspectivo, acolhedor, calmo)"
    else:
        yin_yang_status = "Equilíbrio Yin / Yang (confortável para permanência prolongada)"

    mediators = []
    for i, e1 in enumerate(WU_XING_ORDER):
        e_ctrl = WU_XING_ORDER[(i + 2) % 5]
        e_bridge = WU_XING_ORDER[(i + 1) % 5]
        if counts[e1] > 0 and counts[e_ctrl] > 0 and counts[e_bridge] == 0:
            mediators.append(
                {
                    "type": "ponte",
                    "from": e1,
                    "to": e_ctrl,
                    "element": e_bridge,
                    "headline": f"Há tensão {e1} ⊣ {e_ctrl}: introduza {e_bridge} (como ponte natural) em detalhes ou materiais.",
                    "why": f"No ciclo Wu Xing, {e1} gera {e_bridge} e {e_bridge} nutre {e_ctrl}, transformando o atrito em fluxo harmônico.",
                }
            )

    if len(present) == 1:
        only_el = present[0]
        idx = WU_XING_ORDER.index(only_el)
        el_mother = WU_XING_ORDER[(idx - 1) % 5]
        el_child = WU_XING_ORDER[(idx + 1) % 5]
        mediators.append(
            {
                "type": "complemento",
                "from": only_el,
                "to": el_child,
                "element": el_child,
                "headline": f"Paleta concentrada apenas em {only_el} (1/5): introduza {el_child} em materiais físicos para gerar movimento.",
                "why": f"{only_el} nutre {el_child} (ciclo Sheng), evitando monotonia sem perder a unidade cromática.",
            }
        )
        mediators.append(
            {
                "type": "complemento",
                "from": el_mother,
                "to": only_el,
                "element": el_mother,
                "headline": f"Apoio opcional para paleta 1/5: inclua toques de {el_mother} para nutrir {only_el}.",
                "why": f"{el_mother} alimenta {only_el}, trazendo profundidade tátil ao espaço.",
            }
        )

    return {
        "counts": counts,
        "per_color": per_color,
        "present": present,
        "missing": missing,
        "sheng_pairs": sheng_pairs,
        "ke_pairs": ke_pairs,
        "mediators": mediators,
        "yin_yang": yin_yang_status,
        "avg_lrv": round(avg_lum * 100.0, 1),
    }


def generate_wuxing_palette(primary_element: str, strategy: str, mode: str) -> List[Dict]:
    idx = WU_XING_ORDER.index(primary_element)
    is_ext = mode == "Exterior / Jardim"

    if strategy == "Ciclo de Geração (Sheng — Nutritivo e Acolhedor)":
        seq = [
            (WU_XING_ORDER[(idx - 1) % 5], "Nutridor / Base (55%)", 0.14 if not is_ext else 0.08, 0.72),
            (WU_XING_ORDER[idx], "Principal (30%)", 0.0, 1.0),
            (WU_XING_ORDER[(idx + 1) % 5], "Expressão / Acento (15%)", -0.04, 1.05),
        ]
    elif strategy == "Ciclo de Redução (Xie — Relaxante / Spa / Dormitório)":
        seq = [
            (WU_XING_ORDER[idx], "Principal Suave (50%)", 0.10, 0.70),
            (WU_XING_ORDER[(idx + 1) % 5], "Drenagem / Calma (35%)", 0.06, 0.75),
            (WU_XING_ORDER[(idx + 2) % 5], "Aterramento Sutil (15%)", -0.08, 0.65),
        ]
    elif strategy == "Ciclo de Controle com Ponte (Contraste Sofisticado)":
        seq = [
            (WU_XING_ORDER[idx], "Principal (45%)", 0.06, 0.85),
            (WU_XING_ORDER[(idx + 1) % 5], "Ponte / Mediador (30%)", 0.12, 0.75),
            (WU_XING_ORDER[(idx + 2) % 5], "Contraste (25%)", -0.05, 0.95),
        ]
    else:
        seq = [
            (WU_XING_ORDER[idx], "Dominante (40%)", 0.12, 0.72),
            (WU_XING_ORDER[(idx + 1) % 5], "Secundário (25%)", 0.04, 0.85),
            (WU_XING_ORDER[(idx + 2) % 5], "Apoio (15%)", 0.08, 0.68),
            (WU_XING_ORDER[(idx + 3) % 5], "Refinamento (12%)", 0.0, 0.75),
            (WU_XING_ORDER[(idx + 4) % 5], "Ponto Focal (8%)", -0.06, 0.95),
        ]

    palette = []
    for el, role, dL, c_mult in seq:
        L, C, H = WU_XING_DATA[el]["oklch_seed"]
        Ln = clamp(L + dL, 0.24, 0.90)
        Cn = clamp(C * c_mult * (0.90 if is_ext else 1.0), 0.008, 0.22)
        hx = oklch_to_hex(Ln, Cn, H)
        palette.append({"hex": hx, "role": f"{el} • {role}", "element": el})
    return palette


# =============================================================================
# 2B. MOTOR DE VALIDAÇÃO DOS 3 INDICADORES (LRV, MÁX. WCAG E WU XING)
# =============================================================================

def validate_palette_metrics(
    hex_colors: List[str],
    wx_analysis: Dict,
    project_mode: str,
    room_type: str,
) -> Dict:
    """
    Avalia os 3 critérios principais com base nas faixas de referência arquitetônica
    e no contexto selecionado (Interior / Exterior e tipo de ambiente).
    """
    avg_lrv = wx_analysis["avg_lrv"]
    dom_lrv = round(lrv_percent(hex_to_rgb(hex_colors[0])), 1) if hex_colors else 0.0
    max_wcag = round(max_palette_wcag(hex_colors), 2)
    n_el = len(wx_analysis["present"])
    has_tension = any(m["type"] == "ponte" for m in wx_analysis["mediators"])

    # --- 1. Validação LRV Médio ---
    if avg_lrv < 25.0:
        lrv_band = "Abaixo de 25% — Yin intenso"
        lrv_desc = (
            "Ambientes muito fechados, intimistas ou cênicos (home theater, lavabo dramático, adega). "
            "Exigem reforço de iluminação artificial."
        )
        lrv_status = "Atenção"
    elif avg_lrv < 45.0:
        lrv_band = "25% a 45% — Equilíbrio acolhedor"
        lrv_desc = (
            "Geralmente ideal para salas de estar, dormitórios, varandas sombreadas e jardins. "
            "Transmite conforto e sofisticação sem ofuscar."
        )
        if room_type in ("Fachada Residencial", "Cozinha / Área Gourmet", "Escritório / Estúdio"):
            lrv_status = "Atenção"
        else:
            lrv_status = "Ideal"
    elif avg_lrv <= 65.0:
        lrv_band = "45% a 65% — Luminoso e versátil"
        lrv_desc = (
            "Faixa mais segura para ambientes integrados, cozinhas, escritórios e fachadas ensolaradas: "
            "aproveita bem a luz natural e reduz a absorção de calor no exterior."
        )
        lrv_status = "Ideal"
    else:
        lrv_band = "Acima de 65% — Yang elevado"
        lrv_desc = (
            "Ideal para espaços pequenos, com pouca janela ou fachadas sob sol forte. "
            "Equilibre com texturas naturais (madeira, linho, pedra) para não parecer estéril."
        )
        lrv_status = "Ideal" if room_type == "Fachada Residencial" else "Adequado"

    if project_mode == "Exterior / Jardim":
        if dom_lrv < 45.0:
            lrv_dom_note = (
                f"Cor dominante com LRV {dom_lrv}% (abaixo de 45%): em fachadas sob sol forte, "
                "prefira elevar o LRV da parede principal acima de 45% para reduzir carga térmica e dilatação."
            )
            if room_type == "Fachada Residencial":
                lrv_status = "Atenção"
        else:
            lrv_dom_note = (
                f"Cor dominante com LRV {dom_lrv}% (acima de 45%): bom desempenho térmico para paredes externas."
            )
    else:
        lrv_dom_note = f"LRV individual da cor dominante: {dom_lrv}%."

    # --- 2. Validação Máx. WCAG ---
    if max_wcag < 2.5:
        wcag_band = "Abaixo de 2.5:1 — Contraste muito baixo"
        wcag_desc = (
            "Efeito ton sur ton ou névoa monocromática. Funciona em propostas minimalistas/Wabi-Sabi, "
            "mas exige riqueza de texturas para o ambiente não parecer chapado."
        )
        wcag_status = "Atenção"
    elif max_wcag < 3.0:
        wcag_band = "2.5:1 a 3.0:1 — Transição suave"
        wcag_desc = (
            "Entre o ton sur ton e o contraste repousante. Pede variação tátil de materiais "
            "(madeira, pedra fosca, tecidos tramados) para dar profundidade."
        )
        wcag_status = "Adequado"
    elif max_wcag < 4.5:
        wcag_band = "3.0:1 a 4.5:1 — Suave e repousante"
        wcag_desc = "Muito bom para dormitórios, spas e ambientes de relaxamento."
        wcag_status = "Ideal" if room_type in ("Dormitório / Suíte", "Banheiro / Spa", "Jardim Zen / Mineral") else "Adequado"
    elif max_wcag <= 7.5:
        wcag_band = "4.5:1 a 7.5:1 — Faixa ideal geral"
        wcag_desc = (
            "Oferece leitura nítida de volumes e planos sem gerar fadiga visual. "
            "Ponto de equilíbrio para a maioria dos interiores e jardins."
        )
        wcag_status = "Ideal"
    elif max_wcag <= 12.0:
        wcag_band = "7.5:1 a 12.0:1 — Marcante e contemporâneo"
        wcag_desc = (
            "Ótimo para esquadrias escuras ou basalto contra paredes minerais claras; "
            "funciona melhor quando a cor mais escura ocupa áreas menores (10% a 20%)."
        )
        wcag_status = "Adequado" if room_type in ("Dormitório / Suíte", "Banheiro / Spa") else "Ideal"
    elif max_wcag <= 13.0:
        wcag_band = "12.0:1 a 13.0:1 — Contraste muito alto"
        wcag_desc = (
            "Próximo do limite extremo. Concentre o tom escuro em perfis ou detalhes "
            "e suavize com luz quente (2700K–3000K)."
        )
        wcag_status = "Atenção"
    else:
        wcag_band = "Acima de 13.0:1 — Contraste extremo"
        wcag_desc = (
            "Próximo de preto puro no branco puro. Em grandes superfícies pode parecer duro "
            "se não for suavizado com luz quente (2700K–3000K) ou elementos orgânicos."
        )
        wcag_status = "Atenção"

    # --- 3. Validação Wu Xing (x / 5) ---
    is_specific_room = room_type in ("Dormitório / Suíte", "Escritório / Estúdio", "Banheiro / Spa")
    if n_el == 1:
        wx_band = "1 / 5 — Foco único"
        wx_desc = (
            "Ambiente muito concentrado em uma única energia. Para não ficar desequilibrado, "
            "introduza outros elementos por meio de materiais físicos (plantas, pedra, madeira, metais)."
        )
        wx_status = "Atenção"
    elif n_el == 2:
        wx_band = "2 / 5 — Unidade limpa (ambientes específicos)"
        wx_desc = (
            "Ótimo para quartos, escritórios e banheiros, mantendo unidade visual limpa — "
            "especialmente quando os elementos se conectam pelo ciclo de Geração (Sheng)."
        )
        wx_status = "Ideal" if (is_specific_room and not has_tension) else ("Atenção" if has_tension else "Adequado")
    elif n_el == 3:
        wx_band = "3 / 5 — Versátil e equilibrado"
        wx_desc = (
            "Atende tanto ambientes específicos (quartos, escritórios, banheiros) quanto áreas sociais "
            "e jardins, equilibrando unidade visual e dinamismo natural."
        )
        wx_status = "Atenção" if has_tension else "Ideal"
    elif n_el == 4:
        wx_band = "4 / 5 — Equilibrado para áreas sociais e jardins"
        wx_desc = (
            "Traz riqueza natural e dinamismo sem poluir o espaço; excelente para living, "
            "área gourmet, varandas e paisagismo."
        )
        wx_status = "Atenção" if has_tension else ("Adequado" if is_specific_room else "Ideal")
    else:
        wx_band = "5 / 5 — Ciclo completo"
        wx_desc = (
            "Equilíbrio completo em teoria, mas pode carregar visualmente se todos vierem saturados. "
            "Deixe 1 ou 2 elementos apenas em detalhes sutis (ex.: Fogo na luz quente e Madeira em plantas)."
        )
        wx_status = "Adequado"

    if has_tension:
        bridges = sorted({m["element"] for m in wx_analysis["mediators"] if m["type"] == "ponte"})
        wx_desc += f" Há tensão ativa no ciclo Ke: introduza {', '.join(bridges)} como ponte natural."

    return {
        "lrv": {
            "label": "LRV Médio",
            "value_str": f"{avg_lrv:.1f}%",
            "band": lrv_band,
            "desc": lrv_desc,
            "extra": lrv_dom_note,
            "status": lrv_status,
            "dom_lrv": dom_lrv,
        },
        "wcag": {
            "label": "Máx. WCAG",
            "value_str": f"{max_wcag:.1f}:1",
            "band": wcag_band,
            "desc": wcag_desc,
            "extra": "",
            "status": wcag_status,
            "raw": max_wcag,
        },
        "wuxing": {
            "label": "Wu Xing",
            "value_str": f"{n_el} / 5",
            "band": wx_band,
            "desc": wx_desc,
            "extra": f"Ativos: {', '.join(wx_analysis['present'])}",
            "status": wx_status,
        },
    }


# =============================================================================
# 3. BANCO DE COMBINAÇÕES SANZO WADA (VOL. 1 E VOL. 2 - CURADORIA REPRESENTATIVA)
# =============================================================================

SANZO_WADA_PALETTES = [
    {
        "id": "V1-009",
        "volume": "Vol. 1",
        "nome": "Chá Verde & Terracota Suave",
        "en_name": "Olive Buff & Light Brown Drab",
        "jp_name": "鶯茶と薄茶 (Uguisucha & Usucha)",
        "ambiente": "Ambos (Interiores & Jardins)",
        "estacao": "Outono",
        "cores": [
            {"hex": "#C8B899", "nome": "Olive Buff (Areia Oliva)"},
            {"hex": "#8A5E4B", "nome": "Light Brown Drab (Terracota Seca)"},
        ],
        "aplicacao_interior": "Sala de estar ou jantar minimalista: paredes em areia-oliva com marcenaria ou poltronas em couro/terracota fosca.",
        "aplicacao_exterior": "Fachada mineral clara combinada com tijolo aparente ou vasos de barro natural em jardim seco.",
    },
    {
        "id": "V1-034",
        "volume": "Vol. 1",
        "nome": "Índigo Profundo & Cinza Neve",
        "en_name": "Deep Indigo & Pale Smoke",
        "jp_name": "濃藍と白鼠 (Koiai & Shironezumi)",
        "ambiente": "Interiores",
        "estacao": "Inverno",
        "cores": [
            {"hex": "#D9D7CE", "nome": "Pale Smoke (Fumaça Clara)"},
            {"hex": "#2B3F56", "nome": "Deep Indigo (Índigo Profundo)"},
        ],
        "aplicacao_interior": "Dormitório, escritório ou lavabo sereno: paredes claras minerais com painel, cabeceira ou marcenaria azul-índigo.",
        "aplicacao_exterior": "Fachada contemporânea com reboco claro e esquadrias ou portão em azul-grafite profundo.",
    },
    {
        "id": "V1-078",
        "volume": "Vol. 1",
        "nome": "Musgo Japonês & Ocre Dourado",
        "en_name": "Andover Green & Yellow Ochre",
        "jp_name": "苔色と黄土 (Kokeiro & Ōdo)",
        "ambiente": "Ambos (Interiores & Jardins)",
        "estacao": "Outono",
        "cores": [
            {"hex": "#667A62", "nome": "Andover Green (Verde Musgo)"},
            {"hex": "#C99A49", "nome": "Yellow Ochre (Ocre Dourado)"},
        ],
        "aplicacao_interior": "Cozinha afetiva ou sala de leitura: marcenaria verde-musgo fosca com metais em latão escovado e madeira mel.",
        "aplicacao_exterior": "Jardim sombreado com pedra arenito dourada integrada a folhagens verdes densas e musgos.",
    },
    {
        "id": "V1-118",
        "volume": "Vol. 1",
        "nome": "Vermelhão & Ciano Nevoeiro",
        "en_name": "Vermilion & Glaucous Blue",
        "jp_name": "朱色と白群 (Shuiro & Byakugun)",
        "ambiente": "Interiores",
        "estacao": "Primavera",
        "cores": [
            {"hex": "#A9C1BE", "nome": "Glaucous Blue (Azul Névoa)"},
            {"hex": "#C84B31", "nome": "Vermilion (Vermelhão)"},
        ],
        "aplicacao_interior": "Espaço criativo ou varanda coberta: base serena azul-acinzentada com pontos focais em cerâmica vermelhão.",
        "aplicacao_exterior": "Pátio com parede fria suave destacando floradas tropicais (helicônia ou hibisco) e tijolo queimado.",
    },
    {
        "id": "V1-157",
        "volume": "Vol. 1",
        "nome": "Tríade Kyoto: Bambu, Cinza Pedra & Borgonha",
        "en_name": "Olive Ochre, Warm Gray & Maroon",
        "jp_name": "利休茶・利休鼠・海老茶",
        "ambiente": "Ambos (Interiores & Jardins)",
        "estacao": "Outono",
        "cores": [
            {"hex": "#CFC8B8", "nome": "Warm Gray (Pedra Clara)"},
            {"hex": "#7D784B", "nome": "Olive Ochre (Bambu Seco)"},
            {"hex": "#6E353B", "nome": "Maroon (Borgonha Escuro)"},
        ],
        "aplicacao_interior": "Living sofisticado: piso/parede pedra clara, cortinas e tapete oliva, poltrona ou detalhe têxtil borgonha.",
        "aplicacao_exterior": "Muro em pedra natural clara, bambuzal ou folhagem oliva e espécies de folha roxa (dracena-vermelha / ipomeia).",
    },
    {
        "id": "V1-189",
        "volume": "Vol. 1",
        "nome": "Salmão Pálido, Sálvia & Grafite",
        "en_name": "Apricot Buff, Sage Green & Charcoal",
        "jp_name": "杏色・青磁・墨 (Anzu, Seiji & Sumi)",
        "ambiente": "Interiores",
        "estacao": "Primavera",
        "cores": [
            {"hex": "#E3B89E", "nome": "Apricot Buff (Damasco Claro)"},
            {"hex": "#8BA08E", "nome": "Sage Green (Verde Sálvia)"},
            {"hex": "#36393B", "nome": "Charcoal (Carvão Sumi)"},
        ],
        "aplicacao_interior": "Suíte ou banheiro spa: revestimento sálvia, detalhes em esquadria/metais preto fosco e iluminação quente sobre reboco rosado.",
        "aplicacao_exterior": "Varanda gourmet com cimento queimado rosado/terroso, alumínio preto fosco e vasos com oliveiras e alecrim.",
    },
    {
        "id": "V1-214",
        "volume": "Vol. 1",
        "nome": "Céu de Verão, Areia & Azul Petróleo",
        "en_name": "Pale Blue, Buff & Deep Peacock",
        "jp_name": "浅葱・砂色・納戸色",
        "ambiente": "Exteriores / Jardins",
        "estacao": "Verão",
        "cores": [
            {"hex": "#E2D2B5", "nome": "Warm Buff (Areia Praiana)"},
            {"hex": "#9AB8C2", "nome": "Pale Blue (Azul Brisa)"},
            {"hex": "#255863", "nome": "Deep Peacock (Azul Petróleo)"},
        ],
        "aplicacao_interior": "Casa de praia contemporânea: paredes areia, tecidos azul-brisa e marcenaria ou azulejos em azul-petróleo.",
        "aplicacao_exterior": "Área de piscina litorânea: deck/pedra São Tomé areia, água azul-clara e revestimento interno em pedra hijau/petróleo.",
    },
    {
        "id": "V1-248",
        "volume": "Vol. 1",
        "nome": "Cedro, Esmeralda Fosco & Creme",
        "en_name": "Ivory Cream, Pine Green & Russet",
        "jp_name": "象牙・常盤緑・檜皮色",
        "ambiente": "Ambos (Interiores & Jardins)",
        "estacao": "Verão",
        "cores": [
            {"hex": "#EFE7D6", "nome": "Ivory Cream (Marfim)"},
            {"hex": "#2F5D4E", "nome": "Pine Green (Verde Pinho)"},
            {"hex": "#8B4F39", "nome": "Russet (Cedro Queimado)"},
        ],
        "aplicacao_interior": "Sala integrada com cozinha: base marfim, ilha ou estante verde-pinho e forro/painel em madeira avermelhada.",
        "aplicacao_exterior": "Casa com fachada off-white, pergolado em madeira cumaru/ipê e paisagismo denso em verde-escuro.",
    },
    {
        "id": "V1-289",
        "volume": "Vol. 1",
        "nome": "Quarteto Mineral: Neve, Névoa, Mostarda & Basalto",
        "en_name": "Chalk, Mineral Gray, Mustard & Basalt",
        "jp_name": "胡粉・銀鼠・辛子・黒橡",
        "ambiente": "Ambos (Interiores & Jardins)",
        "estacao": "Inverno",
        "cores": [
            {"hex": "#F1EFEA", "nome": "Chalk (Branco Giz)"},
            {"hex": "#9FA6A6", "nome": "Mineral Gray (Cinza Mineral)"},
            {"hex": "#C79A3B", "nome": "Mustard (Mostarda Suave)"},
            {"hex": "#2F3132", "nome": "Basalt (Basalto)"},
        ],
        "aplicacao_interior": "Arquitetura contemporânea limpa: porcelanato cinza, paredes giz, alumínio preto/basalto e madeira ou tecido mostarda para aquecer.",
        "aplicacao_exterior": "Fachada moderna em concreto/cinza mineral, brises metálicos grafite, luz quente 3000K e folhagens amareladas (dracena-limão).",
    },
    {
        "id": "V1-312",
        "volume": "Vol. 1",
        "nome": "Quarteto Jardim Zen: Pedra, Folha, Argila & Água",
        "en_name": "Sandstone, Moss, Clay & Slate Blue",
        "jp_name": "砥粉・青苔・赤土・鉄紺",
        "ambiente": "Exteriores / Jardins",
        "estacao": "Outono",
        "cores": [
            {"hex": "#D8C8AE", "nome": "Sandstone (Arenito)"},
            {"hex": "#5E7354", "nome": "Moss (Musgo)"},
            {"hex": "#A65A43", "nome": "Clay (Argila Queimada)"},
            {"hex": "#314659", "nome": "Slate Blue (Azul Ardósia)"},
        ],
        "aplicacao_interior": "Varanda fechada em vidro conectada ao jardim: piso arenito, plantas naturais, tijolo/cerâmica e estofados azul-ardósia.",
        "aplicacao_exterior": "Jardim completo nos 5 sentidos: caminho em arenito, forrações verdes, vasos de argila e espelho d'água em ardósia.",
    },
    {
        "id": "V1-342",
        "volume": "Vol. 1",
        "nome": "Quarteto Flor de Cerejeira & Madeira Escura",
        "en_name": "Sakura Pink, Linen, Olive & Espresso",
        "jp_name": "桜色・生成・海松色・焦茶",
        "ambiente": "Interiores",
        "estacao": "Primavera",
        "cores": [
            {"hex": "#F0E6DA", "nome": "Linen (Linho Cru)"},
            {"hex": "#DFB8BC", "nome": "Sakura Pink (Rosa Sakura)"},
            {"hex": "#6E7355", "nome": "Olive (Oliva Escuro)"},
            {"hex": "#45332B", "nome": "Espresso (Madeira Escura)"},
        ],
        "aplicacao_interior": "Quarto ou sala íntima acolhedora: linho nas paredes/cortinas, móveis em nogueira escura, plantas oliva e almofadas rosa suave.",
        "aplicacao_exterior": "Pátio interno com pergolado escuro, muros claros e floração delicada (ipê-rosa ou azaleia clara).",
    },
    {
        "id": "V2-PRI-01",
        "volume": "Vol. 2",
        "nome": "Sazonal Primavera: Broto de Bambu & Céu Claro",
        "en_name": "Spring Sprout, Cream & Sky",
        "jp_name": "若竹・鳥の子・空色",
        "ambiente": "Ambos (Interiores & Jardins)",
        "estacao": "Primavera",
        "cores": [
            {"hex": "#F3EAD8", "nome": "Torinoko (Creme Casca de Ovo)"},
            {"hex": "#8AB07D", "nome": "Wakatake (Bambu Jovem)"},
            {"hex": "#8AB6C9", "nome": "Sorairo (Azul Céu)"},
        ],
        "aplicacao_interior": "Home office, quarto infantil ou cozinha iluminada: amplia sensação de espaço com alto LRV e frescor natural.",
        "aplicacao_exterior": "Jardim ensolarado com muro creme de alta refletância térmica, gramado/folhagem clara e flores azuis (plumbago/agapanto).",
    },
    {
        "id": "V2-VER-02",
        "volume": "Vol. 2",
        "nome": "Sazonal Verão: Folha de Lótus, Lago & Coral",
        "en_name": "Lotus Leaf, Deep Water, Sand & Coral",
        "jp_name": "蓮葉・深縹・白砂・珊瑚",
        "ambiente": "Exteriores / Jardins",
        "estacao": "Verão",
        "cores": [
            {"hex": "#E6DEC8", "nome": "White Sand (Areia Clara)"},
            {"hex": "#4E7A66", "nome": "Lotus Leaf (Folha de Lótus)"},
            {"hex": "#234059", "nome": "Deep Water (Água Profunda)"},
            {"hex": "#D96F57", "nome": "Coral (Coral Natural)"},
        ],
        "aplicacao_interior": "Área gourmet integrada: bancada clara, vegetação pendente, marcenaria azul-profundo e cadeiras ou luminárias coral.",
        "aplicacao_exterior": "Lazer com piscina e deck: piso térmico claro, água azul-profunda, jardim tropical verde e pontos florais coral.",
    },
    {
        "id": "V2-OUT-03",
        "volume": "Vol. 2",
        "nome": "Sazonal Outono: Folha de Bordo, Castanha & Palha",
        "en_name": "Straw, Maple Red, Chestnut & Moss",
        "jp_name": "枯草・紅葉・栗色・苔",
        "ambiente": "Ambos (Interiores & Jardins)",
        "estacao": "Outono",
        "cores": [
            {"hex": "#D4C29E", "nome": "Straw (Palha Seca)"},
            {"hex": "#A63D33", "nome": "Maple Red (Vermelho Bordo)"},
            {"hex": "#5E4032", "nome": "Chestnut (Castanha)"},
            {"hex": "#5D6B4A", "nome": "Deep Moss (Musgo Escuro)"},
        ],
        "aplicacao_interior": "Sala de estar acolhedora com luz 2700K: madeira castanha, tapete palha, plantas musgo e destaque em terracota/bordo.",
        "aplicacao_exterior": "Jardim de transição com pedrisco palha, dormentes castanhos, folhagens densas e acentos outonais (acer ou croton).",
    },
    {
        "id": "V2-INV-04",
        "volume": "Vol. 2",
        "nome": "Sazonal Inverno: Geada, Prata, Pinho & Tinta Sumi",
        "en_name": "Frost White, Silver Gray, Cedar Pine & Ink",
        "jp_name": "雪白・銀鼠・海松藍・墨色",
        "ambiente": "Interiores",
        "estacao": "Inverno",
        "cores": [
            {"hex": "#EDEFE9", "nome": "Frost White (Branco Geada)"},
            {"hex": "#A6AEB0", "nome": "Silver Gray (Cinza Prata)"},
            {"hex": "#3B5249", "nome": "Cedar Pine (Pinho Invernal)"},
            {"hex": "#242729", "nome": "Sumi Ink (Tinta Sumi)"},
        ],
        "aplicacao_interior": "Interiores contemporâneos Wabi-Sabi ou Japandi: base geada/prata, marcenaria pinho escuro e serralheria preta fosca.",
        "aplicacao_exterior": "Fachada minimalista com concreto claro, alumínio preto fosco e maciço de podocarpos ou ciprestes.",
    },
    {
        "id": "V2-INT-05",
        "volume": "Vol. 2",
        "nome": "Interiores Era Showa: Tatame, Madeira Mel & Azul Ferro",
        "en_name": "Tatami Reed, Honey Wood & Iron Blue",
        "jp_name": "畳色・飴色・鉄色",
        "ambiente": "Interiores",
        "estacao": "Outono",
        "cores": [
            {"hex": "#C5BC93", "nome": "Tatami Reed (Junco Tatame)"},
            {"hex": "#B67D43", "nome": "Honey Wood (Madeira Mel)"},
            {"hex": "#2F4549", "nome": "Iron Blue (Azul Ferro)"},
        ],
        "aplicacao_interior": "Sala Japandi autêntica: tapete de sisal/junco, forro e móveis em madeira mel (freijó/tauari) e estofado ou painel azul-ferro.",
        "aplicacao_exterior": "Varanda abrigada com mobiliário de madeira mel, fibras naturais e revestimento escuro resistente a intempéries.",
    },
    {
        "id": "V2-INT-06",
        "volume": "Vol. 2",
        "nome": "Interiores Modernismo Japonês: Cal, Ocre & Verde Chá",
        "en_name": "Limewash, Golden Ochre, Matcha & Umber",
        "jp_name": "白壁・黄蘗・抹茶・焦茶",
        "ambiente": "Ambos (Interiores & Jardins)",
        "estacao": "Primavera",
        "cores": [
            {"hex": "#EFE9DC", "nome": "Limewash (Parede de Cal)"},
            {"hex": "#D2AA5B", "nome": "Golden Ochre (Ocre Luminoso)"},
            {"hex": "#7D8F5E", "nome": "Matcha (Verde Matcha)"},
            {"hex": "#544134", "nome": "Umber (Sombra Queimada)"},
        ],
        "aplicacao_interior": "Ambientes integrados com muita luz natural: paredes de cal, madeira média, vegetação interna e toques de ocre em têxteis.",
        "aplicacao_exterior": "Casa de campo/praia com reboco mineral claro, pergolado madeira escura e paisagismo em tons de verde-amarelado.",
    },
    {
        "id": "V2-EXT-07",
        "volume": "Vol. 2",
        "nome": "Jardim de Pedra & Água: Granito, Seixo, Bambu & Laranja Caqui",
        "en_name": "Granite, River Pebble, Bamboo & Persimmon",
        "jp_name": "御影石・川石・青竹・柿色",
        "ambiente": "Exteriores / Jardins",
        "estacao": "Outono",
        "cores": [
            {"hex": "#C8C6BE", "nome": "Granite (Granito Claro)"},
            {"hex": "#5B6063", "nome": "River Pebble (Seixo de Rio)"},
            {"hex": "#4E7855", "nome": "Green Bamboo (Bambu Verde)"},
            {"hex": "#C7643A", "nome": "Persimmon (Caqui)"},
        ],
        "aplicacao_interior": "Hall de entrada ou banheiro com pedra natural cinza, revestimento escuro, planta viva e detalhe em madeira/cobre.",
        "aplicacao_exterior": "Jardim mineral de baixa manutenção: placas de granito, canteiro de seixos escuros, bambu e vasos de terracota cor caqui.",
    },
]


# === INÍCIO DA PARTE 2 ===
# =============================================================================
# 4. COMPONENTES VISUAIS (RODA OKLCH, PENTAGRAMA WU XING, 10 PREVIEWS, PAINÉIS)
# =============================================================================
def render_oklch_wheel_svg(hex_colors: List[str], size: int = 290) -> str:
    cx = cy = size / 2.0
    r_outer, r_inner = size * 0.42, size * 0.25
    segments, step = [], 360.0 / 72
    for i in range(72):
        h_deg = i * step
        a1, a2 = math.radians(h_deg - 90.0), math.radians(h_deg + step + 0.5 - 90.0)
        x1, y1 = cx + r_outer * math.cos(a1), cy + r_outer * math.sin(a1)
        x2, y2 = cx + r_outer * math.cos(a2), cy + r_outer * math.sin(a2)
        x3, y3 = cx + r_inner * math.cos(a2), cy + r_inner * math.sin(a2)
        x4, y4 = cx + r_inner * math.cos(a1), cy + r_inner * math.sin(a1)
        segments.append(
            f'<path d="M {x1:.1f} {y1:.1f} A {r_outer:.1f} {r_outer:.1f} 0 0 1 {x2:.1f} {y2:.1f} '
            f'L {x3:.1f} {y3:.1f} A {r_inner:.1f} {r_inner:.1f} 0 0 0 {x4:.1f} {y4:.1f} Z" fill="{oklch_to_hex(0.70, 0.145, h_deg)}"/>'
        )
    pts, markers = [], []
    for idx, hx in enumerate(hex_colors):
        _, C, H = rgb_to_oklch(hex_to_rgb(hx))
        rad_c = min(C / 0.26, 1.0) * (r_outer * 0.90)
        ang = math.radians(H - 90.0)
        px, py = cx + rad_c * math.cos(ang), cy + rad_c * math.sin(ang)
        pts.append((px, py))
        markers.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{px:.1f}" y2="{py:.1f}" stroke="#444" stroke-width="1.2" stroke-dasharray="3,2" opacity="0.6"/>')
        markers.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="{hx}" stroke="#FFFFFF" stroke-width="2.5"/>')
        markers.append(f'<text x="{px:.1f}" y="{py + 3.5:.1f}" text-anchor="middle" font-size="9" font-weight="bold" fill="{ideal_text_color(hx)}">{idx + 1}</text>')
    poly = f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="rgba(255,255,255,0.12)" stroke="#222" stroke-width="1.5" stroke-linejoin="round"/>' if len(pts) >= 2 else ""
    return clean_html(
        f"""
        <div style="display:flex; justify-content:center;">
          <svg viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" style="width:100%; max-width:300px; height:auto; background:#FAFAFA; border-radius:14px; border:1px solid #E5E7EB;">
            {''.join(segments)}
            <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_inner:.1f}" fill="#FFFFFF" stroke="#E5E7EB" stroke-width="1"/>
            <text x="{cx:.1f}" y="{cy - 4:.1f}" text-anchor="middle" font-size="11" fill="#555" font-weight="600">OKLCH</text>
            <text x="{cx:.1f}" y="{cy + 11:.1f}" text-anchor="middle" font-size="9" fill="#888">Perceptual</text>
            {poly}{''.join(markers)}
          </svg>
        </div>
        """
    )


def render_wuxing_pentagram_svg(counts: Dict[str, int], size: int = 300) -> str:
    cx = cy = size / 2.0
    R = size * 0.34
    coords = {el: (cx + R * math.cos(math.radians(-90.0 + i * 72.0)), cy + R * math.sin(math.radians(-90.0 + i * 72.0))) for i, el in enumerate(WU_XING_ORDER)}
    ke_lines, sheng_lines, nodes = [], [], []
    for i, el in enumerate(WU_XING_ORDER):
        t_ke, t_sh = WU_XING_ORDER[(i + 2) % 5], WU_XING_ORDER[(i + 1) % 5]
        x1, y1 = coords[el]
        x2, y2 = coords[t_ke]
        ke_lines.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{"#C85A46" if counts[el] and counts[t_ke] else "#D1D5DB"}" stroke-width="{"2.2" if counts[el] and counts[t_ke] else "1.1"}" stroke-dasharray="4,3"/>')
        x3, y3 = coords[t_sh]
        sheng_lines.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x3:.1f}" y2="{y3:.1f}" stroke="{"#2E7D5B" if counts[el] and counts[t_sh] else "#CBD5E1"}" stroke-width="{"3.0" if counts[el] and counts[t_sh] else "1.4"}"/>')
        cnt, sw = counts[el], WU_XING_DATA[el]["swatch"]
        nodes.append(
            f'<g opacity="{"1.0" if cnt else "0.35"}">'
            f'<circle cx="{x1:.1f}" cy="{y1:.1f}" r="{25 if cnt else 21}" fill="{sw}" stroke="{"#111827" if cnt else "#CBD5E1"}" stroke-width="2.5"/>'
            f'<text x="{x1:.1f}" y="{y1 - 2:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="{ideal_text_color(sw)}">{el}</text>'
            f'<text x="{x1:.1f}" y="{y1 + 11:.1f}" text-anchor="middle" font-size="9" fill="{ideal_text_color(sw)}">{cnt} cor(es)</text></g>'
        )
    return clean_html(
        f"""
        <div style="display:flex; justify-content:center;">
          <svg viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" style="width:100%; max-width:300px; height:auto; background:#FAFAFA; border-radius:14px; border:1px solid #E5E7EB;">
            {''.join(ke_lines)}{''.join(sheng_lines)}{''.join(nodes)}
            <text x="12" y="{size - 10}" font-size="9.5" fill="#2E7D5B" font-weight="600">━━ Geração (Sheng)</text>
            <text x="{size - 115}" y="{size - 10}" font-size="9.5" fill="#C85A46" font-weight="600">┄┄ Controle (Ke)</text>
          </svg>
        </div>
        """
    )


def render_scene_preview_svg(hex_colors: List[str], mode: str, room_type: str, kelvin: int) -> str:
    """Gera 10 ilustrações arquitetônicas distintas (5 Interiores + 5 Exteriores/Jardins)."""
    sim = [apply_lighting_simulation(hx, kelvin) for hx in hex_colors]
    c_dom = sim[0]
    c_sec = sim[1] if len(sim) > 1 else sim[0]
    c_acc = sim[2] if len(sim) > 2 else c_sec
    c_ext = sim[3] if len(sim) > 3 else c_dom
    lamp = "#FFE7B3" if kelvin <= 3000 else ("#FFF5DC" if kelvin <= 4000 else "#F0F8FF")
    room_xml = room_type.replace("&", "&amp;")

    if room_type == "Dormitório / Suíte":
        body = (
            f'<rect x="0" y="0" width="520" height="152" fill="{c_dom}"/><rect x="0" y="0" width="520" height="15" fill="{c_ext}" opacity="0.9"/>'
            f'<rect x="130" y="6" width="260" height="3" rx="1.5" fill="{lamp}"/><rect x="0" y="152" width="520" height="68" fill="{c_sec}"/>'
            f'<line x1="0" y1="152" x2="520" y2="152" stroke="#222" stroke-opacity="0.18" stroke-width="1.5"/>'
            f'<rect x="125" y="168" width="270" height="30" rx="6" fill="{c_ext}" opacity="0.72" stroke="#222" stroke-opacity="0.12"/>'
            f'<rect x="26" y="32" width="78" height="86" rx="3" fill="#E8F1F5" stroke="#222" stroke-width="3"/><line x1="65" y1="32" x2="65" y2="118" stroke="#222" stroke-width="2"/>'
            f'<rect x="155" y="72" width="210" height="58" rx="6" fill="{c_acc}" stroke="#222" stroke-opacity="0.22"/>'
            f'<rect x="168" y="88" width="184" height="36" rx="6" fill="{c_ext}" stroke="#222" stroke-opacity="0.18"/>'
            f'<rect x="180" y="92" width="68" height="22" rx="5" fill="#F8F6F2" stroke="#222" stroke-opacity="0.18"/>'
            f'<rect x="272" y="92" width="68" height="22" rx="5" fill="#F8F6F2" stroke="#222" stroke-opacity="0.18"/>'
            f'<rect x="164" y="114" width="192" height="52" rx="6" fill="{c_sec}" stroke="#222" stroke-opacity="0.24"/>'
            f'<rect x="164" y="138" width="192" height="22" rx="3" fill="{c_acc}" opacity="0.92"/>'
            f'<rect x="172" y="166" width="10" height="10" rx="2" fill="#333"/><rect x="338" y="166" width="10" height="10" rx="2" fill="#333"/>'
            f'<rect x="118" y="128" width="38" height="38" rx="3" fill="{c_ext}" stroke="#222" stroke-opacity="0.25"/><rect x="133" y="116" width="8" height="12" fill="#444"/>'
            f'<polygon points="124,116 150,116 146,100 128,100" fill="{lamp}" stroke="#333" stroke-opacity="0.25"/>'
            f'<rect x="364" y="128" width="38" height="38" rx="3" fill="{c_ext}" stroke="#222" stroke-opacity="0.25"/><rect x="379" y="116" width="8" height="12" fill="#444"/>'
            f'<polygon points="370,116 396,116 392,100 374,100" fill="{lamp}" stroke="#333" stroke-opacity="0.25"/>'
            f'<rect x="434" y="34" width="60" height="124" rx="3" fill="{c_ext}" stroke="#222" stroke-opacity="0.28"/>'
            f'<rect x="440" y="40" width="48" height="112" rx="2" fill="#DCE8EE" opacity="0.65"/><line x1="448" y1="54" x2="478" y2="96" stroke="#FFF" stroke-width="2" opacity="0.65"/>'
        )
    elif room_type == "Cozinha / Área Gourmet":
        body = (
            f'<rect x="0" y="0" width="520" height="154" fill="{c_dom}"/><rect x="0" y="0" width="520" height="15" fill="{c_ext}" opacity="0.9"/>'
            f'<rect x="0" y="154" width="520" height="66" fill="{c_sec}"/><line x1="0" y1="154" x2="520" y2="154" stroke="#222" stroke-opacity="0.18" stroke-width="1.5"/>'
            f'<rect x="32" y="28" width="150" height="44" rx="2" fill="{c_sec}" stroke="#222" stroke-opacity="0.25"/>'
            f'<line x1="82" y1="28" x2="82" y2="72" stroke="#222" stroke-opacity="0.22"/><line x1="132" y1="28" x2="132" y2="72" stroke="#222" stroke-opacity="0.22"/>'
            f'<rect x="218" y="15" width="46" height="28" fill="#464A4D"/><polygon points="196,62 286,62 264,43 218,43" fill="#2E3235"/>'
            f'<rect x="304" y="28" width="110" height="44" rx="2" fill="{c_sec}" stroke="#222" stroke-opacity="0.25"/><line x1="359" y1="28" x2="359" y2="72" stroke="#222" stroke-opacity="0.22"/>'
            f'<rect x="32" y="72" width="382" height="36" fill="{c_ext}" opacity="0.78"/><rect x="32" y="72" width="382" height="3" fill="{lamp}" opacity="0.9"/>'
            f'<rect x="28" y="108" width="390" height="8" rx="1" fill="#F2F0EC" stroke="#222" stroke-opacity="0.22"/>'
            f'<rect x="32" y="116" width="382" height="48" fill="{c_sec}" stroke="#222" stroke-opacity="0.25"/>'
            f'<rect x="212" y="124" width="60" height="32" rx="3" fill="#232629"/><rect x="220" y="131" width="44" height="18" rx="2" fill="#495057"/>'
            f'<rect x="424" y="28" width="66" height="136" rx="4" fill="#D2D6D9" stroke="#222" stroke-opacity="0.28"/><line x1="424" y1="74" x2="490" y2="74" stroke="#222" stroke-opacity="0.22"/>'
            f'<line x1="165" y1="15" x2="165" y2="88" stroke="#222" stroke-width="1.5"/><polygon points="154,98 176,98 171,86 159,86" fill="{c_acc}"/><ellipse cx="165" cy="99" rx="7" ry="2.5" fill="{lamp}"/>'
            f'<line x1="330" y1="15" x2="330" y2="88" stroke="#222" stroke-width="1.5"/><polygon points="319,98 341,98 336,86 324,86" fill="{c_acc}"/><ellipse cx="330" cy="99" rx="7" ry="2.5" fill="{lamp}"/>'
            f'<rect x="115" y="146" width="248" height="8" rx="2" fill="{c_ext}" stroke="#222" stroke-opacity="0.25"/><rect x="122" y="154" width="234" height="36" fill="{c_acc}" stroke="#222" stroke-opacity="0.25"/>'
            f'<rect x="150" y="168" width="32" height="10" rx="3" fill="{c_sec}"/><line x1="158" y1="178" x2="156" y2="196" stroke="#222" stroke-width="2"/><line x1="174" y1="178" x2="176" y2="196" stroke="#222" stroke-width="2"/>'
            f'<rect x="292" y="168" width="32" height="10" rx="3" fill="{c_sec}"/><line x1="300" y1="178" x2="298" y2="196" stroke="#222" stroke-width="2"/><line x1="316" y1="178" x2="318" y2="196" stroke="#222" stroke-width="2"/>'
        )
    elif room_type == "Banheiro / Spa":
        body = (
            f'<rect x="0" y="0" width="520" height="156" fill="{c_dom}"/><rect x="0" y="0" width="520" height="14" fill="{c_ext}" opacity="0.9"/>'
            f'<rect x="0" y="156" width="520" height="64" fill="{c_sec}"/><line x1="0" y1="156" x2="520" y2="156" stroke="#222" stroke-opacity="0.18" stroke-width="1.5"/>'
            f'<rect x="28" y="20" width="166" height="144" fill="{c_ext}" opacity="0.45"/>'
            f'<line x1="62" y1="20" x2="62" y2="164" stroke="#222" stroke-opacity="0.12"/><line x1="96" y1="20" x2="96" y2="164" stroke="#222" stroke-opacity="0.12"/>'
            f'<line x1="130" y1="20" x2="130" y2="164" stroke="#222" stroke-opacity="0.12"/><line x1="164" y1="20" x2="164" y2="164" stroke="#222" stroke-opacity="0.12"/>'
            f'<rect x="92" y="28" width="30" height="5" rx="2" fill="#2B2E30"/><line x1="107" y1="14" x2="107" y2="28" stroke="#2B2E30" stroke-width="3"/>'
            f'<line x1="98" y1="38" x2="95" y2="62" stroke="#9AC2D4" stroke-width="1.5" stroke-dasharray="3,3"/><line x1="107" y1="38" x2="107" y2="68" stroke="#9AC2D4" stroke-width="1.5" stroke-dasharray="3,3"/><line x1="116" y1="38" x2="119" y2="62" stroke="#9AC2D4" stroke-width="1.5" stroke-dasharray="3,3"/>'
            f'<rect x="28" y="20" width="166" height="144" fill="#CBE3EE" fill-opacity="0.22" stroke="#232629" stroke-width="3"/>'
            f'<circle cx="305" cy="68" r="34" fill="{lamp}" opacity="0.55"/><circle cx="305" cy="68" r="30" fill="#DCE9EF" stroke="#232629" stroke-width="2.5"/>'
            f'<line x1="288" y1="54" x2="314" y2="82" stroke="#FFF" stroke-width="2.5" opacity="0.65"/>'
            f'<rect x="234" y="114" width="144" height="8" rx="1.5" fill="#F5F3EE" stroke="#222" stroke-opacity="0.22"/>'
            f'<rect x="282" y="102" width="46" height="12" rx="4" fill="#FFF" stroke="#222" stroke-opacity="0.25"/><rect x="303" y="92" width="4" height="12" fill="#333"/>'
            f'<rect x="240" y="122" width="132" height="40" rx="2" fill="{c_acc}" stroke="#222" stroke-opacity="0.24"/><line x1="306" y1="122" x2="306" y2="162" stroke="#222" stroke-opacity="0.24"/>'
            f'<rect x="404" y="114" width="38" height="30" rx="4" fill="{c_ext}" stroke="#222" stroke-opacity="0.22"/><rect x="404" y="114" width="38" height="6" rx="2" fill="#232629"/>'
            f'<rect x="456" y="130" width="32" height="34" rx="4" fill="{c_acc}"/><ellipse cx="472" cy="112" rx="18" ry="22" fill="#4D774E"/><ellipse cx="460" cy="120" rx="10" ry="13" fill="#638E5F"/>'
        )
    elif room_type == "Escritório / Estúdio":
        body = (
            f'<rect x="0" y="0" width="520" height="152" fill="{c_dom}"/><rect x="0" y="0" width="520" height="14" fill="{c_ext}" opacity="0.9"/>'
            f'<rect x="90" y="5" width="340" height="3" rx="1.5" fill="{lamp}"/><rect x="0" y="152" width="520" height="68" fill="{c_sec}"/>'
            f'<line x1="0" y1="152" x2="520" y2="152" stroke="#222" stroke-opacity="0.18" stroke-width="1.5"/>'
            f'<rect x="28" y="30" width="110" height="90" rx="3" fill="#E8F1F5" stroke="#222" stroke-width="3.5"/><line x1="83" y1="30" x2="83" y2="120" stroke="#222" stroke-width="2.5"/>'
            f'<rect x="374" y="28" width="116" height="128" rx="3" fill="{c_ext}" stroke="#222" stroke-opacity="0.28"/>'
            f'<line x1="374" y1="60" x2="490" y2="60" stroke="#222" stroke-opacity="0.28" stroke-width="2"/><line x1="374" y1="92" x2="490" y2="92" stroke="#222" stroke-opacity="0.28" stroke-width="2"/><line x1="374" y1="124" x2="490" y2="124" stroke="#222" stroke-opacity="0.28" stroke-width="2"/>'
            f'<rect x="384" y="38" width="12" height="22" fill="{c_acc}"/><rect x="398" y="42" width="10" height="18" fill="{c_sec}"/><rect x="410" y="36" width="12" height="24" fill="{c_dom}"/>'
            f'<rect x="444" y="72" width="34" height="20" rx="2" fill="{c_acc}" opacity="0.88"/><circle cx="404" cy="112" r="10" fill="#4E7852"/><rect x="397" y="114" width="14" height="10" rx="2" fill="{c_acc}"/>'
            f'<rect x="160" y="114" width="190" height="8" rx="2" fill="{c_ext}" stroke="#222" stroke-opacity="0.25"/><rect x="168" y="122" width="7" height="44" fill="#2B2E30"/><rect x="335" y="122" width="7" height="44" fill="#2B2E30"/>'
            f'<rect x="214" y="66" width="84" height="40" rx="3" fill="#202427" stroke="#111" stroke-width="2"/><rect x="219" y="71" width="74" height="30" rx="1" fill="#DDE8EE"/>'
            f'<rect x="252" y="106" width="8" height="8" fill="#333"/><rect x="242" y="112" width="28" height="3" rx="1" fill="#333"/>'
            f'<line x1="186" y1="114" x2="180" y2="86" stroke="#222" stroke-width="2"/><line x1="180" y1="86" x2="196" y2="78" stroke="#222" stroke-width="2"/><circle cx="198" cy="80" r="6" fill="{lamp}" stroke="#333" stroke-opacity="0.3"/>'
            f'<rect x="234" y="126" width="44" height="32" rx="7" fill="{c_acc}" stroke="#222" stroke-opacity="0.28"/><rect x="230" y="152" width="52" height="10" rx="4" fill="{c_acc}" stroke="#222" stroke-opacity="0.28"/>'
            f'<line x1="256" y1="162" x2="256" y2="178" stroke="#222" stroke-width="3"/><line x1="238" y1="178" x2="274" y2="178" stroke="#222" stroke-width="3"/>'
        )
    elif mode == "Interior":
        # Sala de Estar / Living
        body = (
            f'<rect x="0" y="0" width="520" height="150" fill="{c_dom}"/><rect x="0" y="0" width="520" height="16" fill="{c_ext}" opacity="0.88"/>'
            f'<polygon points="0,150 520,150 520,220 0,220" fill="{c_sec}"/><line x1="0" y1="150" x2="520" y2="150" stroke="#222" stroke-opacity="0.18" stroke-width="1.5"/>'
            f'<rect x="36" y="34" width="128" height="92" rx="3" fill="#E8F1F5" stroke="#222" stroke-width="4"/><line x1="100" y1="34" x2="100" y2="126" stroke="#222" stroke-width="3"/>'
            f'<rect x="208" y="36" width="104" height="62" rx="2" fill="{c_ext}" stroke="#333" stroke-width="2"/><circle cx="260" cy="67" r="18" fill="{c_acc}"/>'
            f'<rect x="186" y="114" width="170" height="48" rx="8" fill="{c_sec}" stroke="#222" stroke-opacity="0.25"/><rect x="196" y="102" width="150" height="24" rx="6" fill="{c_sec}" stroke="#222" stroke-opacity="0.25"/>'
            f'<rect x="206" y="112" width="28" height="22" rx="4" fill="{c_acc}"/><rect x="308" y="112" width="28" height="22" rx="4" fill="{c_acc}"/>'
            f'<rect x="415" y="132" width="34" height="34" rx="4" fill="{c_acc}"/><ellipse cx="432" cy="112" rx="20" ry="24" fill="#4D774E"/><ellipse cx="418" cy="120" rx="12" ry="15" fill="#638E5F"/>'
        )
    elif room_type == "Jardim Tropical / Contemporâneo":
        body = (
            f'<rect x="0" y="0" width="520" height="118" fill="#DCEAF2"/><rect x="0" y="118" width="520" height="102" fill="{c_sec}"/>'
            f'<rect x="0" y="74" width="520" height="46" fill="{c_dom}" stroke="#222" stroke-opacity="0.14"/><rect x="188" y="118" width="144" height="102" fill="#4F794D" opacity="0.22"/>'
            f'<ellipse cx="260" cy="138" rx="34" ry="8" fill="{c_ext}" stroke="#222" stroke-opacity="0.18"/><ellipse cx="242" cy="162" rx="42" ry="10" fill="{c_ext}" stroke="#222" stroke-opacity="0.18"/>'
            f'<ellipse cx="272" cy="190" rx="52" ry="12" fill="{c_ext}" stroke="#222" stroke-opacity="0.18"/>'
            f'<rect x="78" y="64" width="10" height="72" fill="#6E5239"/><ellipse cx="58" cy="54" rx="34" ry="12" transform="rotate(-20 58 54)" fill="#3F6E43"/>'
            f'<ellipse cx="106" cy="52" rx="34" ry="12" transform="rotate(18 106 52)" fill="#4D7D4E"/><ellipse cx="83" cy="40" rx="28" ry="10" fill="#5D8C5A"/>'
            f'<circle cx="54" cy="136" r="28" fill="#4B744B"/><circle cx="96" cy="144" r="22" fill="#648D5C"/><circle cx="132" cy="148" r="14" fill="{c_acc}"/>'
            f'<circle cx="428" cy="108" r="38" fill="#3F6942"/><circle cx="468" cy="126" r="30" fill="#588454"/><circle cx="384" cy="138" r="24" fill="#6C9562"/>'
            f'<circle cx="366" cy="154" r="11" fill="{c_acc}"/><circle cx="386" cy="160" r="9" fill="{c_acc}" opacity="0.9"/>'
            f'<rect x="330" y="96" width="84" height="10" rx="2" fill="{c_acc}"/><rect x="338" y="106" width="6" height="16" fill="#444"/><rect x="400" y="106" width="6" height="16" fill="#444"/>'
        )
    elif room_type == "Jardim Zen / Mineral":
        body = (
            f'<rect x="0" y="0" width="520" height="106" fill="#E3ECF0"/><rect x="0" y="60" width="520" height="48" fill="{c_dom}"/><rect x="0" y="108" width="520" height="112" fill="{c_ext}"/>'
            f'<path d="M 0 128 Q 130 118 260 128 T 520 128" fill="none" stroke="#666" stroke-opacity="0.28" stroke-width="1.5"/>'
            f'<path d="M 0 144 Q 130 134 260 144 T 520 144" fill="none" stroke="#666" stroke-opacity="0.28" stroke-width="1.5"/>'
            f'<path d="M 0 160 Q 130 150 260 160 T 520 160" fill="none" stroke="#666" stroke-opacity="0.28" stroke-width="1.5"/>'
            f'<path d="M 0 176 Q 130 166 260 176 T 520 176" fill="none" stroke="#666" stroke-opacity="0.28" stroke-width="1.5"/>'
            f'<rect x="42" y="24" width="6" height="90" fill="#547952"/><rect x="56" y="30" width="5" height="84" fill="#688E62"/><rect x="69" y="20" width="6" height="94" fill="#486B46"/>'
            f'<ellipse cx="48" cy="42" rx="18" ry="6" fill="#5D8458"/><ellipse cx="76" cy="36" rx="18" ry="6" fill="#6E9567"/>'
            f'<ellipse cx="186" cy="148" rx="44" ry="22" fill="{c_sec}" stroke="#222" stroke-opacity="0.25"/><ellipse cx="232" cy="156" rx="22" ry="12" fill="{c_acc}" stroke="#222" stroke-opacity="0.25"/>'
            f'<ellipse cx="152" cy="158" rx="18" ry="10" fill="{c_sec}" opacity="0.85"/>'
            f'<rect x="386" y="138" width="22" height="20" rx="2" fill="{c_sec}"/><rect x="392" y="114" width="10" height="24" fill="{c_sec}"/>'
            f'<rect x="386" y="102" width="22" height="14" rx="2" fill="{lamp}" stroke="#444" stroke-width="1.5"/><polygon points="376,102 418,102 397,88" fill="{c_acc}"/>'
            f'<rect x="0" y="198" width="520" height="22" fill="{c_acc}" opacity="0.88"/>'
        )
    elif room_type == "Área de Piscina / Lazer":
        body = (
            f'<rect x="0" y="0" width="520" height="108" fill="#D9ECF5"/><rect x="0" y="108" width="520" height="112" fill="{c_dom}"/>'
            f'<rect x="30" y="42" width="170" height="72" fill="{c_ext}" stroke="#222" stroke-opacity="0.16"/><rect x="24" y="34" width="184" height="10" fill="{c_acc}"/>'
            f'<line x1="48" y1="44" x2="48" y2="114" stroke="{c_acc}" stroke-width="5"/><line x1="184" y1="44" x2="184" y2="114" stroke="{c_acc}" stroke-width="5"/>'
            f'<polygon points="150,136 476,136 498,196 116,196" fill="#4BA3BF" stroke="#FFF" stroke-width="4"/>'
            f'<line x1="176" y1="154" x2="270" y2="154" stroke="#FFF" stroke-opacity="0.5" stroke-width="2"/><line x1="310" y1="172" x2="440" y2="172" stroke="#FFF" stroke-opacity="0.45" stroke-width="2"/>'
            f'<rect x="44" y="132" width="60" height="10" rx="3" fill="{c_sec}"/><polygon points="44,132 58,118 66,120 52,132" fill="{c_sec}"/><rect x="52" y="128" width="14" height="6" rx="2" fill="{c_acc}"/>'
            f'<rect x="34" y="160" width="60" height="10" rx="3" fill="{c_sec}"/><polygon points="34,160 48,146 56,148 42,160" fill="{c_sec}"/><rect x="42" y="156" width="14" height="6" rx="2" fill="{c_acc}"/>'
            f'<line x1="258" y1="74" x2="258" y2="124" stroke="#444" stroke-width="2.5"/><polygon points="214,82 302,82 258,56" fill="{c_acc}"/>'
            f'<circle cx="446" cy="96" r="32" fill="#4A774B"/><circle cx="480" cy="110" r="24" fill="#638E5C"/><rect x="442" y="114" width="8" height="18" fill="#5D4433"/>'
        )
    elif room_type == "Varanda / Pátio Integrado":
        body = (
            f'<rect x="0" y="0" width="520" height="148" fill="{c_dom}"/><rect x="0" y="0" width="520" height="24" fill="{c_acc}" opacity="0.92"/>'
            f'<line x1="65" y1="0" x2="65" y2="24" stroke="#222" stroke-opacity="0.22" stroke-width="2"/><line x1="130" y1="0" x2="130" y2="24" stroke="#222" stroke-opacity="0.22" stroke-width="2"/>'
            f'<line x1="195" y1="0" x2="195" y2="24" stroke="#222" stroke-opacity="0.22" stroke-width="2"/><line x1="260" y1="0" x2="260" y2="24" stroke="#222" stroke-opacity="0.22" stroke-width="2"/>'
            f'<line x1="325" y1="0" x2="325" y2="24" stroke="#222" stroke-opacity="0.22" stroke-width="2"/><line x1="390" y1="0" x2="390" y2="24" stroke="#222" stroke-opacity="0.22" stroke-width="2"/>'
            f'<rect x="0" y="148" width="520" height="72" fill="{c_sec}"/><line x1="0" y1="148" x2="520" y2="148" stroke="#222" stroke-opacity="0.18" stroke-width="1.5"/>'
            f'<rect x="30" y="32" width="186" height="116" fill="#DCEAF2" stroke="#202427" stroke-width="4"/><line x1="92" y1="32" x2="92" y2="148" stroke="#202427" stroke-width="3"/><line x1="154" y1="32" x2="154" y2="148" stroke="#202427" stroke-width="3"/>'
            f'<circle cx="72" cy="116" r="24" fill="#527C52" opacity="0.72"/><circle cx="176" cy="110" r="28" fill="#638E5F" opacity="0.72"/>'
            f'<line x1="322" y1="24" x2="322" y2="66" stroke="#222" stroke-width="1.5"/><ellipse cx="322" cy="70" rx="18" ry="8" fill="{lamp}" stroke="#333" stroke-opacity="0.25"/>'
            f'<rect x="256" y="114" width="132" height="8" rx="2" fill="{c_ext}" stroke="#222" stroke-opacity="0.25"/><line x1="270" y1="122" x2="270" y2="164" stroke="#222" stroke-width="3"/><line x1="374" y1="122" x2="374" y2="164" stroke="#222" stroke-width="3"/>'
            f'<rect x="234" y="126" width="22" height="24" rx="4" fill="{c_acc}"/><rect x="388" y="126" width="22" height="24" rx="4" fill="{c_acc}"/>'
            f'<rect x="434" y="126" width="60" height="34" rx="3" fill="{c_ext}" stroke="#222" stroke-opacity="0.24"/><circle cx="450" cy="112" r="18" fill="#4A774B"/><circle cx="476" cy="110" r="20" fill="#628E5B"/>'
        )
    else:
        # Fachada Residencial
        body = (
            f'<rect x="0" y="0" width="520" height="125" fill="#DCEAF2"/><rect x="0" y="125" width="520" height="95" fill="{c_sec}"/>'
            f'<rect x="75" y="42" width="250" height="108" fill="{c_dom}" stroke="#222" stroke-opacity="0.15"/><rect x="65" y="36" width="270" height="14" fill="{c_ext}"/>'
            f'<rect x="108" y="66" width="112" height="84" fill="#2A3942" stroke="#181818" stroke-width="3"/><rect x="114" y="72" width="48" height="72" fill="#8FB3C4" opacity="0.55"/><rect x="166" y="72" width="48" height="72" fill="#8FB3C4" opacity="0.45"/>'
            f'<rect x="242" y="66" width="62" height="84" fill="{c_acc}"/><polygon points="140,150 205,150 245,220 100,220" fill="{c_ext}" opacity="0.9"/>'
            f'<circle cx="408" cy="112" r="38" fill="#4B744B"/><circle cx="448" cy="126" r="28" fill="#658D5B"/><rect x="404" y="144" width="10" height="32" fill="#5D4433"/>'
            f'<ellipse cx="44" cy="144" rx="28" ry="18" fill="#527C52"/><circle cx="366" cy="158" r="14" fill="{c_acc}"/><circle cx="384" cy="166" r="10" fill="{c_acc}" opacity="0.85"/>'
        )

    return clean_html(
        f"""
        <svg viewBox="0 0 520 220" xmlns="http://www.w3.org/2000/svg" style="width:100%; height:auto; border-radius:14px; border:1px solid #E5E7EB; display:block;">
          {body}
          <rect x="10" y="191" width="322" height="21" rx="6" fill="rgba(17,24,39,0.72)"/>
          <text x="20" y="205" font-size="10.5" font-weight="600" fill="#F9FAFB">{room_xml} • Iluminação {kelvin}K</text>
        </svg>
        """
    )


def render_palette_cards(palette_items: List[Dict], kelvin: int):
    goethe_pcts = goethe_area_proportions([p["hex"] for p in palette_items])
    cards_html = []
    for idx, item in enumerate(palette_items):
        hx = item["hex"]
        sim_hx = apply_lighting_simulation(hx, kelvin)
        rgb = hex_to_rgb(hx)
        cmyk = rgb_to_cmyk(rgb)
        L, C, H = rgb_to_oklch(rgb)
        lrv = lrv_percent(rgb)
        el = classify_color_wuxing(hx)
        txt = ideal_text_color(sim_hx)
        label = item.get("nome") or item.get("role", f"Cor {idx + 1}")
        cards_html.append(
            f"""
            <div class="swatch-card">
              <div class="swatch-top" style="background:{sim_hx}; color:{txt};">
                <div style="font-size:11.5px; font-weight:700; opacity:0.93;">{idx + 1}. {label}</div>
                <div>
                  <div style="font-size:15px; font-weight:800; letter-spacing:0.4px;">{hx}</div>
                  <div style="font-size:11px; opacity:0.88;">{WU_XING_DATA[el]['emoji']} {el} • LRV {lrv:.0f}%</div>
                </div>
              </div>
              <div class="swatch-meta">
                <b>Área Goethe:</b> {goethe_pcts[idx]}%<br/>
                <b>RGB:</b> {rgb[0]}, {rgb[1]}, {rgb[2]}<br/>
                <b>CMYK:</b> {cmyk[0]}/{cmyk[1]}/{cmyk[2]}/{cmyk[3]}<br/>
                <b>OKLCH:</b> {L:.2f} / {C:.3f} / {H:.0f}°
              </div>
            </div>
            """
        )
    st.markdown(clean_html(f'<div class="palette-grid">{"".join(cards_html)}</div>'), unsafe_allow_html=True)


def render_validation_panel(hex_colors: List[str], wx_analysis: Dict, project_mode: str, room_type: str):
    val = validate_palette_metrics(hex_colors, wx_analysis, project_mode, room_type)
    badge_styles = {
        "Ideal": "background:#15803D; color:#FFFFFF;",
        "Adequado": "background:#0369A1; color:#FFFFFF;",
        "Atenção": "background:#B45309; color:#FFFFFF;",
    }
    cards = []
    for key in ("lrv", "wcag", "wuxing"):
        it = val[key]
        extra_html = f'<div class="val-desc" style="margin-top:5px; opacity:0.82;"><i>{it["extra"]}</i></div>' if it["extra"] else ""
        cards.append(
            f"""
            <div class="val-card">
              <div class="val-head">
                <div class="val-title">{it['label']}</div>
                <div class="val-badge" style="{badge_styles[it['status']]}">{it['status']}</div>
              </div>
              <div class="val-value">{it['value_str']}</div>
              <div class="val-range">{it['band']}</div>
              <div class="val-desc">{it['desc']}</div>
              {extra_html}
            </div>
            """
        )
    st.markdown("##### ✅ Validação Técnica da Paleta")
    st.markdown(clean_html(f'<div class="val-grid">{"".join(cards)}</div>'), unsafe_allow_html=True)

    with st.expander("📋 Consultar tabela completa das faixas de referência (LRV, WCAG e Wu Xing)", expanded=False):
        st.markdown(
            """
            **1. LRV Médio (Índice de Refletância Luminosa)**
            - **Abaixo de 25% (Yin intenso):** ambientes fechados, intimistas ou cênicos (home theater, lavabo, adega); exigem reforço de luz artificial.
            - **25% a 45% (Equilíbrio acolhedor):** geralmente ideal para salas de estar, dormitórios, varandas sombreadas e jardins.
            - **45% a 65% (Luminoso e versátil):** faixa mais segura para ambientes integrados, cozinhas, escritórios e fachadas ensolaradas.
            - **Acima de 65% (Yang elevado):** ideal para espaços pequenos ou fachadas sob sol forte; equilibre com texturas naturais.
            - *Fachadas ao sol:* mantenha o **LRV individual da cor dominante acima de 45%** para reduzir carga térmica e dilatação.

            **2. Máx. WCAG (Contraste Máximo na Paleta)**
            - **Abaixo de 2.5:1:** contraste muito baixo (*ton sur ton*); exige riqueza de texturas para não parecer chapado.
            - **3.0:1 a 4.5:1:** contraste suave e repousante (dormitórios, spas, áreas de relaxamento).
            - **4.5:1 a 7.5:1 (Faixa ideal geral):** leitura nítida de volumes e planos sem fadiga visual.
            - **7.5:1 a 12.0:1:** contraste marcante e contemporâneo (esquadrias pretas/basalto em 10%–20% da área).
            - **Acima de 13.0:1:** contraste extremo; suavize com luz quente (2700K–3000K) ou materiais orgânicos.

            **3. Wu Xing (Elementos Presentes: x / 5)**
            - **1 / 5:** foco único; introduza outros elementos via materiais físicos (plantas, pedra, madeira, metais).
            - **2 / 5 a 3 / 5:** ideal para ambientes específicos (quartos, escritórios, banheiros) com unidade visual limpa.
            - **3 / 5 a 4 / 5:** faixa mais equilibrada para áreas sociais, varandas e jardins.
            - **5 / 5:** completo em teoria; deixe 1 ou 2 elementos apenas em detalhes sutis (luz quente, vegetação) para não carregar.
            """
        )


def render_missing_elements_guidance(wx_analysis: Dict, mode: str):
    mediators = wx_analysis.get("mediators", [])
    if not mediators:
        return
    key_mat = "materiais_interior" if mode == "Interior" else "materiais_exterior"
    titulo_modo = "Interiores" if mode == "Interior" else "Exteriores / Jardins"
    for med in mediators:
        el = med["element"]
        info = WU_XING_DATA[el]
        mats_li = "".join(f"<li>{m}</li>" for m in info[key_mat])
        dot = f'<span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:{info["swatch"]};vertical-align:middle;margin-right:6px;border:1px solid rgba(0,0,0,0.25);"></span>'
        st.markdown(
            clean_html(
                f"""
                <div class="missing-box">
                  <div class="missing-title">⚠️ {med['headline']}</div>
                  <div class="missing-sub">{med['why']}</div>
                  <div style="font-size:12.5px; font-weight:700; margin-bottom:5px;">{dot}Exemplos de materiais naturais de {el} ({info['hanzi']}) para {titulo_modo}:</div>
                  <ul class="missing-list">{mats_li}</ul>
                  <div class="missing-meta"><b>Cores-chave:</b> {info['cores_chave']} | <b>Formas:</b> {info['formas']} | <b>Baguá:</b> {info['direcao']}</div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )


def render_material_recommendations(elements: List[str], mode: str):
    unique_els = list(dict.fromkeys(elements))
    key_mat = "materiais_interior" if mode == "Interior" else "materiais_exterior"
    titulo_modo = "Interiores" if mode == "Interior" else "Exteriores e Jardins"
    st.markdown(f"#### 🧱 Materiais Naturais dos Elementos Ativos — **{titulo_modo}**")
    for idx, el in enumerate(unique_els):
        info = WU_XING_DATA[el]
        with st.expander(f"{info['emoji']} {el} — {info['hanzi']} | {info['energia']}", expanded=(idx == 0)):
            st.markdown("**Materiais recomendados:**")
            for m in info[key_mat]:
                st.markdown(f"- {m}")
            st.caption(f"**Formas:** {info['formas']}  \n**Baguá:** {info['direcao']} • **Polaridade:** {info['yin_yang']}")


# =============================================================================
# 5. EXPORTAÇÃO EM MARKDOWN & PDF EDITORIAL (REPORTLAB)
# =============================================================================
def build_export_markdown(
    title: str, palette_items: List[Dict], mode: str, room_type: str, kelvin: int, extra_notes: Optional[Dict[str, str]] = None
) -> str:
    hexes = [p["hex"] for p in palette_items]
    goethe = goethe_area_proportions(hexes)
    wx = analyze_wuxing_balance(hexes)
    val = validate_palette_metrics(hexes, wx, mode, room_type)
    lines = [
        f"# Memorial Cromático & Feng Shui — {title}",
        f"- **Aplicação:** {mode} — {room_type} | **Iluminação:** {kelvin}K",
        f"- **Equilíbrio Yin/Yang:** {wx['yin_yang']} (LRV médio: {wx['avg_lrv']}%)",
        "",
        "## 1. Paleta & Dados Matemáticos",
        "| # | Papel / Nome | HEX | RGB | CMYK | OKLCH (L, C, H) | LRV (%) | Área Goethe | Elemento |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for i, item in enumerate(palette_items):
        hx = item["hex"]
        rgb = hex_to_rgb(hx)
        cmyk = rgb_to_cmyk(rgb)
        L, C, H = rgb_to_oklch(rgb)
        name = item.get("nome") or item.get("role", f"Cor {i + 1}")
        lines.append(f"| {i+1} | {name} | `{hx}` | {rgb} | {cmyk} | ({L:.2f}, {C:.3f}, {H:.0f}°) | {lrv_percent(rgb):.1f}% | {goethe[i]}% | {classify_color_wuxing(hx)} |")

    lines += [
        "",
        "## 2. Validação Técnica (LRV, Máx. WCAG e Wu Xing)",
        f"- **LRV Médio ({val['lrv']['value_str']} — {val['lrv']['status']}):** {val['lrv']['band']}. {val['lrv']['desc']} {val['lrv']['extra']}",
        f"- **Máx. WCAG ({val['wcag']['value_str']} — {val['wcag']['status']}):** {val['wcag']['band']}. {val['wcag']['desc']}",
        f"- **Wu Xing ({val['wuxing']['value_str']} — {val['wuxing']['status']}):** {val['wuxing']['band']}. {val['wuxing']['desc']}",
    ]
    if extra_notes:
        lines += ["", "## 3. Diretrizes de Aplicação"] + [f"- **{k}:** {v}" for k, v in extra_notes.items()]

    key_mat = "materiais_interior" if mode == "Interior" else "materiais_exterior"
    lines += [
        "",
        "## 4. Diagnóstico Feng Shui (Wu Xing)",
        f"- **Elementos presentes:** {', '.join(wx['present'])}",
        f"- **Geração (Sheng):** {', '.join(wx['sheng_pairs']) or 'Nenhuma'} | **Controle (Ke):** {', '.join(wx['ke_pairs']) or 'Nenhuma'}",
    ]
    if wx["mediators"]:
        lines += ["", "### Materiais Faltantes / Elementos Mediadores a Introduzir"]
        for med in wx["mediators"]:
            lines.append(f"- **{med['headline']}** ({med['why']})")
            lines.extend(f"  - {m}" for m in WU_XING_DATA[med["element"]][key_mat])

    lines += ["", f"## 5. Materiais Naturais dos Elementos Ativos ({mode})"]
    for el in wx["present"]:
        lines.append(f"### {el} ({WU_XING_DATA[el]['hanzi']})")
        lines.extend(f"- {m}" for m in WU_XING_DATA[el][key_mat])
    return "\n".join(lines)


def pdf_safe_text(text: str) -> str:
    rep = {"→": "->", "⊣": "x (controla)", "•": "|", "—": "-", "–": "-", "ΔE₀₀": "Delta E00", "ΔE": "Delta E", "φ": "phi", "≈": "~", "≥": ">=", "≤": "<="}
    out = str(text)
    for src, dst in rep.items():
        out = out.replace(src, dst)
    out = re.sub(r"\s{2,}", " ", out.encode("latin-1", errors="ignore").decode("latin-1")).strip()
    return out.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


if REPORTLAB_AVAILABLE:

    class ProportionBarFlowable(Flowable):
        def __init__(self, hex_colors: List[str], pcts: List[float], width: float, height: float = 8.5 * mm):
            super().__init__()
            self.hex_colors, self.pcts, self.width, self.height = hex_colors, pcts, width, height

        def wrap(self, availWidth, availHeight):
            self.width = min(self.width, availWidth)
            return self.width, self.height

        def draw(self):
            c, total, x = self.canv, sum(self.pcts) or 100.0, 0.0
            for hx, pct in zip(self.hex_colors, self.pcts):
                seg_w = (pct / total) * self.width
                c.setFillColor(colors.HexColor(hx))
                c.setStrokeColor(colors.white)
                c.setLineWidth(0.8)
                c.rect(x, 0, seg_w, self.height, stroke=1, fill=1)
                if seg_w >= 18 * mm:
                    c.setFillColor(colors.HexColor(ideal_text_color(hx)))
                    c.setFont("Helvetica-Bold", 7.5)
                    c.drawCentredString(x + seg_w / 2.0, self.height / 2.0 - 2.5, f"{pct:.1f}%")
                x += seg_w
            c.setStrokeColor(colors.HexColor("#D6CFC4"))
            c.setLineWidth(0.6)
            c.rect(0, 0, self.width, self.height, stroke=1, fill=0)

    class PaletteAccentStripe(Flowable):
        def __init__(self, hex_colors: List[str], width: float, height: float = 3.2 * mm):
            super().__init__()
            self.hex_colors, self.width, self.height = hex_colors, width, height

        def wrap(self, availWidth, availHeight):
            self.width = min(self.width, availWidth)
            return self.width, self.height

        def draw(self):
            seg_w = self.width / max(len(self.hex_colors), 1)
            for i, hx in enumerate(self.hex_colors):
                self.canv.setFillColor(colors.HexColor(hx))
                self.canv.rect(i * seg_w, 0, seg_w, self.height, stroke=0, fill=1)


def build_export_pdf(
    title: str, subtitle: str, palette_items: List[Dict], mode: str, room_type: str, kelvin: int, extra_notes: Optional[Dict[str, str]] = None
) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    page_w, page_h = A4
    mx, mt, mb = 16 * mm, 18 * mm, 17 * mm
    cw = page_w - 2 * mx

    hexes = [p["hex"] for p in palette_items]
    sim_hexes = [apply_lighting_simulation(hx, kelvin) for hx in hexes]
    goethe = goethe_area_proportions(hexes)
    wx = analyze_wuxing_balance(hexes)
    val = validate_palette_metrics(hexes, wx, mode, room_type)

    col_paper, col_card = colors.HexColor("#FAF7F2"), colors.HexColor("#F3EEE6")
    col_ink, col_muted, col_line = colors.HexColor("#232422"), colors.HexColor("#5E5C56"), colors.HexColor("#DDD5C9")
    accent_hex = sorted(hexes, key=lambda h: relative_luminance(hex_to_rgb(h)))[0] if hexes else "#3E5245"
    col_accent = colors.HexColor("#3B4A41" if relative_luminance(hex_to_rgb(accent_hex)) > 0.42 else accent_hex)

    st_kicker = ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=7.5, leading=10, textColor=colors.HexColor("#EAE3D7"))
    st_title = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=15.5, leading=19.5, textColor=colors.white)
    st_sub = ParagraphStyle("s", fontName="Helvetica", fontSize=9, leading=12.5, textColor=colors.HexColor("#F2ECE3"))
    st_h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=col_accent, spaceBefore=8, spaceAfter=4)
    st_body = ParagraphStyle("b", fontName="Helvetica", fontSize=8.8, leading=12.4, textColor=col_ink)
    st_small = ParagraphStyle("sm", fontName="Helvetica", fontSize=7.8, leading=10.8, textColor=col_muted)
    st_bullet = ParagraphStyle("bl", fontName="Helvetica", fontSize=8.5, leading=11.8, textColor=col_ink, leftIndent=10, firstLineIndent=-7, spaceAfter=2.2)
    st_th = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=7.6, leading=9.6, textColor=colors.white, alignment=TA_CENTER)
    st_tc = ParagraphStyle("tc", fontName="Helvetica", fontSize=7.6, leading=9.8, textColor=col_ink, alignment=TA_CENTER)
    st_tl = ParagraphStyle("tl", fontName="Helvetica", fontSize=7.6, leading=9.8, textColor=col_ink, alignment=TA_LEFT)

    def draw_chrome(canvas, doc_obj):
        canvas.saveState()
        canvas.setFillColor(col_paper)
        canvas.rect(0, 0, page_w, page_h, stroke=0, fill=1)
        canvas.setFillColor(colors.white)
        canvas.rect(mx - 4 * mm, mb - 3 * mm, cw + 8 * mm, page_h - mt - mb + 6 * mm, stroke=0, fill=1)
        canvas.setStrokeColor(col_line)
        canvas.setLineWidth(0.6)
        canvas.line(mx, mb - 5 * mm, page_w - mx, mb - 5 * mm)
        canvas.setFont("Helvetica", 7.3)
        canvas.setFillColor(col_muted)
        canvas.drawString(mx, mb - 9.5 * mm, pdf_safe_text(f"Estudo Cromático & Feng Shui | {mode} - {room_type} ({kelvin}K)"))
        canvas.drawRightString(page_w - mx, mb - 9.5 * mm, f"Página {doc_obj.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=mx, rightMargin=mx, topMargin=mt, bottomMargin=mb, title=pdf_safe_text(title))
    story = []

    kicker = "APRESENTAÇÃO DE DESIGN DE INTERIORES" if mode == "Interior" else "APRESENTAÇÃO DE EXTERIORES &amp; PAISAGISMO"
    hdr = Table(
        [[Paragraph(kicker, st_kicker)], [Paragraph(pdf_safe_text(title), st_title)], [Paragraph(pdf_safe_text(f"{subtitle} | {mode} - {room_type} | Luz: {kelvin}K"), st_sub)]],
        colWidths=[cw],
    )
    hdr.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), col_accent), ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (0, 0), 10), ("BOTTOMPADDING", (0, 2), (0, 2), 10)]))
    story += [hdr, PaletteAccentStripe(sim_hexes, cw), Spacer(1, 5 * mm)]

    story.append(Paragraph("1. Paleta Cromática &amp; Especificações Matemáticas", st_h2))
    top_row, meta_row = [], []
    sw_style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("GRID", (0, 0), (-1, -1), 0.7, colors.white), ("BOX", (0, 0), (-1, -1), 0.6, col_line), ("BACKGROUND", (0, 1), (-1, 1), col_card)]
    for i, item in enumerate(palette_items):
        hx, sim_hx = item["hex"], sim_hexes[i]
        rgb = hex_to_rgb(hx)
        cmyk = rgb_to_cmyk(rgb)
        L, C, H = rgb_to_oklch(rgb)
        el = classify_color_wuxing(hx)
        st_sw = ParagraphStyle(f"sw{i}", fontName="Helvetica", fontSize=7.4, leading=10.2, textColor=colors.HexColor(ideal_text_color(sim_hx)))
        name = pdf_safe_text(item.get("nome") or item.get("role", f"Cor {i+1}"))
        top_row.append(Paragraph(f"<b>{i+1}. {name}</b><br/><br/><font size='9.5'><b>{hx}</b></font><br/>{pdf_safe_text(el)} | LRV {lrv_percent(rgb):.0f}%", st_sw))
        meta_row.append(Paragraph(f"<b>Área Goethe:</b> {goethe[i]}%<br/><b>RGB:</b> {rgb[0]}, {rgb[1]}, {rgb[2]}<br/><b>CMYK:</b> {cmyk[0]}/{cmyk[1]}/{cmyk[2]}/{cmyk[3]}<br/><b>OKLCH:</b> {L:.2f} / {C:.3f} / {H:.0f}°", st_small))
        sw_style.append(("BACKGROUND", (i, 0), (i, 0), colors.HexColor(sim_hx)))
    sw_tbl = Table([top_row, meta_row], colWidths=[cw / max(len(palette_items), 1)] * len(palette_items))
    sw_tbl.setStyle(TableStyle(sw_style))
    story += [sw_tbl, Spacer(1, 3 * mm), Paragraph("<b>Proporção visual sugerida (Lei de Áreas de Goethe / referência 60-30-10):</b>", st_small), Spacer(1, 1.5 * mm), ProportionBarFlowable(sim_hexes, goethe, cw), Spacer(1, 4.5 * mm)]

    story.append(Paragraph("2. Validação Técnica do Ambiente (LRV, Contraste WCAG &amp; Wu Xing)", st_h2))
    st_bg = {"Ideal": colors.HexColor("#E8F5EC"), "Adequado": colors.HexColor("#E6F2FA"), "Atenção": colors.HexColor("#FDF3E3")}
    st_fg = {"Ideal": "#166534", "Adequado": "#075985", "Atenção": "#9A3412"}
    v_cells = []
    v_style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("GRID", (0, 0), (-1, -1), 0.7, colors.white), ("BOX", (0, 0), (-1, -1), 0.6, col_line)]
    for idx, k in enumerate(("lrv", "wcag", "wuxing")):
        it = val[k]
        ex = f"<br/><i>{pdf_safe_text(it['extra'])}</i>" if it["extra"] else ""
        v_cells.append(Paragraph(f"<b>{pdf_safe_text(it['label'])}</b> - <font color='{st_fg[it['status']]}'><b>{pdf_safe_text(it['status']).upper()}</b></font><br/><font size='11.5'><b>{pdf_safe_text(it['value_str'])}</b></font><br/><b>{pdf_safe_text(it['band'])}</b><br/>{pdf_safe_text(it['desc'])}{ex}", st_small))
        v_style.append(("BACKGROUND", (idx, 0), (idx, 0), st_bg[it["status"]]))
    v_tbl = Table([v_cells], colWidths=[cw / 3.0] * 3)
    v_tbl.setStyle(TableStyle(v_style))
    story += [v_tbl, Spacer(1, 3.5 * mm)]

    if extra_notes:
        nt = Table([[Paragraph(f"<b>{pdf_safe_text(k)}:</b> {pdf_safe_text(v)}", st_body)] for k, v in extra_notes.items()], colWidths=[cw])
        nt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), col_card), ("BOX", (0, 0), (-1, -1), 0.6, col_line), ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story += [KeepTogether([Paragraph("Diretrizes de Aplicação da Paleta", st_h2), nt]), Spacer(1, 3 * mm)]

    story.append(Paragraph("3. Diagnóstico Feng Shui (Wu Xing) &amp; Ajustes de Equilíbrio", st_h2))
    story.append(Paragraph(f"<b>Polaridade Yin/Yang:</b> {pdf_safe_text(wx['yin_yang'])}<br/><b>Elementos ativos:</b> {pdf_safe_text(', '.join(wx['present']))} | <b>Geração (Sheng):</b> {pdf_safe_text(', '.join(wx['sheng_pairs']) or 'Nenhuma')} | <b>Controle (Ke):</b> {pdf_safe_text(', '.join(wx['ke_pairs']) or 'Nenhuma')}", st_body))
    story.append(Spacer(1, 2.5 * mm))

    key_mat = "materiais_interior" if mode == "Interior" else "materiais_exterior"
    titulo_modo = "Interiores" if mode == "Interior" else "Exteriores e Jardins"
    if wx["mediators"]:
        for med in wx["mediators"]:
            el = med["element"]
            info = WU_XING_DATA[el]
            mats = "".join(f"- {pdf_safe_text(m)}<br/>" for m in info[key_mat])
            mp = Paragraph(f"<font color='#9A3412'><b>ATENÇÃO - {pdf_safe_text(med['headline'])}</b></font><br/>{pdf_safe_text(med['why'])}<br/><br/><b>Exemplos de materiais naturais de {pdf_safe_text(el)} ({info['pinyin']}) para {titulo_modo}:</b><br/>{mats}<i>Cores-chave: {pdf_safe_text(info['cores_chave'])} | Formas: {pdf_safe_text(info['formas'])} | Baguá: {pdf_safe_text(info['direcao'])}</i>", st_small)
            mtbl = Table([[mp]], colWidths=[cw])
            mtbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FDF6EC")), ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#E7C08C")), ("LINEBEFORE", (0, 0), (0, -1), 3.2, colors.HexColor("#D97706")), ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
            story.append(KeepTogether([mtbl, Spacer(1, 2.5 * mm)]))
    else:
        ok = Table([[Paragraph("<font color='#166534'><b>Fluxo harmônico:</b></font> Não há tensão direta sem mediação no ciclo Wu Xing para esta paleta.", st_small)]], colWidths=[cw])
        ok.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEF8F1")), ("LINEBEFORE", (0, 0), (0, -1), 3.0, colors.HexColor("#15803D")), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story += [ok, Spacer(1, 2.5 * mm)]

    story.append(Paragraph(f"4. Especificação de Materiais Naturais - {titulo_modo}", st_h2))
    for el in wx["present"]:
        info = WU_XING_DATA[el]
        st_eh = ParagraphStyle(f"eh_{el}", fontName="Helvetica-Bold", fontSize=8.6, leading=11, textColor=colors.HexColor(ideal_text_color(info["swatch"])))
        mp_list = [Paragraph(f"- {pdf_safe_text(m)}", st_bullet) for m in info[key_mat]]
        mp_list.append(Paragraph(f"<i>Formas: {pdf_safe_text(info['formas'])} | Baguá: {pdf_safe_text(info['direcao'])} | Polaridade: {pdf_safe_text(info['yin_yang'])}</i>", st_small))
        etbl = Table([[Paragraph(pdf_safe_text(f"{el} ({info['pinyin']}) - {info['energia']}"), st_eh)], [mp_list]], colWidths=[cw])
        etbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), colors.HexColor(info["swatch"])), ("BACKGROUND", (0, 1), (0, 1), col_paper), ("BOX", (0, 0), (-1, -1), 0.6, col_line), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 5.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5)]))
        story.append(KeepTogether([etbl, Spacer(1, 2.8 * mm)]))

    if len(hexes) >= 2:
        labs = [rgb_to_lab(hex_to_rgb(h)) for h in hexes]
        m_rows = [[Paragraph("Cor", st_th)] + [Paragraph(f"C{j+1}", st_th) for j in range(len(hexes))]]
        for i in range(len(hexes)):
            m_rows.append([Paragraph(f"<b>C{i+1}</b> ({hexes[i]})", st_tl)] + [Paragraph(f"{0.0 if i == j else ciede2000(labs[i], labs[j]):.1f}", st_tc) for j in range(len(hexes))])
        mtbl = Table(m_rows, colWidths=[36 * mm] + [(cw - 36 * mm) / len(hexes)] * len(hexes))
        mtbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), col_accent), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, col_card]), ("GRID", (0, 0), (-1, -1), 0.45, col_line), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        story.append(KeepTogether([Paragraph("5. Matriz de Distância Perceptual CIEDE2000 (Delta E00)", st_h2), Paragraph("Referência: abaixo de 2 (quase idênticas) | 2 a 10 (nuance sutil) | 10 a 35 (contraste harmônico) | acima de 40 (destaque forte).", st_small), Spacer(1, 2 * mm), mtbl]))

    doc.build(story, onFirstPage=draw_chrome, onLaterPages=draw_chrome)
    return buf.getvalue()


def render_export_buttons(
    key_prefix: str, title: str, subtitle: str, palette_items: List[Dict], mode: str, room_type: str, kelvin: int, file_slug: str, include_json: bool = False, extra_notes: Optional[Dict[str, str]] = None
):
    pdf_bytes = build_export_pdf(title, subtitle, palette_items, mode, room_type, kelvin, extra_notes)
    md_report = build_export_markdown(title, palette_items, mode, room_type, kelvin, extra_notes)
    cols = st.columns(3 if include_json else 2)
    with cols[0]:
        if pdf_bytes is not None:
            st.download_button("📑 Baixar Apresentação (.pdf)", data=pdf_bytes, file_name=f"{file_slug}.pdf", mime="application/pdf", use_container_width=True, key=f"{key_prefix}_pdf")
        else:
            st.warning("Adicione `reportlab>=4.0.0` ao `requirements.txt` para ativar o PDF.")
    with cols[1]:
        st.download_button("📄 Baixar Memorial (.md)", data=md_report, file_name=f"{file_slug}.md", mime="text/markdown", use_container_width=True, key=f"{key_prefix}_md")
    if include_json:
        with cols[2]:
            st.download_button("📦 Exportar JSON (.json)", data=json.dumps(palette_items, indent=2, ensure_ascii=False), file_name=f"{file_slug}.json", mime="application/json", use_container_width=True, key=f"{key_prefix}_json")


# =============================================================================
# 6. CABEÇALHO, CONTEXTO DO PROJETO & ABAS PRINCIPAIS
# =============================================================================
top_l, top_r = st.columns([4, 1])
with top_l:
    st.title("🎨 Harmonia Cromática & Feng Shui")
with top_r:
    if st.button("🔒 Sair", use_container_width=True):
        st.session_state["autenticado"] = False
        st.rerun()

kelvin_options = {"2700K — Quente": 2700, "3000K — LED Residencial": 3000, "4000K — LED Neutro": 4000, "5500K — Luz Solar": 5500, "6500K — Luz Fria": 6500}

with st.expander("⚙️ Contexto do Projeto (Interior / Exterior & Iluminação)", expanded=False):
    ctx1, ctx2, ctx3 = st.columns(3)
    with ctx1:
        project_mode = st.radio("Tipo de Espaço", ["Interior", "Exterior / Jardim"], horizontal=True)
    with ctx2:
        if project_mode == "Interior":
            room_type = st.selectbox("Ambiente", ["Sala de Estar / Living", "Dormitório / Suíte", "Cozinha / Área Gourmet", "Banheiro / Spa", "Escritório / Estúdio"])
            default_k_idx = 1
        else:
            room_type = st.selectbox("Espaço Externo", ["Fachada Residencial", "Jardim Tropical / Contemporâneo", "Jardim Zen / Mineral", "Área de Piscina / Lazer", "Varanda / Pátio Integrado"])
            default_k_idx = 3
    with ctx3:
        kelvin_val = kelvin_options[st.selectbox("Simulação de Iluminação", list(kelvin_options.keys()), index=default_k_idx)]
    st.caption("**LRV de referência:** Interiores (tetos acima de 80%, paredes 50–75%) • Fachadas ensolaradas (cor dominante acima de 45% reduz carga térmica).")

st.caption(f"Ativo: **{project_mode} • {room_type}** | Luz: **{kelvin_val}K**")

tab_math, tab_feng, tab_wada, tab_theory = st.tabs(["📐 OKLCH", "☯️ Feng Shui", "🇯🇵 Sanzo Wada", "📚 Teoria"])

# --- ABA 1: OKLCH ---
with tab_math:
    st.subheader("Gerador Perceptual OKLCH")
    c1, c2 = st.columns([1, 2.2])
    with c1:
        base_hex = st.color_picker("Cor Base", "#6B826E")
    with c2:
        harmony_type = st.selectbox("Regra Geométrica", list(HARMONY_DEFINITIONS.keys()))
    c3, c4 = st.columns(2)
    with c3:
        chroma_scale = st.slider("Saturação / Croma", 0.30, 1.50, 0.95, 0.05)
    with c4:
        light_spread = st.slider("Contraste de Luminosidade", 0.00, 0.25, 0.12, 0.01)
    add_neutral = st.checkbox("Incluir Neutro Arquitetônico tingido pelo matiz base", value=True)
    st.info(f"**{harmony_type}:** {HARMONY_DEFINITIONS[harmony_type]['desc']}")

    math_palette = generate_harmony_oklch(base_hex, harmony_type, chroma_scale, light_spread, add_neutral)
    math_hexes = [p["hex"] for p in math_palette]
    wx_math = analyze_wuxing_balance(math_hexes)
    render_palette_cards(math_palette, kelvin_val)

    v1, v2 = st.columns([1, 1.5])
    with v1:
        st.markdown("##### Círculo OKLCH")
        st.markdown(render_oklch_wheel_svg(math_hexes), unsafe_allow_html=True)
    with v2:
        st.markdown("##### Preview (60-30-10 & Kelvin)")
        st.markdown(render_scene_preview_svg(math_hexes, project_mode, room_type, kelvin_val), unsafe_allow_html=True)

    render_validation_panel(math_hexes, wx_math, project_mode, room_type)

    with st.expander("📊 Matriz de Diferença Perceptual CIEDE2000 (ΔE₀₀)", expanded=False):
        st.caption("ΔE abaixo de 2 (quase idênticas) | 2–10 (variação sutil) | 10–35 (contraste harmônico) | acima de 40 (destaque forte).")
        labs = [rgb_to_lab(hex_to_rgb(h)) for h in math_hexes]
        matrix_rows = [{"Cor": f"C{i+1} ({math_hexes[i]})", **{f"C{j+1}": round(0.0 if i == j else ciede2000(labs[i], labs[j]), 1) for j in range(len(math_hexes))}} for i in range(len(math_hexes))]
        st.dataframe(matrix_rows, use_container_width=True, hide_index=True)

    st.divider()
    st.markdown(f"**Leitura Feng Shui:** {wx_math['yin_yang']} • Elementos ativos: **{', '.join(wx_math['present'])}**")
    render_missing_elements_guidance(wx_math, project_mode)
    render_material_recommendations(wx_math["present"], project_mode)
    st.divider()
    render_export_buttons("oklch", f"Estudo Cromático — {harmony_type}", f"Cor base {base_hex.upper()} | Espaço perceptual OKLCH", math_palette, project_mode, room_type, kelvin_val, "memorial_harmonia_oklch", include_json=True)

# --- ABA 2: FENG SHUI ---
with tab_feng:
    st.subheader("Harmonização pelos 5 Elementos (Wu Xing)")
    fc1, fc2 = st.columns([1.2, 1.8])
    with fc1:
        primary_el = st.selectbox("Elemento Principal", WU_XING_ORDER, format_func=lambda e: f"{WU_XING_DATA[e]['emoji']} {e} — {WU_XING_DATA[e]['hanzi']}")
    with fc2:
        wx_strategy = st.selectbox(
            "Estratégia do Ciclo",
            ["Ciclo de Geração (Sheng — Nutritivo e Acolhedor)", "Ciclo de Redução (Xie — Relaxante / Spa / Dormitório)", "Ciclo de Controle com Ponte (Contraste Sofisticado)", "Equilíbrio dos 5 Elementos (Integração Completa)"],
        )

    wx_palette = generate_wuxing_palette(primary_el, wx_strategy, project_mode)
    wx_hexes = [p["hex"] for p in wx_palette]
    wx_analysis = analyze_wuxing_balance(wx_hexes)
    render_palette_cards(wx_palette, kelvin_val)

    p1, p2 = st.columns([1, 1.5])
    with p1:
        st.markdown("##### Pentagrama Wu Xing")
        st.markdown(render_wuxing_pentagram_svg(wx_analysis["counts"]), unsafe_allow_html=True)
    with p2:
        st.markdown("##### Simulação do Espaço")
        st.markdown(render_scene_preview_svg(wx_hexes, project_mode, room_type, kelvin_val), unsafe_allow_html=True)
        st.success(f"**Equilíbrio:** {wx_analysis['yin_yang']}  \n**Geração (Sheng):** {', '.join(wx_analysis['sheng_pairs']) or '—'}  \n**Controle (Ke):** {', '.join(wx_analysis['ke_pairs']) or '—'}")

    render_validation_panel(wx_hexes, wx_analysis, project_mode, room_type)
    render_missing_elements_guidance(wx_analysis, project_mode)
    render_material_recommendations(wx_analysis["present"], project_mode)

    with st.expander("🧭 Guia Rápido: Elemento por Ambiente", expanded=False):
        st.markdown(
            """
            | Ambiente | Elementos | Motivo |
            |---|---|---|
            | **Sala / Gourmet** | Terra + Madeira + Fogo | Acolhimento, vitalidade e calor social (2700K–3000K). |
            | **Dormitório** | Terra + Metal ou Água suave | Predominância Yin e baixo croma para repouso. |
            | **Escritório** | Metal + Madeira + Água | Foco, organização e fluidez criativa. |
            | **Banheiro / Spa** | Água + Madeira + Terra | A Madeira absorve excesso de Água e aquece o espaço. |
            | **Jardim / Pátio** | Madeira + Terra + Água | Vegetação viva, pedras drenantes e água. |
            | **Fachada Solar** | Terra clara + Metal + Água | LRV alto reflete calor excessivo do sol. |
            """
        )

    st.divider()
    render_export_buttons("wuxing", f"Harmonização Feng Shui — Elemento {primary_el}", wx_strategy, wx_palette, project_mode, room_type, kelvin_val, f"memorial_feng_shui_{primary_el.lower()}")

# --- ABA 3: SANZO WADA ---
with tab_wada:
    st.subheader("Coleção Sanzo Wada (Vol. 1 & 2)")
    st.caption("Curadoria baseada nos Volumes 1 e 2 (Seigensha / anos 1930) com tradução digital aproximada e leitura OKLCH + Feng Shui para interiores e jardins.")

    with st.expander("🔎 Filtrar Paletas de Sanzo Wada", expanded=False):
        wf1, wf2 = st.columns(2)
        with wf1:
            f_vol = st.selectbox("Volume", ["Todos", "Vol. 1", "Vol. 2"])
            f_est = st.selectbox("Estação", ["Todas", "Primavera", "Verão", "Outono", "Inverno"])
        with wf2:
            f_amb = st.selectbox("Aplicação", ["Todos", "Interiores", "Exteriores / Jardins", "Ambos (Interiores & Jardins)"])
            f_el = st.selectbox("Elemento Feng Shui", ["Todos"] + WU_XING_ORDER)

    filtered_wada = [
        p for p in SANZO_WADA_PALETTES
        if (f_vol == "Todos" or p["volume"] == f_vol)
        and (f_amb == "Todos" or p["ambiente"] == f_amb)
        and (f_est == "Todas" or p["estacao"] == f_est)
        and (f_el == "Todos" or f_el in [classify_color_wuxing(c["hex"]) for c in p["cores"]])
    ]

    if not filtered_wada:
        st.warning("Nenhuma paleta corresponde aos filtros. Ajuste as opções acima.")
    else:
        wada_labels = [f"[{p['id']}] {p['nome']} ({len(p['cores'])} cores • {p['volume']})" for p in filtered_wada]
        wada = filtered_wada[st.selectbox(f"Combinação ({len(filtered_wada)} disponíveis)", range(len(filtered_wada)), format_func=lambda i: wada_labels[i])]
        wada_items = wada["cores"]
        wada_hexes = [c["hex"] for c in wada_items]
        wada_wx = analyze_wuxing_balance(wada_hexes)

        st.markdown(f"### {wada['nome']}  \n**Original:** {wada['en_name']} • *{wada['jp_name']}*  \n**Ref.:** {wada['volume']} (`{wada['id']}`) | **Estação:** {wada['estacao']} | **Vocação:** {wada['ambiente']}")
        render_palette_cards(wada_items, kelvin_val)

        wc1, wc2 = st.columns([1, 1.5])
        with wc1:
            st.markdown("##### Mapa OKLCH")
            st.markdown(render_oklch_wheel_svg(wada_hexes), unsafe_allow_html=True)
        with wc2:
            st.markdown("##### Simulação no Ambiente")
            st.markdown(render_scene_preview_svg(wada_hexes, project_mode, room_type, kelvin_val), unsafe_allow_html=True)
            st.info(f"**🏠 Interiores:** {wada['aplicacao_interior']}  \n\n**🌿 Exteriores / Jardins:** {wada['aplicacao_exterior']}")

        render_validation_panel(wada_hexes, wada_wx, project_mode, room_type)
        if wada_wx["mediators"]:
            render_missing_elements_guidance(wada_wx, project_mode)
        else:
            st.success(f"Harmonia no ciclo Wu Xing ({wada_wx['yin_yang']}). Nutrição ativa: {', '.join(wada_wx['sheng_pairs']) or 'estabilidade elementar'}.")
        render_material_recommendations(wada_wx["present"], project_mode)

        with st.expander("🖼️ Catálogo visual rápido das paletas filtradas", expanded=False):
            rows = []
            for p in filtered_wada:
                sw = "".join(f'<span style="display:inline-block;width:30px;height:20px;background:{c["hex"]};border-radius:4px;margin-right:3px;border:1px solid rgba(0,0,0,0.15);" title="{c["nome"]}"></span>' for c in p["cores"])
                rows.append(f'<div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;"><div>{sw}</div><div style="font-size:12.5px;"><b>{p["id"]}</b> — {p["nome"]} <span style="opacity:0.7;">({p["volume"]})</span></div></div>')
            st.markdown(clean_html("".join(rows)), unsafe_allow_html=True)

        st.divider()
        render_export_buttons(
            f"wada_{wada['id']}", f"Sanzo Wada ({wada['id']}) — {wada['nome']}", f"{wada['en_name']} | {wada['volume']} | Estação: {wada['estacao']}",
            wada_items, project_mode, room_type, kelvin_val, f"sanzo_wada_{wada['id'].lower()}",
            extra_notes={"Aplicação em Interiores": wada["aplicacao_interior"], "Aplicação em Exteriores / Jardins": wada["aplicacao_exterior"]},
        )

# --- ABA 4: TEORIA ---
with tab_theory:
    st.subheader("Equações e Fundamentos de Projeto")
    st.markdown(
        r"""
        ### 1. Por que usar OKLCH em vez de HSL/RGB?
        No espaço **HSL**, um amarelo e um azul com o mesmo valor de luminosidade ($L = 50\%$) apresentam brilhos muito diferentes ao olho humano. O espaço **OKLCH** (Björn Ottosson, 2020) corrige isso por percepção uniforme:
        - **$L \in [0, 1]$ (Luminosidade Perceptual):** claro/escuro real.
        - **$C \ge 0$ (Croma):** pureza cromática.
        - **$H \in [0^\circ, 360^\circ)$ (Matiz):** ângulo no círculo perceptual.

        As harmonias usam rotações exatas $H_k = (H_0 + \Delta\theta_k) \bmod 360^\circ$, incluindo o **Ângulo Áureo** ($\varphi \approx 137{,}5077^\circ$) da filotaxia vegetal.

        ---

        ### 2. LRV (Light Reflectance Value)
        Calculado a partir do sRGB linearizado ($R_{lin}, G_{lin}, B_{lin}$):
        $$Y = 0{,}2126\,R_{lin} + 0{,}7152\,G_{lin} + 0{,}0722\,B_{lin}, \qquad \text{LRV} = 100 \cdot Y$$
        - **Abaixo de 25% (Yin intenso):** ambientes intimistas/cênicos; pedem reforço de luz artificial.
        - **25% a 45% (Equilíbrio acolhedor):** salas de estar, dormitórios, varandas sombreadas e jardins.
        - **45% a 65% (Luminoso e versátil):** ambientes integrados, cozinhas, escritórios e fachadas ensolaradas.
        - **Acima de 65% (Yang elevado):** espaços pequenos ou fachadas sob sol forte; suavize com texturas naturais.

        ---

        ### 3. Distância Perceptual CIEDE2000 ($\Delta E_{00}$)
        Mede a diferença visual real entre duas cores no espaço **CIELAB**:
        - $\Delta E_{00}$ abaixo de 2: diferença quase imperceptível.
        - Entre 2 e 10: nuances monocromáticas suaves.
        - Entre 12 e 35: contraste equilibrado entre superfícies e mobiliário.
        - Acima de 40: contraste de destaque (esquadrias, pontos focais).

        ---

        ### 4. Proporção de Áreas de Goethe & 60-30-10
        Cores mais claras ou saturadas possuem maior peso óptico e exigem **áreas proporcionais menores**:
        $$A_i \propto \frac{1}{\text{Peso Luminoso-Cromático}_i}$$

        ---

        ### 5. Grafo Cíclico dos 5 Elementos (Wu Xing)
        Em $\mathbb{Z}_5$ (Madeira=0, Fogo=1, Terra=2, Metal=3, Água=4):
        - **Geração (*Sheng*):** $i \to (i + 1) \bmod 5$
        - **Controle (*Ke*):** $i \to (i + 2) \bmod 5$ (mediado pelo elemento ponte $(i + 1) \bmod 5$)
        - **Redução (*Xie*):** $i \to (i - 1) \bmod 5$
        """
    )
