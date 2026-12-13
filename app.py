from dataclasses import dataclass
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
import streamlit as st

st.set_page_config(
    page_title="Simulador Hidroeléctrico — Alertas Tempranas",
    layout="wide",
)

st.title("Simulador de Central Hidroeléctrica Simplificada")
st.caption(
    "Continuidad, Bernoulli generalizada, Darcy-Weisbach (Swamee-Jain) e indicadores de alerta temprana"
)


@dataclass
class ParametrosCentral:
    Q: float
    Hb: float
    L: float
    D: float
    eps: float
    rho: float
    mu: float
    g: float
    sum_K: float
    eta_t: float
    eta_g: float


def factor_friccion_darcy(Re: float, eps: float, D: float) -> tuple[float, str]:
    if Re <= 0:
        return 0.0, "Sin flujo"
    if Re < 2300:
        return 64.0 / Re, "Laminar"
    f_calc = 0.25 / (np.log10(eps / (3.7 * D) + 5.74 / (Re ** 0.9)) ** 2)
    regimen = "Transición" if Re <= 4000 else "Turbulento"
    return float(f_calc), regimen


def simular_escenario(p: ParametrosCentral, sin_perdidas: bool = False) -> dict:
    area = np.pi * (p.D ** 2) / 4.0
    vel = p.Q / area
    re = (p.rho * vel * p.D) / p.mu
    f, regimen = factor_friccion_darcy(re, p.eps, p.D)

    carga_cinetica = (vel ** 2) / (2.0 * p.g)
    if sin_perdidas:
        hf = 0.0
        hm = 0.0
        hL = 0.0
    else:
        hf = f * (p.L / p.D) * carga_cinetica
        hm = p.sum_K * carga_cinetica
        hL = hf + hm

    Hn = p.Hb - hL
    P2_man_pa = p.rho * p.g * (Hn - carga_cinetica)

    Ph_w = p.rho * p.g * p.Q * Hn
    Pe_w = p.eta_t * p.eta_g * Ph_w

    return {
        "Q_m3s": p.Q,
        "Hb_m": p.Hb,
        "D_m": p.D,
        "A_m2": area,
        "v_ms": vel,
        "Re": re,
        "regimen": regimen,
        "f": f,
        "hf_m": hf,
        "hm_m": hm,
        "hL_m": hL,
        "Hn_m": Hn,
        "P2_man_kPa": P2_man_pa / 1000.0,
        "Ph_MW": Ph_w / 1e6,
        "Pe_MW": Pe_w / 1e6,
    }


def clasificar_indicador(valor_pct: float, tipo: str) -> str:
    if tipo in ("Q", "H"):
        if valor_pct >= 90.0:
            return "Normal"
        elif valor_pct >= 80.0:
            return "Advertencia"
        return "Crítica"
    elif tipo == "P":
        if valor_pct >= 85.0:
            return "Normal"
        elif valor_pct >= 75.0:
            return "Advertencia"
        return "Crítica"
    elif tipo == "L":
        if valor_pct <= 120.0:
            return "Normal"
        elif valor_pct <= 150.0:
            return "Advertencia"
        return "Crítica"
    raise ValueError(f"Indicador desconocido: {tipo}")


def evaluar_alertas(res: dict, ref_nom: dict) -> dict:
    IQ = (res["Q_m3s"] / ref_nom["Q_m3s"]) * 100.0 if ref_nom["Q_m3s"] else 0.0
    IH = (res["Hn_m"] / ref_nom["Hn_m"]) * 100.0 if ref_nom["Hn_m"] else 0.0
    IP = (res["Ph_MW"] / ref_nom["Ph_MW"]) * 100.0 if ref_nom["Ph_MW"] else 0.0
    IL = (res["hL_m"] / ref_nom["hL_m"]) * 100.0 if ref_nom["hL_m"] else 0.0

    estados = {
        "IQ": clasificar_indicador(IQ, "Q"),
        "IH": clasificar_indicador(IH, "H"),
        "IP": clasificar_indicador(IP, "P"),
        "IL": clasificar_indicador(IL, "L"),
    }
    severidad = {"Normal": 0, "Advertencia": 1, "Crítica": 2}
    estado_global = max(estados.values(), key=lambda s: severidad[s])

    return {
        "IQ": (IQ, estados["IQ"]),
        "IH": (IH, estados["IH"]),
        "IP": (IP, estados["IP"]),
        "IL": (IL, estados["IL"]),
        "global": estado_global,
    }


