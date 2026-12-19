"""
app.py — Página de práctica de álgebra (Streamlit).

Correr en el computador:   streamlit run app.py

La página solo se encarga de MOSTRAR. Toda la matemática (ejercicios,
respuestas y pasos verificados) viene de generador.py.

Secciones de este archivo:
  1. Configuración y listas fijas
  2. Dibujos SVG originales (pulpo, caritas por nivel, fondo) y estilo CSS
  3. Estado de la sesión y acciones de los botones
  4. Barra lateral
  5. Contenido central
"""

import random
from urllib.parse import quote

import streamlit as st

import generador as gen

# =============================================================================
# 1. Configuración y listas fijas
# =============================================================================
st.set_page_config(
    page_title="Pulpo · Práctica de álgebra",
    page_icon="🐙",
    layout="centered",
    initial_sidebar_state="auto",
)

MORADO = "#6F56B3"
LAVANDA = "#EDE8F7"
TEXTO = "#1D1A24"

SEMILLA_EJEMPLO = 2026          # el ejemplo resuelto de Fácil siempre es el mismo
APROBAR_CON = 8                 # 8 de los últimos 10 bien = nivel aprobado
VENTANA = 10

# Módulos que vienen después (en gris, sin poder elegirlos todavía).
PROXIMOS_MODULOS = [
    "División", "Productos y factorización", "Ecuaciones de 1er grado",
    "Potencias y radicales", "Fracciones algebraicas", "Funciones y gráficas",
    "Sistemas", "Ecuaciones de 2° grado", "Ecuaciones fraccionarias",
    "Progresiones y logaritmos",
]
OTRAS_RAMAS = ["Aritmética", "Geometría", "Trigonometría", "Álgebra lineal", "Cálculo"]


# =============================================================================
# 2. Dibujos SVG originales y estilo
# =============================================================================
def logo_pulpo(tamano: int = 76) -> str:
    """Pulpo original en estilo línea: manto en forma de huevo y seis tentáculos enroscados."""
    return f"""
<svg width="{tamano}" height="{tamano}" viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"
     role="img" aria-label="Pulpo">
  <g fill="none" stroke="{MORADO}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M38 62 C29 69 20 68 15 75 C10 82 14 90 21 88"/>
    <path d="M45 67 C41 77 31 81 29 91 C28 98 35 100 37 95"/>
    <path d="M54 70 C54 81 48 89 50 99 C51 105 57 105 57 100"/>
    <path d="M66 70 C66 81 72 89 70 99 C69 105 63 105 63 100"/>
    <path d="M75 67 C79 77 89 81 91 91 C92 98 85 100 83 95"/>
    <path d="M82 62 C91 69 100 68 105 75 C110 82 106 90 99 88"/>
    <path d="M60 12 C79 12 91 27 90 45 C89 57 82 64 74 68 C66 72 54 72 46 68 C38 64 31 57 30 45 C29 27 41 12 60 12 Z" fill="{LAVANDA}"/>
    <path d="M55 60 Q60 64 65 60"/>
  </g>
  <g fill="#FFFFFF" stroke="{MORADO}" stroke-width="1.3">
    <circle cx="17" cy="79" r="1.9"/><circle cx="31" cy="88" r="1.9"/>
    <circle cx="103" cy="79" r="1.9"/><circle cx="89" cy="88" r="1.9"/>
  </g>
  <circle cx="50" cy="51" r="4.2" fill="{MORADO}"/><circle cx="70" cy="51" r="4.2" fill="{MORADO}"/>
  <circle cx="51.4" cy="49.6" r="1.2" fill="#FFFFFF"/><circle cx="71.4" cy="49.6" r="1.2" fill="#FFFFFF"/>
  <circle cx="43" cy="58" r="3" fill="#DCCFF2"/><circle cx="77" cy="58" r="3" fill="#DCCFF2"/>
</svg>"""


