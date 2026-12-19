# 🐙 Pulpo · Práctica de álgebra

Página web para practicar álgebra **pensando solo**, como quien entrena ajedrez:

1. Abres la página en la tablet, en pantalla dividida junto a tu app de escritura.
2. Lees el ejercicio y lo resuelves a mano.
3. Pulsas **Ver respuesta** y luego **Ver pasos**: cada paso trae una explicación corta.
4. Marcas **Lo tuve bien** o **Lo tuve mal**. Lo valioso es ver *dónde* te equivocaste.

Todos los ejercicios son **originales**: los genera un programa en Python y **SymPy**
(una librería de matemática simbólica) calcula la respuesta y comprueba que cada paso sea
equivalente al anterior. Si un ejercicio sale raro o trivial, se descarta y se genera otro.

## Qué trae esta versión

| Módulo | Qué se practica |
|---|---|
| Términos semejantes | Reducir términos semejantes |
| Suma y resta de polinomios | Quitar paréntesis (y corchetes en Demoníaco) y reducir |
| Multiplicación | Monomios, monomio por polinomio y polinomio por polinomio |

| Nivel | Números | Signos | Letras | Ayuda en la página |
|---|---|---|---|---|
| 😊 Fácil | enteros 1 a 9 | solo positivos | una | ejemplo resuelto antes del primer ejercicio |
| 😐 Medio | enteros −12 a 12 | mezclados (y el "1 invisible": x es 1x) | una | pistas: pasos uno por uno |
| 😰 Difícil | enteros −20 a 20 | a menudo el negativo pesa más | una o dos | pasos solo al final |
| 😈 Demoníaco | fracciones (denominadores 2 a 6) | mezclados y anidados | dos o tres | pasos solo al final |

En **Demoníaco** (suma/resta y multiplicación), más o menos 1 de cada 3 ejercicios es
**"encuentra el error"**: se muestra una solución completa con *un* paso equivocado, con
errores típicos de estudiantes reales (no cambiar todos los signos al restar, menos por menos
dando menos, multiplicar en vez de sumar semejantes, sumar los exponentes al sumar semejantes,
olvidar que `x` es `x¹`).

Otras cosas de la página:

- **Mezcla**: un ejercicio de cualquiera de los tres módulos, en el nivel elegido.
- **Progreso**: los últimos 10 intentos por módulo y nivel; con 8 de 10 bien el nivel queda
  *aprobado*. Ojo: el progreso se borra al recargar la página (no hay base de datos todavía).
- **Semilla**: cada ejercicio muestra su número de semilla en pequeño. Con la opción
  *Repetir un ejercicio por su semilla* (barra lateral) vuelve a salir exactamente igual.

## Correrlo en tu computador

Necesitas Python 3.10 o más nuevo. En una terminal, dentro de la carpeta del proyecto:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Se abre el navegador en `http://localhost:8501`. Para detenerlo: `Ctrl + C` en la terminal.

### Correr las pruebas

```bash
pip install pytest
pytest
```

Las pruebas generan 300 ejercicios por cada módulo y nivel y revisan que los pasos sean
equivalentes, que la respuesta sea correcta, que no haya ejercicios triviales y que se
respeten las palancas de cada nivel. También abren la página sin navegador y pulsan todos
los botones. Tarda menos de un minuto.

## Publicarlo gratis (GitHub + Streamlit Community Cloud)

Así la página queda en internet con una dirección tipo `https://tu-nombre.streamlit.app` y la
abres desde la tablet. Solo se hace una vez.

### Paso 1 · Crear el repositorio en GitHub

