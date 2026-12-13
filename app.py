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