def cara_nivel(nivel: str, tamano: int = 56) -> str:
    """Carita del mismo pulpo para cada nivel (diseño original)."""
    cabeza_relleno = "#E4DAF6" if nivel == "demoniaco" else LAVANDA
    # Partes comunes: tentáculos cortitos y cabeza.
    base = f"""
  <g fill="none" stroke="{MORADO}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M22 50 C15 54 10 53 8 58 C6 63 10 66 14 64"/>
    <path d="M30 54 C28 61 22 63 22 68 C22 73 28 73 28 69"/>
    <path d="M50 54 C52 61 58 63 58 68 C58 73 52 73 52 69"/>
    <path d="M58 50 C65 54 70 53 72 58 C74 63 70 66 66 64"/>
    <path d="M40 10 C54 10 64 21 63 35 C62 45 56 51 49 54 C44 56 36 56 31 54 C24 51 18 45 17 35 C16 21 26 10 40 10 Z" fill="{cabeza_relleno}"/>
  </g>"""
    linea = f'fill="none" stroke="{MORADO}" stroke-width="2.4" stroke-linecap="round"'
    if nivel == "facil":            # sonriente
        cara = f"""
  <circle cx="32" cy="33" r="3" fill="{MORADO}"/><circle cx="48" cy="33" r="3" fill="{MORADO}"/>
  <circle cx="27" cy="40" r="2.6" fill="#DCCFF2"/><circle cx="53" cy="40" r="2.6" fill="#DCCFF2"/>
  <path d="M33 41 Q40 48 47 41" {linea}/>"""
    elif nivel == "medio":          # concentrado
        cara = f"""
  <path d="M27 26 L36 29" {linea}/><path d="M53 26 L44 29" {linea}/>
  <circle cx="32" cy="34" r="2.5" fill="{MORADO}"/><circle cx="48" cy="34" r="2.5" fill="{MORADO}"/>
  <path d="M35 44 L45 44" {linea}/>"""
    elif nivel == "dificil":        # sudando
        cara = f"""
  <path d="M27 29 L35 26" {linea}/><path d="M53 29 L45 26" {linea}/>
  <circle cx="32" cy="34" r="3" fill="{MORADO}"/><circle cx="48" cy="34" r="3" fill="{MORADO}"/>
  <path d="M33 45 q2.5 -3 5 0 t5 0 t5 0" {linea}/>
  <path d="M61 19 C57.5 25 57.5 29 61 29 C64.5 29 64.5 25 61 19 Z" fill="#B9CDEF"
        stroke="{MORADO}" stroke-width="1.4"/>"""
    else:                           # demoníaco: ojos rojos y cuernitos
        cara = f"""
  <path d="M27 17 C22 11 22 6 25 2 C27 8 31 11 34 13 Z" fill="#4B3A80" stroke="#4B3A80"
        stroke-width="1.4" stroke-linejoin="round"/>
  <path d="M53 17 C58 11 58 6 55 2 C53 8 49 11 46 13 Z" fill="#4B3A80" stroke="#4B3A80"
        stroke-width="1.4" stroke-linejoin="round"/>
  <path d="M26 27 L36 31" {linea}/><path d="M54 27 L44 31" {linea}/>
  <circle cx="32" cy="35" r="3.4" fill="#C2334D"/><circle cx="48" cy="35" r="3.4" fill="#C2334D"/>
  <circle cx="33" cy="34" r="1" fill="#FFFFFF"/><circle cx="49" cy="34" r="1" fill="#FFFFFF"/>
  <path d="M32 43 Q40 50 48 43" {linea}/>
  <path d="M37 45.6 L38.4 49 L39.8 46.4" fill="#FFFFFF" stroke="{MORADO}" stroke-width="1.2"
        stroke-linejoin="round"/>"""
    nombre = gen.NIVELES[nivel]["nombre"]
    return (f'<svg width="{tamano}" height="{tamano}" viewBox="0 0 80 80" '
            f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Pulpo nivel {nombre}">'
            f"{base}{cara}</svg>")


# Patrón de fondo: fórmulas y figuras muy tenues (opacidad baja).
FONDO_SVG = """<svg xmlns='http://www.w3.org/2000/svg' width='560' height='560' viewBox='0 0 560 560'>
<g fill='none' stroke='#6F56B3' stroke-width='1.3' opacity='0.10'>
  <circle cx='470' cy='86' r='34'/><line x1='436' y1='86' x2='504' y2='86'/>
  <polygon points='52,262 132,262 52,198'/><rect x='52' y='250' width='12' height='12'/>
  <rect x='296' y='296' width='48' height='48' transform='rotate(18 320 320)'/>
  <polygon points='150,430 176,445 176,475 150,490 124,475 124,445'/>
  <path d='M392 540 Q440 400 488 540'/>
  <path d='M228 196 h88 M238 206 v-80'/>
  <path d='M238 196 C262 186 282 160 308 132'/>
  <ellipse cx='470' cy='360' rx='40' ry='18'/>
</g>
<g fill='#6F56B3' opacity='0.12' font-family='Georgia, serif' font-style='italic' font-size='19'>
  <text x='22' y='62'>x² + y² = r²</text>
  <text x='212' y='44'>(a + b)² = a² + 2ab + b²</text>
  <text x='160' y='286'>Δ = b² − 4ac</text>
  <text x='352' y='210'>f(x) = mx + b</text>
  <text x='24' y='372'>a(b + c) = ab + ac</text>
  <text x='300' y='452'>sen²θ + cos²θ = 1</text>
  <text x='206' y='544'>π ≈ 3,1416</text>
  <text x='40' y='530' font-size='30'>∑</text>
  <text x='478' y='292' font-size='24'>√2</text>
  <text x='116' y='150' font-size='28'>∫</text>
  <text x='380' y='128' font-size='18'>xᵐ · xⁿ = xᵐ⁺ⁿ</text>
</g></svg>"""


