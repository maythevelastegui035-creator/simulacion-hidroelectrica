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

st.caption(
    "La comparación con el caso ideal cuantifica el efecto de las pérdidas "
    "dentro del modelo; no constituye por sí sola una validación experimental."
)