def dibujar_esquema_central(res: dict, estado_global: str):
    fig, ax = plt.subplots(figsize=(8.5, 4.0))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    nivel_agua = float(np.clip(1.0 + (res["Hb_m"] / 150.0) * 2.6, 1.0, 3.8))

    presa = Polygon(
        [[0.0, 0.0], [2.4, 0.0], [2.4, 4.2], [1.4, 4.2], [0.0, 4.2]],
        closed=True,
        facecolor="#E5E7EB",
        edgecolor="#6B7280",
        lw=1.5,
    )
    ax.add_patch(presa)

    agua = Rectangle(
        (0.05, 0.4),
        1.55,
        nivel_agua,
        facecolor="#93C5FD",
        edgecolor="#3B82F6",
        lw=1.2,
        alpha=0.85,
    )
    ax.add_patch(agua)

    grosor_tubo = float(np.clip(0.18 + (res["D_m"] - 0.5) * 0.14, 0.16, 0.45))
    tubo = Polygon(
        [
            [1.6, 0.8 + grosor_tubo],
            [6.2, 0.35 + grosor_tubo],
            [6.2, 0.35],
            [1.6, 0.8],
        ],
        closed=True,
        facecolor="#BFDBFE",
        edgecolor="#1D4ED8",
        lw=1.5,
    )
    ax.add_patch(tubo)

    casa = FancyBboxPatch(
        (6.2, 0.1),
        2.2,
        2.1,
        boxstyle="round,pad=0.05",
        facecolor="#F3F4F6",
        edgecolor="#4B5563",
        lw=1.5,
    )
    ax.add_patch(casa)

    turbina = plt.Circle((7.2, 0.85), 0.45, facecolor="#A7F3D0", edgecolor="#059669", lw=1.8)
    ax.add_patch(turbina)

    ax.text(0.82, 0.4 + nivel_agua + 0.15, f"Embalse\nHb = {res['Hb_m']:.1f} m", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.text(3.9, 1.35, f"Q = {res['Q_m3s']:.2f} m³/s\nv = {res['v_ms']:.2f} m/s\nhL = {res['hL_m']:.2f} m", ha="center", fontsize=8.5, bbox=dict(boxstyle="round", fc="#FFFBEB", ec="#F59E0B", alpha=0.9))
    ax.text(7.2, 1.55, f"Turbina\nHn = {res['Hn_m']:.2f} m\nP2 = {res['P2_man_kPa']:.1f} kPa\nPe = {res['Pe_MW']:.2f} MW", ha="center", va="bottom", fontsize=8, bbox=dict(boxstyle="round", fc="#ECFDF5", ec="#10B981", alpha=0.9))

    color_badge = {"Normal": "#10B981", "Advertencia": "#F59E0B", "Crítica": "#EF4444"}[estado_global]
    ax.text(8.3, 4.05, f"Estado: {estado_global}", ha="right", va="top", fontsize=9.5, fontweight="bold", color="white", bbox=dict(boxstyle="round,pad=0.35", fc=color_badge, ec="none"))

    ax.set_xlim(-0.2, 8.8)
    ax.set_ylim(-0.2, 4.5)
    ax.axis("off")
    plt.tight_layout()
    return fig


with st.sidebar:
    st.header("Parámetros de operación")
    Q_in = st.number_input("Caudal de operación Q (m³/s)", min_value=0.1, max_value=100.0, value=6.0, step=0.5)
    Hb_in = st.number_input("Altura bruta Hb (m)", min_value=5.0, max_value=500.0, value=100.0, step=5.0)

    st.divider()
    st.subheader("Condición nominal de referencia")
    Q_nom = st.number_input("Caudal nominal Q0 (m³/s)", min_value=0.1, max_value=100.0, value=10.0, step=0.5)
    Hb_nom = st.number_input("Altura bruta nominal Hb0 (m)", min_value=5.0, max_value=500.0, value=100.0, step=5.0)

    with st.expander("Geometría, fluido y eficiencias"):
        L_in = st.number_input("Longitud tubería L (m)", min_value=1.0, max_value=10000.0, value=500.0, step=10.0)
        D_in = st.number_input("Diámetro interno D (m)", min_value=0.1, max_value=15.0, value=2.0, step=0.1)
        eps_in = st.number_input("Rugosidad absoluta ε (m)", min_value=1e-6, max_value=0.05, value=0.00015, format="%.6f")
        sum_K_in = st.number_input("Pérdidas localizadas ΣK (-)", min_value=0.0, max_value=50.0, value=3.0, step=0.5)
        eta_t_in = st.slider("Eficiencia turbina ηt", min_value=0.10, max_value=1.00, value=0.90, step=0.01)
        eta_g_in = st.slider("Eficiencia generador ηg", min_value=0.10, max_value=1.00, value=0.95, step=0.01)
        rho_in = st.number_input("Densidad ρ (kg/m³)", min_value=500.0, max_value=1500.0, value=1000.0, step=10.0)
        mu_in = st.number_input("Viscosidad dinámica μ (Pa·s)", min_value=1e-5, max_value=0.1, value=0.001, format="%.5f")
        g_in = st.number_input("Gravedad g (m/s²)", min_value=1.0, max_value=20.0, value=9.81, step=0.01)


p_actual = ParametrosCentral(
    Q=Q_in, Hb=Hb_in, L=L_in, D=D_in, eps=eps_in,
    rho=rho_in, mu=mu_in, g=g_in, sum_K=sum_K_in,
    eta_t=eta_t_in, eta_g=eta_g_in
)
p_nominal = ParametrosCentral(
    Q=Q_nom, Hb=Hb_nom, L=L_in, D=D_in, eps=eps_in,
    rho=rho_in, mu=mu_in, g=g_in, sum_K=sum_K_in,
    eta_t=eta_t_in, eta_g=eta_g_in
)

res_act = simular_escenario(p_actual, sin_perdidas=False)
res_act_ideal = simular_escenario(p_actual, sin_perdidas=True)
res_nom = simular_escenario(p_nominal, sin_perdidas=False)
alertas = evaluar_alertas(res_act, res_nom)

estado_glob = alertas["global"]
if estado_glob == "Normal":
    st.success(f"Estado global del sistema: **{estado_glob}**")
elif estado_glob == "Advertencia":
    st.warning(f"Estado global del sistema: **{estado_glob}**")
else:
    st.error(f"Estado global del sistema: **{estado_glob}**")


# ==========================================
# RESULTADOS COMPLETOS DEL SISTEMA
# ==========================================

st.markdown(
    """
    <style>
    div[data-testid="stMetric"] {
        background-color: #F0F9FF;
        border: 1px solid #BAE6FD;
        border-radius: 12px;
        padding: 14px 18px;
        box-shadow: 0 2px 6px rgba(14, 165, 233, 0.06);
        margin-bottom: 10px;
    }
    div[data-testid="stMetric"] label {
        color: #0369A1 !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #0F172A !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.subheader("Resultados hidráulicos y energéticos")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Velocidad media v", f"{res_act['v_ms']:.3f} m/s")
c2.metric("Número de Reynolds", f"{res_act['Re']:.2e}")
c3.metric("Factor de fricción f", f"{res_act['f']:.5f}")
c4.metric("Régimen de flujo", res_act["regimen"])

c5, c6, c7, c8 = st.columns(4)
c5.metric("Pérdidas por fricción hf", f"{res_act['hf_m']:.3f} m")
c6.metric("Pérdidas localizadas hm", f"{res_act['hm_m']:.3f} m")
c7.metric("Pérdidas totales hL", f"{res_act['hL_m']:.3f} m")
c8.metric("Altura neta Hn", f"{res_act['Hn_m']:.3f} m")

c9, c10, c11 = st.columns(3)
c9.metric("Presión manométrica P2", f"{res_act['P2_man_kPa']:.2f} kPa")
c10.metric("Potencia hidráulica Ph", f"{res_act['Ph_MW']:.3f} MW")
c11.metric("Potencia eléctrica Pe", f"{res_act['Pe_MW']:.3f} MW")


col_esq, col_ind = st.columns([1.35, 1.0])

with col_esq:
    st.subheader("Esquema del sistema")
    st.image("hidro.jpeg", use_container_width=True)
    st.caption(
        f"Caudal de operación: {res_act['Q_m3s']:.2f} m³/s | "
        f"Altura bruta: {res_act['Hb_m']:.2f} m | "
        f"Altura neta: {res_act['Hn_m']:.2f} m"
    )

with col_ind:
    st.subheader("Indicadores de alerta temprana")
    df_ind = pd.DataFrame([
        {"Indicador": "Caudal (IQ)", "Valor (%)": round(alertas["IQ"][0], 2), "Estado": alertas["IQ"][1]},
        {"Indicador": "Altura neta (IH)", "Valor (%)": round(alertas["IH"][0], 2), "Estado": alertas["IH"][1]},
        {"Indicador": "Potencia hid. (IP)", "Valor (%)": round(alertas["IP"][0], 2), "Estado": alertas["IP"][1]},
        {"Indicador": "Pérdidas carga (IL)", "Valor (%)": round(alertas["IL"][0], 2), "Estado": alertas["IL"][1]},
    ])
    st.dataframe(df_ind, use_container_width=True, hide_index=True)


# ==========================================
# CURVAS DE SENSIBILIDAD Y COMPARACIÓN ANALÍTICA
# ==========================================

st.divider()
st.subheader("Curvas de sensibilidad: modelo con pérdidas vs. analítico ideal")

q_max_plot = max(15.0, Q_nom * 1.4, Q_in * 1.2)
Q_grid = np.linspace(0.2, q_max_plot, 150)

Pe_grid, Pe_ideal_grid = [], []
Hn_grid, Hn_ideal_grid = [], []
hf_grid, hm_grid, hL_grid = [], [], []
P2_grid, P2_ideal_grid = [], []
f_grid = []

for q_val in Q_grid:
    p_tmp = ParametrosCentral(
        Q=float(q_val), Hb=Hb_in, L=L_in, D=D_in,
        eps=eps_in, rho=rho_in, mu=mu_in, g=g_in,
        sum_K=sum_K_in, eta_t=eta_t_in, eta_g=eta_g_in
    )
    r_tmp = simular_escenario(p_tmp, sin_perdidas=False)
    r_id = simular_escenario(p_tmp, sin_perdidas=True)

    Pe_grid.append(r_tmp["Pe_MW"])
    Pe_ideal_grid.append(r_id["Pe_MW"])
    Hn_grid.append(r_tmp["Hn_m"])
    Hn_ideal_grid.append(r_id["Hn_m"])
    hf_grid.append(r_tmp["hf_m"])
    hm_grid.append(r_tmp["hm_m"])
    hL_grid.append(r_tmp["hL_m"])
    P2_grid.append(r_tmp["P2_man_kPa"])
    P2_ideal_grid.append(r_id["P2_man_kPa"])
    f_grid.append(r_tmp["f"])

# Barrido de altura bruta para dos caudales constantes:
# caudal actual y caudal nominal.
Hb_grid = np.linspace(5, 500, 150)
Pe_Hb_actual_grid = []
Pe_Hb_nominal_grid = []

for hb_val in Hb_grid:
    p_hb_actual = ParametrosCentral(
        Q=Q_in, Hb=float(hb_val), L=L_in, D=D_in,
        eps=eps_in, rho=rho_in, mu=mu_in, g=g_in,
        sum_K=sum_K_in, eta_t=eta_t_in, eta_g=eta_g_in
    )
    p_hb_nominal = ParametrosCentral(
        Q=Q_nom, Hb=float(hb_val), L=L_in, D=D_in,
        eps=eps_in, rho=rho_in, mu=mu_in, g=g_in,
        sum_K=sum_K_in, eta_t=eta_t_in, eta_g=eta_g_in
    )

    Pe_Hb_actual_grid.append(
        simular_escenario(p_hb_actual, sin_perdidas=False)["Pe_MW"]
    )
    Pe_Hb_nominal_grid.append(
        simular_escenario(p_hb_nominal, sin_perdidas=False)["Pe_MW"]
    )

fig_sens, axes = plt.subplots(2, 3, figsize=(16, 9))
fig_sens.patch.set_facecolor("white")
ax1, ax2, ax3, ax4, ax5, ax6 = axes.flatten()

# 1. POTENCIA ELECTRICA VS CAUDAL
ax1.plot(Q_grid, Pe_grid, lw=2, label="Pe (con pérdidas)")
ax1.plot(Q_grid, Pe_ideal_grid, lw=1.6, ls="--", color="#6B7280", label="Pe analítico ideal (hL=0)")
ax1.scatter(Q_in, res_act["Pe_MW"], zorder=6, color="#1D4ED8", label="Punto actual")
ax1.scatter(Q_nom, res_nom["Pe_MW"], zorder=6, marker="^", s=70, color="#059669", label="Punto nominal")
ax1.set_title("Potencia eléctrica vs. Caudal")
ax1.set_xlabel("Q (m³/s)")
ax1.set_ylabel("Pe (MW)")
ax1.grid(True, alpha=0.3)
ax1.legend(fontsize=8)

# 2. ALTURA NETA VS CAUDAL
ax2.plot(Q_grid, Hn_grid, lw=2, label="Hn (con pérdidas)")
ax2.plot(Q_grid, Hn_ideal_grid, lw=1.6, ls="--", color="#6B7280", label="Hb sin pérdidas")
ax2.scatter(Q_in, res_act["Hn_m"], zorder=6, color="#1D4ED8", label="Punto actual")
ax2.scatter(Q_nom, res_nom["Hn_m"], zorder=6, marker="^", s=70, color="#059669", label="Punto nominal")
ax2.set_title("Altura neta vs. Caudal")
ax2.set_xlabel("Q (m³/s)")
ax2.set_ylabel("Hn (m)")
ax2.grid(True, alpha=0.3)
ax2.legend(fontsize=8)

# 3. PERDIDAS DE CARGA VS CAUDAL
ax3.plot(Q_grid, hf_grid, lw=2, label="hf")
ax3.plot(Q_grid, hm_grid, lw=2, label="hm")
ax3.plot(Q_grid, hL_grid, lw=2, label="hL")
ax3.scatter(Q_in, res_act["hL_m"], zorder=6, color="#1D4ED8", label="Punto actual (hL)")
ax3.scatter(Q_nom, res_nom["hL_m"], zorder=6, marker="^", s=70, color="#059669", label="Punto nominal (hL)")
ax3.set_title("Pérdidas de carga vs. Caudal")
ax3.set_xlabel("Q (m³/s)")
ax3.set_ylabel("Pérdidas (m)")
ax3.grid(True, alpha=0.3)
ax3.legend(fontsize=8)

# 4. PRESION MANOMETRICA VS CAUDAL
ax4.plot(Q_grid, P2_grid, lw=2, label="P2 (con pérdidas)")
ax4.plot(Q_grid, P2_ideal_grid, lw=1.6, ls="--", color="#6B7280", label="P2 analítico ideal")
ax4.scatter(Q_in, res_act["P2_man_kPa"], zorder=6, color="#1D4ED8", label="Punto actual")
ax4.scatter(Q_nom, res_nom["P2_man_kPa"], zorder=6, marker="^", s=70, color="#059669", label="Punto nominal")
ax4.set_title("Presión manométrica vs. Caudal")
ax4.set_xlabel("Q (m³/s)")
ax4.set_ylabel("P2 (kPa)")
ax4.grid(True, alpha=0.3)
ax4.legend(fontsize=8)

# 5. FACTOR DE FRICCION VS CAUDAL
ax5.plot(Q_grid, f_grid, lw=2, label="f (Swamee-Jain)")
ax5.scatter(Q_in, res_act["f"], zorder=6, color="#1D4ED8", label="Punto actual")
ax5.scatter(Q_nom, res_nom["f"], zorder=6, marker="^", s=70, color="#059669", label="Punto nominal")
ax5.set_title("Factor de fricción vs. Caudal")
ax5.set_xlabel("Q (m³/s)")
ax5.set_ylabel("f")
ax5.grid(True, alpha=0.3)
ax5.legend(fontsize=8)

# 6. POTENCIA ELECTRICA VS ALTURA BRUTA
# Se mantienen constantes dos caudales: el actual y el nominal.
ax6.plot(
    Hb_grid, Pe_Hb_actual_grid, lw=2,
    label=f"Caudal actual Q = {Q_in:.1f} m³/s"
)
ax6.plot(
    Hb_grid, Pe_Hb_nominal_grid, lw=2, ls="--",
    label=f"Caudal nominal Q₀ = {Q_nom:.1f} m³/s"
)
ax6.scatter(
    Hb_in, res_act["Pe_MW"], zorder=6, color="#1D4ED8",
    label="Punto actual"
)
ax6.scatter(
    Hb_nom, res_nom["Pe_MW"], zorder=6, marker="^", s=70,
    color="#059669", label="Punto nominal"
)
ax6.set_title("Potencia eléctrica vs. Altura bruta")
ax6.set_xlabel("Hb (m)")
ax6.set_ylabel("Pe (MW)")
ax6.grid(True, alpha=0.3)
ax6.legend(fontsize=8)

plt.tight_layout()
st.pyplot(fig_sens, use_container_width=True)
plt.close(fig_sens)


# ==========================================
# COMPARACIÓN PARIDAD Y LÍNEAS DE UMBRAL
# ==========================================

st.divider()
st.subheader("Comparación analítica y umbrales de alerta temprana")

col_par, col_umb = st.columns(2)

with col_par:
    # Gráfico de paridad: potencia con pérdidas frente a potencia ideal.
    pe_sim_arr = np.array(Pe_grid)
    pe_id_arr = np.array(Pe_ideal_grid)

    # Potencia ideal del escenario nominal, sin pérdidas hidráulicas.
    res_nom_ideal = simular_escenario(p_nominal, sin_perdidas=True)

    max_val = max(
        float(np.max(pe_id_arr)),
        float(np.max(pe_sim_arr)),
        res_act_ideal["Pe_MW"],
        res_nom_ideal["Pe_MW"],
        1.0
    )
    x_ref = np.linspace(0, max_val * 1.05, 100)

    fig_p, ax_p = plt.subplots(figsize=(7.5, 4.5))
    fig_p.patch.set_facecolor("white")

    # Línea de igualdad exacta.
    ax_p.plot(
        x_ref, x_ref, color="#111827", lw=1.8,
        label="Igualdad exacta (y = x)"
    )

    # Trayectoria del barrido de caudal a la altura bruta actual.
    ax_p.plot(
        pe_id_arr, pe_sim_arr, color="#2563EB", lw=2,
        label="Trayectoria simulada vs. ideal"
    )

    # Comparación del escenario actual.
    ax_p.scatter(
        res_act_ideal["Pe_MW"], res_act["Pe_MW"],
        color="#1D4ED8", s=75, zorder=6,
        label="Punto actual"
    )

    # Comparación del escenario nominal.
    ax_p.scatter(
        res_nom_ideal["Pe_MW"], res_nom["Pe_MW"],
        color="#059669", marker="^", s=80, zorder=6,
        label="Punto nominal"
    )

    ax_p.set_title("Paridad de potencia: Simulación vs. Analítico ideal")
    ax_p.set_xlabel("Pe analítico sin pérdidas (MW)")
    ax_p.set_ylabel("Pe simulado con pérdidas (MW)")
    ax_p.set_xlim(0, max_val * 1.05)
    ax_p.set_ylim(0, max_val * 1.05)
    ax_p.grid(True, alpha=0.3)
    ax_p.legend(fontsize=8, loc="best")
    plt.tight_layout()
    st.pyplot(fig_p, use_container_width=True)
    plt.close(fig_p)

with col_umb:
    # Indicadores porcentuales con línea horizontal nominal (100%) y líneas de umbral
    labels_ind = ["Caudal (IQ)", "Altura neta (IH)", "Potencia (IP)", "Pérdidas (IL)"]
    vals_ind = [alertas["IQ"][0], alertas["IH"][0], alertas["IP"][0], alertas["IL"][0]]
    est_ind = [alertas["IQ"][1], alertas["IH"][1], alertas["IP"][1], alertas["IL"][1]]

    color_map = {"Normal": "#10B981", "Advertencia": "#F59E0B", "Crítica": "#EF4444"}
    pts_cols = [color_map[e] for e in est_ind]

    fig_u, ax_u = plt.subplots(figsize=(7.5, 4.5))
    fig_u.patch.set_facecolor("white")

    ax_u.axhline(100.0, color="#1D4ED8", lw=1.8, ls="-", label="Referencia nominal (100%)")
    ax_u.axhline(90.0, color="#10B981", lw=1.2, ls="--", label="Límite Normal Q/H (90%)")
    ax_u.axhline(80.0, color="#F59E0B", lw=1.3, ls="--", label="Límite Crítico Q/H (80%)")
    ax_u.axhline(75.0, color="#EF4444", lw=1.3, ls=":", label="Límite Crítico Potencia (75%)")
    ax_u.axhline(120.0, color="#8B5CF6", lw=1.2, ls="-.", label="Límite Advertencia Pérdidas (120%)")
    ax_u.axhline(150.0, color="#991B1B", lw=1.2, ls="-.", label="Límite Crítico Pérdidas (150%)")

    ax_u.scatter(labels_ind, vals_ind, c=pts_cols, s=110, edgecolors="black", zorder=6)

    for lbl, val, est in zip(labels_ind, vals_ind, est_ind):
        ax_u.annotate(
            f"{val:.1f}%\n({est})",
            (lbl, val),
            textcoords="offset points",
            xytext=(0, 10),
            ha="center",
            fontsize=8.5,
            fontweight="bold",
        )

    y_top = max(165.0, max(vals_ind) + 20.0)
    ax_u.set_title("Indicadores frente a referencia nominal y líneas de umbral")
    ax_u.set_ylabel("Porcentaje respecto al nominal (%)")
    ax_u.set_ylim(0, y_top)
    ax_u.grid(True, alpha=0.3)

    # La leyenda se coloca debajo del área de trazado para no cubrir
    # los indicadores ni las líneas horizontales de umbral.
    ax_u.legend(
        fontsize=7.2,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.18),
        ncol=2,
        frameon=True
    )
    fig_u.subplots_adjust(bottom=0.30)
    st.pyplot(fig_u, use_container_width=True)
    plt.close(fig_u)

# ==========================================
# COMPARACION CUANTITATIVA E INTERPRETACION
# ==========================================

st.divider()
st.subheader("Comparación cuantitativa e interpretación física")

# Potencias ideales de los escenarios actual y nominal.
Pe_ideal_actual = res_act_ideal["Pe_MW"]
Pe_ideal_nominal = res_nom_ideal["Pe_MW"]
Pe_modelo_actual = res_act["Pe_MW"]
Pe_modelo_nominal = res_nom["Pe_MW"]

# Reducción porcentual respecto al caso ideal.
reduccion_actual = (
    (Pe_ideal_actual - Pe_modelo_actual) / Pe_ideal_actual * 100.0
    if Pe_ideal_actual > 0 else 0.0
)
reduccion_nominal = (
    (Pe_ideal_nominal - Pe_modelo_nominal) / Pe_ideal_nominal * 100.0
    if Pe_ideal_nominal > 0 else 0.0
)

df_comparacion = pd.DataFrame([
    {
        "Escenario": "Actual",
        "Potencia ideal (MW)": Pe_ideal_actual,
        "Potencia con pérdidas (MW)": Pe_modelo_actual,
        "Reducción respecto al ideal (%)": reduccion_actual
    },
    {
        "Escenario": "Nominal",
        "Potencia ideal (MW)": Pe_ideal_nominal,
        "Potencia con pérdidas (MW)": Pe_modelo_nominal,
        "Reducción respecto al ideal (%)": reduccion_nominal
    }
])

st.dataframe(
    df_comparacion.round(3),
    use_container_width=True,
    hide_index=True
)

st.markdown(
    f"""
**Interpretación general de las gráficas**

Al aumentar el caudal, aumenta la velocidad del agua en la tubería y,
por tanto, las pérdidas por fricción y las pérdidas localizadas. Esto
reduce la altura neta disponible y modifica la presión manométrica
calculada en el punto de análisis. Aunque un mayor caudal incrementa
la cantidad de agua que atraviesa la turbina por unidad de tiempo,
la potencia eléctrica también depende de la altura neta, por lo que
su crecimiento está condicionado por las pérdidas hidráulicas.

Las pérdidas de carga aumentan aproximadamente con el cuadrado de la
velocidad. Por otra parte, en el régimen turbulento representado,
el factor de fricción puede disminuir al aumentar el número de Reynolds;
sin embargo, esto no significa que las pérdidas por fricción disminuyan,
ya que también aumenta la carga cinética.

Al aumentar la altura bruta y mantener constantes el caudal y las
características de la conducción, las pérdidas permanecen constantes.
Por ello, aumenta la altura neta y, en consecuencia, la potencia
hidráulica y eléctrica estimada. Las dos curvas de potencia frente a
altura bruta permiten comparar este comportamiento para el caudal
actual y el nominal.

La comparación analítica muestra que la potencia del modelo con pérdidas
es menor que la potencia ideal, debido a la energía disipada durante
el transporte del agua. La reducción respecto al caso ideal es de
**{reduccion_actual:.2f} %** para el escenario actual y de
**{reduccion_nominal:.2f} %** para el escenario nominal.

Finalmente, los indicadores de alerta deben interpretarse en conjunto.
Una disminución del caudal puede reducir las pérdidas hidráulicas y,
al mismo tiempo, disminuir la potencia disponible para generación.
Por tanto, menores pérdidas no implican necesariamente mejores
condiciones de operación.
"""
)

st.caption(
    "La comparación con el caso ideal cuantifica el efecto de las pérdidas "
    "dentro del modelo; no constituye por sí sola una validación experimental."
)