def css() -> str:
    fondo = quote(FONDO_SVG, safe="")
    return f"""
<style>
[data-testid="stAppViewContainer"] {{
  background-color: #FCFBFE;
  background-image: url("data:image/svg+xml;charset=utf-8,{fondo}");
  background-size: 560px 560px;
}}
[data-testid="stHeader"] {{ background: transparent; }}
/* Tarjetas blancas para que el fondo no estorbe la lectura */
[class*="st-key-tarjeta"] {{
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 1px 2px rgba(29, 26, 36, 0.04), 0 10px 28px rgba(111, 86, 179, 0.07);
}}
/* Botones secundarios y desplegables opacos */
[data-testid="stMain"] button[kind="secondary"],
[data-testid="stMain"] [data-testid="stBaseButton-secondary"] {{ background-color: #FFFFFF; }}
[data-testid="stMain"] [data-testid="stExpander"] details {{ background: rgba(255, 255, 255, 0.94); }}
/* Fórmulas largas: se pueden deslizar de lado en pantallas angostas */
.katex-display {{ overflow-x: auto; overflow-y: hidden; padding: 0.15rem 0; }}
.encabezado {{ display: flex; align-items: center; gap: 0.9rem; margin: 0.2rem 0 0.6rem; }}
.encabezado .sobre {{ font-size: 0.78rem; letter-spacing: 0.08em; text-transform: uppercase;
  color: #7C7391; }}
.encabezado .titulo {{ font-family: 'Fraunces', Georgia, serif; font-weight: 600;
  font-size: 2rem; line-height: 1.15; color: {TEXTO}; }}
.marca {{ display: flex; align-items: center; gap: 0.6rem; margin-bottom: 0.4rem; }}
.marca .nombre {{ font-family: 'Fraunces', Georgia, serif; font-weight: 600; font-size: 1.6rem;
  color: {TEXTO}; line-height: 1; }}
.marca .lema {{ font-size: 0.8rem; color: #7C7391; }}
.cara-nivel {{ position: relative; display: flex; justify-content: center; }}
.cara-nivel .sello {{ position: absolute; top: 0; right: 18%; background: {MORADO}; color: white;
  border-radius: 999px; font-size: 0.7rem; width: 1.15rem; height: 1.15rem;
  display: flex; align-items: center; justify-content: center; }}
.lista-gris {{ margin: 0.3rem 0 0.8rem; }}
.lista-gris .titulo-gris {{ font-size: 0.72rem; letter-spacing: 0.08em; text-transform: uppercase;
  color: #A39CB5; margin-bottom: 0.25rem; }}
.lista-gris .item-gris {{ color: #ABA5B9; font-size: 0.9rem; padding: 0.12rem 0 0.12rem 0.9rem;
  border-left: 2px solid #E4DEF0; cursor: not-allowed; user-select: none; }}
.puntos {{ display: flex; gap: 0.35rem; margin: 0.35rem 0; flex-wrap: wrap; }}
.punto {{ width: 1.05rem; height: 1.05rem; border-radius: 999px; border: 2px solid #D9D0EE; }}
.punto.bien {{ background: {MORADO}; border-color: {MORADO}; }}
.punto.mal {{ background: #FFFFFF; border-color: #C9A3B4; position: relative; }}
.punto.mal::after {{ content: "×"; position: absolute; inset: 0; display: flex;
  align-items: center; justify-content: center; font-size: 0.75rem; color: #B05A78; }}
.sello-aprobado {{ display: inline-block; background: {LAVANDA}; color: #4B3A80;
  border: 1px solid #D9D0EE; border-radius: 999px; padding: 0.15rem 0.7rem;
  font-size: 0.85rem; font-weight: 600; }}
.semilla {{ font-size: 0.75rem; color: #9A93AD; }}
</style>"""