1. Crea una cuenta en [github.com](https://github.com) (si no tienes).
2. Arriba a la derecha, pulsa **+** → **New repository**.
3. Nombre: `algebra-pulpo`. Marca **Public** (es lo más sencillo). Pulsa **Create repository**.

### Paso 2 · Subir los archivos (sin instalar nada)

1. En la página del repositorio recién creado, pulsa **uploading an existing file**
   (o **Add file → Upload files**).
2. Arrastra **todos** los archivos y carpetas del proyecto: `app.py`, `generador.py`,
   `requirements.txt`, `README.md`, `pytest.ini`, `.gitignore`, la carpeta `tests` y la
   carpeta `.streamlit`. **No** subas las carpetas `__pycache__` ni `.pytest_cache`: al subir
   por la web, GitHub no aplica el `.gitignore`.
3. Abajo, pulsa **Commit changes**.
4. **Revisa que exista `.streamlit/config.toml`** en el repositorio. Las carpetas que empiezan
   con punto a veces no se suben al arrastrarlas (en Mac están ocultas; `Cmd + Shift + .` las
   muestra). Si falta: **Add file → Create new file**, escribe como nombre
   `.streamlit/config.toml` (al escribir la `/` GitHub crea la carpeta), pega el contenido
   del archivo y pulsa **Commit changes**. Sin este archivo la página funciona, pero sin los
   colores ni las fuentes.

> Si más adelante aprendes `git`, lo equivalente es:
> `git init`, `git add .`, `git commit -m "Primera versión"`, `git branch -M main`,
> `git remote add origin https://github.com/TU-USUARIO/algebra-pulpo.git` y `git push -u origin main`.

### Paso 3 · Publicar en Streamlit Community Cloud

1. Entra a [share.streamlit.io](https://share.streamlit.io) y pulsa **Continue with GitHub**.
   Acepta los permisos que pide.
2. Arriba a la derecha, pulsa **Create app**.
3. Cuando pregunte si ya tienes una app, elige **Yup, I have an app**.
4. Llena el formulario:
   - **Repository**: `TU-USUARIO/algebra-pulpo`
   - **Branch**: `main`
   - **Main file path**: `app.py`
   - **App URL** (opcional): un nombre corto, por ejemplo `pulpo-algebra`.
5. En **Advanced settings**, deja **Python 3.12** (o el que salga por defecto) y pulsa **Save**.
6. Pulsa **Deploy**. La primera vez tarda unos minutos mientras instala Streamlit y SymPy.

Listo: ya tienes tu dirección `https://....streamlit.app`.

- **Cada vez que cambies un archivo en GitHub**, la página se actualiza sola.
- Si la página pasa un tiempo sin visitas, se "duerme". Al abrirla aparece un botón para
  despertarla; espera unos segundos.

### Paso 4 · En la tablet

Abre la dirección en el navegador y usa **Agregar a pantalla de inicio** para tenerla como
una app. Ponla en pantalla dividida con tu app de escritura. En pantallas angostas la barra
lateral (niveles y módulos) se esconde: ábrela con la flecha `>>` de arriba a la izquierda.

## Estructura de archivos

```
algebra-pulpo/
├── app.py                 # La página (Streamlit): solo muestra; no hace matemática
├── generador.py           # La matemática: ejercicios, respuestas y pasos verificados con SymPy
├── requirements.txt       # Librerías que instala Streamlit Cloud
├── pytest.ini             # Configuración de las pruebas
├── .gitignore             # Archivos que git no debe subir
├── .streamlit/
│   └── config.toml        # Tema: colores, fuentes, bordes redondeados
└── tests/
    ├── test_generador.py  # Pruebas de la matemática
    ├── test_app.py        # Prueba de humo de la página
    └── lector_latex.py    # Ayudante: convierte el LaTeX mostrado en SymPy para verificarlo
```

### Cómo está organizado `generador.py`

- **`NIVELES`** (arriba del archivo): el único lugar con las palancas de dificultad
  (rangos de números, signos, letras, trampas, términos por módulo). Para cambiar la
  dificultad, cambia los números ahí.
- **`Termino`**: un coeficiente (fracción exacta) con su parte literal.
- **Clases `N...`** (`NSuma`, `NGrupo`, `NSumaCoefs`...): cada paso se arma con ellas. Cada una
  sabe escribirse en LaTeX (`.tex()`) y convertirse en SymPy (`.expr()`), así lo que se ve y
  lo que se verifica salen del mismo lugar.
- **`_pasos_reduccion`**: los pasos de reducir semejantes, compartidos por los tres módulos.
- **Una función generadora por módulo** (`_generar_lenguaje`, `_generar_suma_resta`,
  `_generar_multiplicacion`) y el registro **`MODULOS`** al final.
- **`generar(modulo, nivel, semilla)`**: la función que usa la página.

Puedes probarlo en un notebook:

```python
from generador import generar
ej = generar("multiplicacion", "dificil", semilla=7)
print(ej.enunciado_latex, "=", ej.respuesta_latex)
for paso in ej.pasos:
    print(paso.explicacion, "→", paso.latex)
```

## Cómo agregar un módulo nuevo (ejemplo: división)

1. **Palancas**: en `NIVELES`, agrega en cada nivel una entrada `"division": {...}` con la
   estructura que quieras (por ejemplo, cuántos términos tiene el dividendo).
2. **Generador**: escribe en `generador.py` una función con esta forma:

   ```python
   def _generar_division(rng, nivel, con_error):
       cfg = NIVELES[nivel]
       est = cfg["division"]
       # 1) Arma la estructura usando rng (nunca random directamente) y _coef(rng, cfg).
       # 2) Arma el enunciado como un Nodo (por ejemplo con NSuma, NGrupo...).
       # 3) Arma los pasos: pasos[0] = Paso(enunciado.tex(), "Ejercicio original.", enunciado.expr())
       #    y luego un _paso(nodo, "explicación") por cada paso.
       # 4) datos = _datos_basicos(lista_de_terminos_del_enunciado)
       #    datos["estructura"] = {...}; datos["grupo_cancelado"] = False
       return _Borrador(enunciado, pasos, datos)
   ```

   Si un ejercicio no sirve, lanza `raise _Descartar("motivo")` y se genera otro.
3. **Registro**: agrégalo en `MODULOS` con su nombre, teoría corta e instrucción.
4. **Página**: quita "División" de la lista `PROXIMOS_MODULOS` en `app.py`. Nada más: la
   página lee los módulos de `MODULOS`.
5. **Pruebas**: corre `pytest`. Las pruebas recorren `MODULOS` solas, así que el módulo nuevo
   queda probado con 300 semillas por nivel. Agrega sus palancas propias en
   `revisar_palancas` si las necesita.

Nota: hoy la respuesta se escribe como polinomio. Si un módulo nuevo tiene resultados que no
son polinomios (por ejemplo, una división con residuo), habrá que adaptar `_armar`.

## Limitaciones conocidas

- El progreso vive en la sesión: se pierde al recargar la página o al cerrarla.
- No hay cuentas de usuario ni guardado; tampoco se bloquean niveles.
- El texto de los pasos es fijo por tipo de paso (no hay tutor con IA todavía).
- En fórmulas muy largas (Demoníaco), en pantallas angostas la fórmula se desliza de lado.
