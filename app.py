st.divider()
st.subheader("Comparación cuantitativa e interpretación física")

# La diferencia porcentual se calcula respecto a la potencia ideal:
# (Pe ideal - Pe con pérdidas) / Pe ideal * 100.
def calcular_reduccion_porcentual(pe_ideal: float, pe_modelo: float) -> float:
    if pe_ideal <= 0:
        return 0.0
    return (pe_ideal - pe_modelo) / pe_ideal * 100.0


error_act = calcular_reduccion_porcentual(
    res_act_ideal["Pe_MW"], res_act["Pe_MW"]
)
error_nom = calcular_reduccion_porcentual(
    res_nom_ideal["Pe_MW"], res_nom["Pe_MW"]
)

df_comparacion = pd.DataFrame([
    {
        "Escenario": "Actual",
        "Caudal (m³/s)": res_act["Q_m3s"],
        "Altura bruta (m)": res_act["Hb_m"],
        "Potencia ideal (MW)": res_act_ideal["Pe_MW"],
        "Potencia con pérdidas (MW)": res_act["Pe_MW"],
        "Reducción respecto al ideal (%)": error_act,
    },
    {
        "Escenario": "Nominal",
        "Caudal (m³/s)": res_nom["Q_m3s"],
        "Altura bruta (m)": res_nom["Hb_m"],
        "Potencia ideal (MW)": res_nom_ideal["Pe_MW"],
        "Potencia con pérdidas (MW)": res_nom["Pe_MW"],
        "Reducción respecto al ideal (%)": error_nom,
    },
])

st.dataframe(
    df_comparacion.round(3),
    use_container_width=True,
    hide_index=True
)

m1, m2 = st.columns(2)
m1.metric("Reducción de potencia — escenario actual", f"{error_act:.2f} %")
m2.metric("Reducción de potencia — escenario nominal", f"{error_nom:.2f} %")

st.caption(
    "Este porcentaje cuantifica cuánto disminuye la potencia eléctrica "
    "del modelo al incorporar las pérdidas hidráulicas, respecto al caso "
    "ideal sin pérdidas. No representa un error experimental ni una "
    "validación independiente del modelo."
)

st.subheader("Interpretación física de las gráficas")

st.markdown(
    f"""
**Influencia del caudal.** Al aumentar el caudal, aumenta la velocidad
del agua en la tubería. Esto incrementa las pérdidas por fricción y las
pérdidas localizadas, que dependen de la carga cinética. Por ello, la
altura neta disminuye y la presión manométrica calculada en el punto
de análisis también se reduce. La potencia eléctrica puede aumentar
porque circula más agua por unidad de tiempo; sin embargo, su crecimiento
está condicionado por la disminución de la altura neta.

**Pérdidas de carga.** Las pérdidas por fricción y las localizadas crecen
aproximadamente con el cuadrado de la velocidad. La contribución de cada
una depende de la longitud, el diámetro, la rugosidad y los accesorios
representados mediante ΣK. La suma de ambas constituye la pérdida total
de carga del sistema.

**Factor de fricción.** En el intervalo turbulento, el factor de fricción
de Darcy suele disminuir al aumentar el número de Reynolds, aunque las
pérdidas por fricción pueden seguir aumentando porque también crece la
carga cinética. Por eso, una disminución de f no implica necesariamente
una disminución de hf.

**Influencia de la altura bruta.** Al aumentar la altura bruta y mantener
constantes el caudal y las características de la conducción, las pérdidas
de carga permanecen constantes. En consecuencia, aumenta la altura neta
y también la potencia hidráulica y eléctrica estimada. Las dos curvas
de potencia frente a altura bruta permiten comparar esta respuesta para
el caudal actual ({Q_in:.2f} m³/s) y el caudal nominal ({Q_nom:.2f} m³/s).

**Comparación con el caso ideal.** La potencia del modelo con pérdidas
queda por debajo de la potencia analítica ideal porque una parte de la
energía disponible se disipa durante el transporte del agua. La reducción
calculada es de **{error_act:.2f} %** para el escenario actual y de
**{error_nom:.2f} %** para el nominal. La gráfica de paridad permite
visualizar esta diferencia respecto a la igualdad y = x.

**Alertas tempranas.** Los indicadores comparan la condición actual con
la referencia nominal. Una disminución del caudal puede reducir las
pérdidas hidráulicas y, al mismo tiempo, disminuir la potencia disponible.
Por ello, los indicadores deben interpretarse conjuntamente: una menor
pérdida de carga no significa necesariamente una mejor condición de
generación eléctrica.
"""
)

st.info(
    "Alcance de la comparación: el caso ideal se obtiene de las mismas "
    "ecuaciones del simulador anulando las pérdidas. Por tanto, sirve como "
    "referencia analítica para cuantificar su efecto, pero no sustituye "
    "una validación con datos experimentales."
)