# =============================================================================
# 3. Estado de la sesión y acciones de los botones
# =============================================================================
def iniciar_estado():
    ss = st.session_state
    ss.setdefault("nivel", "facil")
    ss.setdefault("ejercicio", None)       # el gen.Ejercicio que se está mostrando
    ss.setdefault("ver_respuesta", False)
    ss.setdefault("ver_pasos", False)
    ss.setdefault("pistas", 0)             # pasos revelados como pista (nivel Medio)
    ss.setdefault("calificado", None)      # None, True (bien) o False (mal)
    ss.setdefault("historial", {})         # (modulo, nivel) -> [True, False, ...]
    ss.setdefault("aprobados", set())      # {(modulo, nivel), ...}
    ss.setdefault("ejemplo_visto", set())  # módulos cuyo ejemplo de Fácil ya se vio
    ss.setdefault("es_mezcla", False)
    ss.setdefault("seleccion_previa", None)


def limpiar_vista():
    ss = st.session_state
    ss.ver_respuesta = False
    ss.ver_pasos = False
    ss.pistas = 0
    ss.calificado = None


def nuevo_ejercicio(modulo: str | None = None, semilla: int | None = None, mezcla: bool = False):
    ss = st.session_state
    modulo = modulo or ss.modulo
    ss.ejercicio = gen.generar(modulo, ss.nivel, semilla)
    ss.es_mezcla = mezcla
    limpiar_vista()
    # En Mezcla no se marca el ejemplo como visto: así el módulo sorteado
    # sigue mostrando su ejemplo resuelto cuando lo elijas directamente.
    if ss.nivel == "facil" and not mezcla:
        ss.ejemplo_visto.add(modulo)


def ejercicio_mezcla():
    nuevo_ejercicio(random.choice(list(gen.MODULOS)), mezcla=True)


def repetir_semilla():
    nuevo_ejercicio(semilla=int(st.session_state.semilla_a_repetir))


def elegir_nivel(nivel: str):
    st.session_state.nivel = nivel


def mostrar_respuesta():
    st.session_state.ver_respuesta = True


def mostrar_pasos():
    st.session_state.ver_pasos = True


def dar_pista():
    st.session_state.pistas += 1


def nivel_aprobado(historial: list[bool]) -> bool:
    return sum(historial[-VENTANA:]) >= APROBAR_CON


def calificar(bien: bool):
    ss = st.session_state
    if ss.calificado is not None or ss.ejercicio is None:
        return                              # cada ejercicio se califica una sola vez
    ss.calificado = bien
    clave = (ss.ejercicio.modulo, ss.ejercicio.nivel)
    ss.historial.setdefault(clave, []).append(bien)
    if nivel_aprobado(ss.historial[clave]):
        ss.aprobados.add(clave)


def revisar_cambio_de_seleccion():
    """Si cambió el módulo o el nivel, se prepara un ejercicio nuevo
    (o el ejemplo resuelto, si es Fácil y aún no se ha visto)."""
    ss = st.session_state
    seleccion = (ss.modulo, ss.nivel)
    if seleccion == ss.seleccion_previa:
        return
    ss.seleccion_previa = seleccion
    if ss.nivel == "facil" and ss.modulo not in ss.ejemplo_visto:
        ss.ejercicio = None                 # se muestra primero el ejemplo resuelto
        ss.es_mezcla = False
        limpiar_vista()
    else:
        nuevo_ejercicio()


# =============================================================================
# 4. Barra lateral
# =============================================================================
def lista_gris(titulo: str, elementos: list[str]) -> str:
    items = "".join(f'<div class="item-gris">{e}</div>' for e in elementos)
    return f'<div class="lista-gris"><div class="titulo-gris">{titulo}</div>{items}</div>'


def barra_lateral():
    ss = st.session_state
    with st.sidebar:
        st.markdown(
            f'<div class="marca">{logo_pulpo(64)}<div><div class="nombre">Pulpo</div>'
            f'<div class="lema">Práctica de álgebra</div></div></div>',
            unsafe_allow_html=True,
        )

        st.markdown("**Nivel**")
        modulo_actual = ss.get("modulo", next(iter(gen.MODULOS)))
        with st.container(horizontal=True, wrap=True, gap="small"):
            for nivel in gen.NIVELES:
                with st.container(width=112, gap="small"):
                    sello = ('<span class="sello">✓</span>'
                             if (modulo_actual, nivel) in ss.aprobados else "")
                    st.markdown(f'<div class="cara-nivel">{cara_nivel(nivel)}{sello}</div>',
                                unsafe_allow_html=True)
                    st.button(gen.NIVELES[nivel]["nombre"], key=f"nivel_{nivel}",
                              type="primary" if ss.nivel == nivel else "secondary",
                              on_click=elegir_nivel, args=(nivel,), width="stretch")

        st.markdown("**Álgebra**")
        st.radio("Módulo", options=list(gen.MODULOS), key="modulo",
                 format_func=lambda k: gen.MODULOS[k].nombre, label_visibility="collapsed")
        st.markdown(lista_gris("Próximamente", PROXIMOS_MODULOS), unsafe_allow_html=True)
        st.markdown(lista_gris("Otras ramas", OTRAS_RAMAS), unsafe_allow_html=True)

        with st.expander("Repetir un ejercicio por su semilla"):
            st.number_input("Semilla", min_value=0, step=1, value=0, key="semilla_a_repetir")
            st.button("Cargar ese ejercicio", key="btn_repetir", on_click=repetir_semilla,
                      width="stretch")
            st.caption("Usa el módulo y el nivel elegidos arriba.")


# =============================================================================
# 5. Contenido central
# =============================================================================
def mostrar_lista_de_pasos(pasos: list, hasta: int | None = None):
    """Muestra los pasos 1..hasta (el paso 0 es el enunciado), cada uno con su explicación."""
    hasta = len(pasos) - 1 if hasta is None else hasta
    for i, paso in enumerate(pasos[1:hasta + 1], start=1):
        st.markdown(f"**Paso {i}.** {paso.explicacion}")
        st.latex("= " + paso.latex)


def encabezado(modulo: str, nivel: str):
    info = gen.MODULOS[modulo]
    st.markdown(
        f'<div class="encabezado">{cara_nivel(nivel, 62)}<div>'
        f'<div class="sobre">Álgebra · Nivel {gen.NIVELES[nivel]["nombre"]}</div>'
        f'<div class="titulo">{info.nombre}</div></div></div>',
        unsafe_allow_html=True,
    )
    with st.expander("Teoría en corto"):
        st.markdown(info.teoria)


def ejemplo_resuelto(modulo: str):
    ejemplo = gen.generar(modulo, "facil", SEMILLA_EJEMPLO)
    with st.container(border=True, key="tarjeta_ejemplo"):
        st.markdown("**Ejemplo resuelto** · míralo con calma antes de tu primer ejercicio.")
        st.markdown(ejemplo.instruccion)
        st.latex(ejemplo.enunciado_latex)
        mostrar_lista_de_pasos(ejemplo.pasos)
        st.markdown("**Respuesta:**")
        st.latex(ejemplo.respuesta_latex)


def tarjeta_ejercicio(ej: gen.Ejercicio):
    ss = st.session_state
    with st.container(border=True, key="tarjeta_ejercicio"):
        if ss.es_mezcla:
            st.caption(f"🎲 Mezcla · {gen.MODULOS[ej.modulo].nombre}")
        st.markdown(ej.instruccion)
        st.latex(ej.enunciado_latex)
        if ej.tipo == "encuentra_el_error":
            mostrar_lista_de_pasos(ej.solucion_con_error)
        st.markdown(
            f'<div class="semilla">Semilla {ej.semilla} · {gen.MODULOS[ej.modulo].nombre} · '
            f'{gen.NIVELES[ej.nivel]["nombre"]}</div>',
            unsafe_allow_html=True,
        )


def botones_principales(ej: gen.Ejercicio | None):
    ss = st.session_state
    ayuda = gen.NIVELES[ss.nivel]["ayuda"]
    fila = st.container(horizontal=True, wrap=True, gap="small")
    fila.button("Nuevo ejercicio", key="btn_nuevo", on_click=nuevo_ejercicio, type="primary",
              icon=":material/refresh:")
    fila.button("Ver respuesta", key="btn_respuesta", on_click=mostrar_respuesta,
              disabled=ej is None or ss.ver_respuesta, icon=":material/visibility:")
    # En Difícil y Demoníaco los pasos solo se ven al final (después de la respuesta).
    pasos_bloqueados = ej is None or ss.ver_pasos or (ayuda == "final" and not ss.ver_respuesta)
    fila.button("Ver pasos", key="btn_pasos", on_click=mostrar_pasos, disabled=pasos_bloqueados,
              icon=":material/format_list_numbered:")
    fila.button("Mezcla", key="btn_mezcla", on_click=ejercicio_mezcla, icon=":material/shuffle:",
              help="Un ejercicio de cualquiera de los tres módulos, en este nivel.")
    if ej is not None and ayuda == "final" and not ss.ver_respuesta:
        st.caption("En este nivel no hay pistas: los pasos se ven al final, después de la respuesta.")


def pistas_medio(ej: gen.Ejercicio):
    """Nivel Medio: pasos uno por uno, solo si se piden."""
    ss = st.session_state
    total = len(ej.pasos) - 1
    if ss.ver_pasos:
        return
    if ss.pistas:
        with st.container(border=True, key="tarjeta_pistas"):
            st.markdown("**Pistas**")
            mostrar_lista_de_pasos(ej.pasos, hasta=ss.pistas)
    if ss.pistas < total:
        st.button(f"Pista: ver el siguiente paso ({ss.pistas + 1} de {total})", key="btn_pista",
                  on_click=dar_pista, icon=":material/lightbulb:")


def tarjeta_respuesta(ej: gen.Ejercicio):
    ss = st.session_state
    with st.container(border=True, key="tarjeta_respuesta"):
        if ej.tipo == "encuentra_el_error":
            st.markdown(f"**El error está en el paso {ej.indice_paso_erroneo}.**")
            st.markdown(ej.explicacion_error)
            st.markdown("**Respuesta correcta:**")
        else:
            st.markdown("**Respuesta:**")
        st.latex(ej.respuesta_latex)
        if ss.calificado is None:
            st.markdown("¿Cómo te fue?")
            fila = st.container(horizontal=True, wrap=True, gap="small")
            fila.button("Lo tuve bien", key="btn_bien", on_click=calificar, args=(True,),
                        icon=":material/check_circle:")
            fila.button("Lo tuve mal", key="btn_mal", on_click=calificar, args=(False,),
                        icon=":material/cancel:")
        else:
            st.caption("Anotado. " + ("¡Bien hecho!" if ss.calificado else
                                      "Mira los pasos y busca dónde se torció el camino."))


def progreso(modulo: str, nivel: str):
    ss = st.session_state
    historial = ss.historial.get((modulo, nivel), [])
    ultimos = historial[-VENTANA:]
    puntos = "".join(f'<span class="punto {"bien" if r else "mal"}"></span>' for r in ultimos)
    puntos += '<span class="punto"></span>' * (VENTANA - len(ultimos))
    st.markdown(
        f"**Progreso** · {gen.MODULOS[modulo].nombre}, {gen.NIVELES[nivel]['nombre']}: "
        f"{sum(ultimos)} de {len(ultimos)} bien (últimos {VENTANA})"
        f'<div class="puntos">{puntos}</div>',
        unsafe_allow_html=True,
    )
    if (modulo, nivel) in ss.aprobados:
        st.markdown('<span class="sello-aprobado">✓ Nivel aprobado</span>', unsafe_allow_html=True)
    else:
        st.caption(f"Con {APROBAR_CON} de {VENTANA} bien, el nivel queda aprobado. "
                   "El progreso dura mientras la página esté abierta.")


def contenido_central():
    ss = st.session_state
    ej = ss.ejercicio
    modulo = ej.modulo if ej else ss.modulo
    encabezado(modulo, ss.nivel)

    if ej is None:
        ejemplo_resuelto(ss.modulo)
        botones_principales(None)
        return

    tarjeta_ejercicio(ej)
    botones_principales(ej)
    if gen.NIVELES[ss.nivel]["ayuda"] == "pistas":
        pistas_medio(ej)
    if ss.ver_respuesta:
        tarjeta_respuesta(ej)
    if ss.ver_pasos:
        with st.container(border=True, key="tarjeta_pasos"):
            st.markdown("**Solución paso a paso**")
            st.latex(ej.pasos[0].latex)
            mostrar_lista_de_pasos(ej.pasos)
    st.divider()
    progreso(ej.modulo, ej.nivel)


# =============================================================================
# Programa principal
# =============================================================================
st.html(css())
iniciar_estado()
barra_lateral()
revisar_cambio_de_seleccion()
contenido_central()
