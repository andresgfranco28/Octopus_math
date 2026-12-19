"""
generador.py — Generador de ejercicios ORIGINALES de álgebra (solo matemática).

Este archivo NO importa Streamlit: se puede usar desde la página, desde un
notebook o desde las pruebas.

Cómo funciona, en cuatro ideas
------------------------------
1. `generar(modulo, nivel, semilla)` crea un `random.Random(semilla)`. Con la
   misma semilla siempre sale exactamente el mismo ejercicio.
2. La función del módulo arma la ESTRUCTURA del ejercicio (una lista de
   términos, de polinomios o de factores) respetando las palancas de NIVELES.
3. Con esa estructura se construyen los pasos. Cada paso es un pequeño árbol
   (las clases `N...`) que sabe escribirse en LaTeX (para mostrarlo) y
   convertirse en expresión de SymPy (para verificarlo). Lo que se ve y lo que
   se verifica salen del mismo lugar.
4. SymPy calcula la respuesta (expand) y comprueba que cada paso sea
   equivalente al anterior. Si algo falla, o el ejercicio es trivial, se
   descarta y se genera otro (hasta MAX_INTENTOS).

Ejemplo de uso:
    >>> from generador import generar
    >>> ej = generar("lenguaje", "facil", semilla=7)
    >>> ej.enunciado_latex, ej.respuesta_latex
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import product
from math import lcm
from typing import Callable

import sympy as sp

# =============================================================================
# 1. NIVELES — el ÚNICO lugar donde están las palancas de dificultad
# =============================================================================
# Palancas comunes (números, signos, letras, trampas, ayuda) y, al final de
# cada nivel, cómo interpreta cada módulo la palanca "términos".
NIVELES: dict[str, dict] = {
    "facil": {
        "nombre": "Fácil",
        # --- Números y signos ---
        "numeros": "enteros",        # "enteros" o "fracciones"
        "coef_max": 9,               # valor absoluto máximo de un coeficiente
        "negativos": False,          # solo positivos
        "denominadores": (),         # solo se usa con fracciones
        "numerador_max": 0,
        # --- Letras distintas en el ejercicio: (mínimo, máximo) ---
        "letras": (1, 1),
        # --- Trampas ---
        "evitar_coef_uno": True,     # nada de "1 invisible" (x = 1x): esa trampa es de Medio
        "prob_coef_uno": 0.0,        # probabilidad de meter a propósito un coeficiente ±1
        "prob_negativo_mayor": 0.0,  # prob. de que en un grupo de semejantes el negativo pese más
        "prob_encuentra_error": 0.0, # prob. de ejercicio "encuentra el error"
        # --- Ayuda en la página (la usa app.py) ---
        "ayuda": "ejemplo",          # ejemplo resuelto antes del primer ejercicio
        # --- Estructura por módulo ---
        "lenguaje": {"terminos": (2, 3), "grupos": (1, 2), "grado_max": 2},
        "suma_resta": {"polinomios": 2, "terminos_por_polinomio": (2, 3), "grado_max": 2,
                       "prob_resta": 0.0, "al_menos_una_resta": False},
        "multiplicacion": {"forma": "monomios", "factores": (2, 3), "exponentes": (2, 4),
                           "coef_max_3_factores": 5},
    },
    "medio": {
        "nombre": "Medio",
        "numeros": "enteros",
        "coef_max": 12,
        "negativos": True,
        "denominadores": (),
        "numerador_max": 0,
        "letras": (1, 1),
        "evitar_coef_uno": False,
        "prob_coef_uno": 0.7,        # trampa: x es 1x
        "prob_negativo_mayor": 0.0,
        "prob_encuentra_error": 0.0,
        "ayuda": "pistas",           # pasos uno por uno, si se piden
        "lenguaje": {"terminos": (3, 4), "grupos": (1, 2), "grado_max": 3},
        "suma_resta": {"polinomios": 2, "terminos_por_polinomio": (3, 4), "grado_max": 3,
                       "prob_resta": 0.7, "al_menos_una_resta": False},
        # coef_max más bajo en multiplicación para que la aritmética no tape el álgebra
        "multiplicacion": {"forma": "monomio_por_polinomio", "terminos_polinomio": (2, 3),
                           "coef_max": 9},
    },
    "dificil": {
        "nombre": "Difícil",
        "numeros": "enteros",
        "coef_max": 20,
        "negativos": True,
        "denominadores": (),
        "numerador_max": 0,
        "letras": (1, 2),
        "evitar_coef_uno": False,
        "prob_coef_uno": 0.0,
        "prob_negativo_mayor": 0.6,  # a menudo el negativo tiene mayor valor absoluto
        "prob_encuentra_error": 0.0,
        "ayuda": "final",            # solo pasos al final
        "lenguaje": {"terminos": (4, 6), "grupos": (2, 3), "grado_max": 3,
                     "trampa_exponente_uno": True},   # aparecen x y x² juntos
        "suma_resta": {"polinomios": 3, "terminos_por_polinomio": (2, 3), "grado_max": 3,
                       "prob_resta": 0.5, "al_menos_una_resta": True,
                       "grados_faltantes": True},
        "multiplicacion": {"forma": "polinomio_por_polinomio", "terminos_segundo": (2, 4),
                           "coef_max": 9, "prob_grado_faltante": 0.5},
    },
    "demoniaco": {
        "nombre": "Demoníaco",
        "numeros": "fracciones",
        "coef_max": None,
        "negativos": True,
        "denominadores": (2, 3, 4, 5, 6),
        "numerador_max": 5,
        "letras": (2, 3),
        "evitar_coef_uno": False,
        "prob_coef_uno": 0.0,
        "prob_negativo_mayor": 0.0,
        "prob_encuentra_error": 1 / 3,
        "ayuda": "final",
        "lenguaje": {"terminos": (5, 7), "grupos": (2, 3), "grado_max": 3,
                     "semejantes_falsos": True},       # x²y frente a xy²
        "suma_resta": {"anidado": True, "terminos": (5, 7)},  # paréntesis dentro de corchetes
        "multiplicacion": {"forma": "polinomio_por_polinomio", "terminos_segundo": (3, 3)},
    },
}

MAX_INTENTOS = 300

# Letras que se usan según cuántas pida el nivel.
LETRAS_SOLAS = ("x", "a", "m", "y", "b", "n")
GRUPOS_DE_LETRAS = {
    2: (("x", "y"), ("a", "b"), ("m", "n")),
    3: (("x", "y", "z"), ("a", "b", "c"), ("m", "n", "p")),
}

# Errores típicos (documentados en estudiantes reales) para "encuentra el error".
ERRORES_POR_MODULO = {
    "suma_resta": ("no_cambiar_signos", "signo_solo_primero", "menos_por_menos",
                   "multiplicar_en_vez_de_sumar", "sumar_exponentes"),
    "multiplicacion": ("menos_por_menos", "olvidar_exponente_uno",
                       "multiplicar_en_vez_de_sumar", "sumar_exponentes"),
}
# Estos dos errores se cometen al reducir términos semejantes (los mete _pasos_reduccion).
ERRORES_DE_REDUCCION = ("multiplicar_en_vez_de_sumar", "sumar_exponentes")


class _Descartar(Exception):
    """Se lanza cuando un ejercicio no sirve; generar() prueba con otro."""


# =============================================================================
# 2. Lo que devuelve el generador
# =============================================================================
@dataclass
class Paso:
    """Un paso de la solución: LaTeX para mostrar y explicación corta."""
    latex: str
    explicacion: str
    # Expresión de SymPy equivalente a lo que se muestra (para verificar).
    expr: sp.Expr | None = field(default=None, repr=False, compare=False)


@dataclass
class Ejercicio:
    modulo: str
    nivel: str
    semilla: int
    tipo: str                     # "resolver" o "encuentra_el_error"
    instruccion: str              # texto corto que va arriba del ejercicio
    enunciado_latex: str
    respuesta_latex: str
    respuesta: sp.Expr            # calculada por SymPy, nunca a mano
    pasos: list[Paso]             # solución correcta; pasos[0] es el enunciado
    enunciado: sp.Expr | None = field(default=None, repr=False)
    solucion_con_error: list[Paso] | None = None
    indice_paso_erroneo: int | None = None   # índice dentro de solucion_con_error
    explicacion_error: str | None = None
    datos: dict = field(default_factory=dict, repr=False)  # metadatos (palancas, etc.)


# =============================================================================
# 3. Términos: coeficiente (fracción exacta) + parte literal
# =============================================================================
# La parte literal es una tupla ordenada de (letra, exponente): x²y -> (("x", 2), ("y", 1)).
Literal = tuple[tuple[str, int], ...]


def hacer_literal(exponentes: dict[str, int]) -> Literal:
    """{"y": 1, "x": 2} -> (("x", 2), ("y", 1)). Quita los exponentes 0."""
    return tuple(sorted((letra, e) for letra, e in exponentes.items() if e != 0))


@dataclass(frozen=True)
class Termino:
    coef: Fraction
    literal: Literal = ()

    def __neg__(self) -> "Termino":
        return Termino(-self.coef, self.literal)

    def __mul__(self, otro: "Termino") -> "Termino":
        exps = dict(self.literal)
        for letra, e in otro.literal:
            exps[letra] = exps.get(letra, 0) + e     # los exponentes se suman
        return Termino(self.coef * otro.coef, hacer_literal(exps))

    @property
    def grado(self) -> int:
        return sum(e for _, e in self.literal)


def termino(coef, **exponentes) -> Termino:
    """Atajo legible: termino("1/2", x=2, y=1) es (1/2)x²y; termino(-6) es -6."""
    return Termino(Fraction(coef), hacer_literal(exponentes))


_ABC = "abcdefghijklmnopqrstuvwxyz"


def _clave_orden(literal: Literal):
    """Orden de presentación: mayor grado primero; a igual grado, x²y antes que xy²."""
    exps = dict(literal)
    return (-sum(exps.values()), tuple(-exps.get(letra, 0) for letra in _ABC))


def _multiplicar_literal(a: Literal, b: Literal) -> Literal:
    return (Termino(Fraction(1), a) * Termino(Fraction(1), b)).literal


# ---------- LaTeX y SymPy de un término ----------
def tex_numero(c: Fraction) -> str:
    if c.denominator == 1:
        return str(c.numerator)
    signo = "-" if c < 0 else ""
    return f"{signo}\\frac{{{abs(c.numerator)}}}{{{c.denominator}}}"


def tex_literal(literal: Literal) -> str:
    return "".join(letra if e == 1 else f"{letra}^{{{e}}}" for letra, e in literal)


def tex_termino(t: Termino) -> str:
    lit = tex_literal(t.literal)
    if not lit:
        return tex_numero(t.coef)
    if t.coef == 1:
        return lit                  # 1x se escribe x
    if t.coef == -1:
        return "-" + lit
    return tex_numero(t.coef) + lit


_SIMBOLOS: dict[str, sp.Symbol] = {}


def simbolo(letra: str) -> sp.Symbol:
    if letra not in _SIMBOLOS:
        _SIMBOLOS[letra] = sp.Symbol(letra)
    return _SIMBOLOS[letra]


def a_racional(c: Fraction) -> sp.Rational:
    return sp.Rational(c.numerator, c.denominator)


def expr_literal(literal: Literal) -> sp.Expr:
    return sp.Mul(*[simbolo(letra) ** e for letra, e in literal])


def expr_termino(t: Termino) -> sp.Expr:
    return a_racional(t.coef) * expr_literal(t.literal)


# =============================================================================
# 4. Nodos: cada uno sabe dar su LaTeX (.tex) y su expresión SymPy (.expr)
# =============================================================================
_DELIMITADORES = {
    "()": (r"\left(", r"\right)"),
    "[]": (r"\left[", r"\right]"),
    "{}": (r"\left\{", r"\right\}"),
}
NOMBRE_DELIMITADOR = {"()": "paréntesis", "[]": "corchetes", "{}": "llaves"}


class Nodo:
    def tex(self) -> str:
        raise NotImplementedError

    def expr(self) -> sp.Expr:
        raise NotImplementedError


@dataclass
class NTermino(Nodo):
    """Un término tal cual: -3x^{2}."""
    t: Termino

    def tex(self):
        return tex_termino(self.t)

    def expr(self):
        return expr_termino(self.t)


@dataclass
class NFraccion(Nodo):
    """Número escrito como fracción SIN simplificar (6/12), para el común denominador."""
    num: int
    den: int

    def tex(self):
        if self.den == 1:
            return str(self.num)
        signo = "-" if self.num < 0 else ""
        return f"{signo}\\frac{{{abs(self.num)}}}{{{self.den}}}"

    def expr(self):
        return sp.Rational(self.num, self.den)


@dataclass
class NSuma(Nodo):
    """Suma de partes. Si una parte empieza con '-', se escribe ' - ' en vez de ' + -'."""
    partes: list

    def tex(self):
        if not self.partes:
            return "0"
        texto = self.partes[0].tex()
        for parte in self.partes[1:]:
            s = parte.tex()
            texto += (" - " + s[1:]) if s.startswith("-") else (" + " + s)
        return texto

    def expr(self):
        return sp.Add(*[p.expr() for p in self.partes])


@dataclass
class NGrupo(Nodo):
    """Signo de agrupación con su signo delante: -\\left(...\\right)."""
    interior: Nodo
    signo: int = 1
    tipo: str = "()"

    def tex(self):
        abre, cierra = _DELIMITADORES[self.tipo]
        return ("-" if self.signo < 0 else "") + abre + self.interior.tex() + cierra

    def expr(self):
        return self.signo * self.interior.expr()


@dataclass
class NProducto(Nodo):
    """Factores escritos uno al lado del otro: 2x\\left(...\\right)."""
    factores: list

    def tex(self):
        return "".join(f.tex() for f in self.factores)

    def expr(self):
        return sp.Mul(*[f.expr() for f in self.factores])


@dataclass
class NSumaCoefs(Nodo):
    """(3 + 5 - 2)x: los coeficientes de un grupo de semejantes, sumados, por la parte literal."""
    coefs: list          # nodos numéricos (NTermino sin letras o NFraccion)
    literal: Literal

    def tex(self):
        return r"\left(" + NSuma(self.coefs).tex() + r"\right)" + tex_literal(self.literal)

    def expr(self):
        return NSuma(self.coefs).expr() * expr_literal(self.literal)


@dataclass
class NProductoMonomios(Nodo):
    """(3 \\cdot 4)x^{2+3}: coeficientes multiplicados y exponentes sumados, sin resolver."""
    terminos: list

    def tex(self):
        coefs = []
        for i, t in enumerate(self.terminos):
            s = tex_numero(t.coef)
            if i > 0 and t.coef < 0:
                s = r"\left(" + s + r"\right)"
            coefs.append(s)
        texto = r"\left(" + r" \cdot ".join(coefs) + r"\right)"
        letras = sorted({letra for t in self.terminos for letra, _ in t.literal})
        for letra in letras:
            exps = [dict(t.literal)[letra] for t in self.terminos if letra in dict(t.literal)]
            if len(exps) == 1:
                texto += letra if exps[0] == 1 else f"{letra}^{{{exps[0]}}}"
            else:
                texto += f"{letra}^{{{'+'.join(str(e) for e in exps)}}}"
        return texto

    def expr(self):
        coef = sp.Mul(*[a_racional(t.coef) for t in self.terminos])
        return coef * sp.Mul(*[expr_literal(t.literal) for t in self.terminos])


@dataclass
class NFactores(Nodo):
    """Enunciado de multiplicación: 3x^{2} \\cdot 4x^{3}, -2x\\left(...\\right) o \\left(..\\right)\\left(..\\right)."""
    factores: list       # lista de listas de Termino

    def tex(self):
        piezas, anterior_monomio = [], False
        for i, f in enumerate(self.factores):
            if len(f) == 1:
                s = tex_termino(f[0])
                if i > 0 and f[0].coef < 0:
                    s = r"\left(" + s + r"\right)"
                if anterior_monomio:
                    piezas.append(r" \cdot ")
                piezas.append(s)
                anterior_monomio = True
            else:
                piezas.append(r"\left(" + _nodo_terminos(f).tex() + r"\right)")
                anterior_monomio = False
        return "".join(piezas)

    def expr(self):
        return sp.Mul(*[_nodo_terminos(f).expr() for f in self.factores])


def _nodo_terminos(terminos) -> NSuma:
    return NSuma([NTermino(t) for t in terminos])


def _paso(nodo: Nodo, explicacion: str) -> Paso:
    return Paso(nodo.tex(), explicacion, nodo.expr())


def son_equivalentes(a: sp.Expr, b: sp.Expr) -> bool:
    """True si a y b son la misma expresión. Para polinomios, expand ya da la forma
    canónica; simplify queda de respaldo."""
    diferencia = sp.expand(a - b)
    return diferencia == 0 or sp.simplify(diferencia) == 0


# =============================================================================
# 5. Herramientas para elegir números, letras y monomios
# =============================================================================
def _coef(rng: random.Random, cfg: dict, con_letra: bool = True,
          coef_max: int | None = None) -> Fraction:
    """Un coeficiente distinto de 0 que respeta las palancas del nivel."""
    if cfg["numeros"] == "fracciones":
        c = Fraction(rng.randint(1, cfg["numerador_max"]), rng.choice(cfg["denominadores"]))
    else:
        tope = coef_max or cfg["coef_max"]
        minimo = 2 if (cfg["evitar_coef_uno"] and con_letra) else 1
        c = Fraction(rng.randint(minimo, tope))
    if cfg["negativos"] and rng.random() < 0.5:
        c = -c
    return c


def _elegir_letras(rng: random.Random, cfg: dict) -> tuple[str, ...]:
    n = rng.randint(*cfg["letras"])
    if n == 1:
        return (rng.choice(LETRAS_SOLAS),)
    return rng.choice(GRUPOS_DE_LETRAS[n])


def _monomios(letras, grado_max: int, con_constante: bool = True) -> list[Literal]:
    """Todas las partes literales con esas letras y grado total <= grado_max."""
    lista = []
    for exps in product(range(grado_max + 1), repeat=len(letras)):
        if sum(exps) > grado_max or (sum(exps) == 0 and not con_constante):
            continue
        lista.append(hacer_literal(dict(zip(letras, exps))))
    return sorted(lista, key=_clave_orden)


def _completar_literales(rng, elegidos: list, pool: list, letras, cuantos: int) -> list:
    """Agrega partes literales hasta tener `cuantos`, cuidando que aparezcan todas las letras."""
    elegidos = list(elegidos)
    restantes = [m for m in pool if m not in elegidos]
    rng.shuffle(restantes)
    usadas = {letra for lit in elegidos for letra, _ in lit}
    for letra in letras:                       # primero, cubrir letras que falten
        if letra not in usadas:
            con_letra = [m for m in restantes if letra in dict(m)]
            if con_letra:
                elegido = con_letra[0]
                elegidos.append(elegido)
                restantes.remove(elegido)
                usadas |= set(dict(elegido))
    while len(elegidos) < cuantos and restantes:
        elegidos.append(restantes.pop())
    return elegidos


def _negativo_pesa_mas(rng, cfg, coefs: list[Fraction]) -> list[Fraction]:
    """Trampa de Difícil: en un grupo de semejantes, el negativo tiene mayor valor absoluto."""
    if len(coefs) < 2 or rng.random() >= cfg["prob_negativo_mayor"]:
        return coefs
    coefs = list(coefs)
    if all(c > 0 for c in coefs) or all(c < 0 for c in coefs):
        i = rng.randrange(len(coefs))
        coefs[i] = -coefs[i]                   # que haya signos mezclados
    i_max = max(range(len(coefs)), key=lambda i: abs(coefs[i]))
    if coefs[i_max] > 0:
        coefs = [-c for c in coefs]            # el de mayor valor absoluto queda negativo
    return coefs


def _meter_coef_uno(rng, cfg, terminos: list[Termino]) -> list[Termino]:
    """Trampa de Medio: un término con coeficiente ±1 (x es 1x)."""
    if rng.random() >= cfg["prob_coef_uno"]:
        return terminos
    con_letra = [i for i, t in enumerate(terminos) if t.literal]
    if not con_letra:
        return terminos
    i = rng.choice(con_letra)
    terminos = list(terminos)
    signo = 1 if terminos[i].coef > 0 else -1
    terminos[i] = Termino(Fraction(signo), terminos[i].literal)
    return terminos


def _par_semejantes_falsos(literales) -> tuple | None:
    """Busca 'semejantes falsos': mismas letras y mismo grado, pero distintos exponentes."""
    for i, a in enumerate(literales):
        for b in literales[i + 1:]:
            da, db = dict(a), dict(b)
            if len(da) >= 2 and set(da) == set(db) and sum(da.values()) == sum(db.values()) and da != db:
                return a, b
    return None


def _par_exponente_uno(literales) -> tuple | None:
    """Busca una letra sola con exponente 1 junto a la misma letra con otro exponente (x y x²)."""
    for a in literales:
        for b in literales:
            if len(a) == 1 and len(b) == 1 and a[0][0] == b[0][0] and a[0][1] == 1 and b[0][1] > 1:
                return a, b
    return None


# =============================================================================
# 6. Pasos de REDUCCIÓN de términos semejantes (los usan los tres módulos)
# =============================================================================
@dataclass
class _Reduccion:
    pasos: list
    info_error: tuple | None = None    # (índice local del paso erróneo, explicación)
    hubo_cancelacion: bool = False     # algún grupo de semejantes sumó 0


def _agrupar(terminos) -> list[tuple[Literal, list[Termino]]]:
    grupos: dict[Literal, list[Termino]] = {}
    for t in terminos:
        grupos.setdefault(t.literal, []).append(t)
    return [(lit, grupos[lit]) for lit in sorted(grupos, key=_clave_orden)]


def _pasos_reduccion(terminos: list[Termino], neutral: bool = False,
                     error: str | None = None, rng: random.Random | None = None) -> _Reduccion:
    """Pasos para reducir una suma de términos ya sin paréntesis.

    neutral=True usa explicaciones cortas que no delatan el error (para la
    solución de "encuentra el error"). error="multiplicar_en_vez_de_sumar" o
    error="sumar_exponentes" mete ese error en el paso de sumar coeficientes.
    """
    terminos = list(terminos)
    pasos: list[Paso] = []
    info = None
    grupos = _agrupar(terminos)
    hay_semejantes = any(len(ts) > 1 for _, ts in grupos)

    if not hay_semejantes:
        if error:
            raise _Descartar("no hay semejantes donde meter el error")
        ordenados = [ts[0] for _, ts in grupos]
        if ordenados != terminos:
            pasos.append(_paso(_nodo_terminos(ordenados),
                               "Ordenamos." if neutral else
                               "No hay términos semejantes: solo ordenamos de mayor a menor grado."))
        return _Reduccion(pasos)

    literales = [lit for lit, _ in grupos]

    # --- Paso A: agrupar (solo si cambia algo a la vista) ---
    agrupados = [t for _, ts in grupos for t in ts]
    if agrupados != terminos:
        partes = [NTermino(ts[0]) if len(ts) == 1 else NGrupo(_nodo_terminos(ts))
                  for _, ts in grupos]
        if neutral:
            texto = "Agrupamos los términos semejantes."
        else:
            texto = ("Agrupamos los términos semejantes (misma parte literal: mismas letras "
                     "con los mismos exponentes). Cada término se lleva su signo.")
            falsos = _par_semejantes_falsos(literales)
            if falsos:
                a, b = falsos
                texto += (f" Ojo: ${tex_literal(a)}$ y ${tex_literal(b)}$ **no** son semejantes: "
                          "tienen las mismas letras, pero con exponentes distintos.")
            par = _par_exponente_uno(literales)
            if par:
                a, b = par
                texto += (f" Ojo: ${tex_literal(a)}$ es ${a[0][0]}^{{1}}$, así que no es "
                          f"semejante a ${tex_literal(b)}$.")
        pasos.append(_paso(NSuma(partes), texto))

    # --- Paso B: sumar coeficientes ---
    # Estado de cada grupo: ("sumar", literal, coefs) o ("listo", termino)
    estado: list[tuple] = []
    for lit, ts in grupos:
        if len(ts) == 1:
            estado.append(("listo", ts[0]))
        else:
            estado.append(("sumar", lit, [t.coef for t in ts]))

    if error in ERRORES_DE_REDUCCION:
        candidatos = [i for i, e in enumerate(estado)
                      if e[0] == "sumar" and len(e[2]) == 2 and e[1]
                      and _multiplicar_literal(e[1], e[1]) not in literales]
        if not candidatos:
            raise _Descartar("no hay un par de semejantes para el error")
        i = rng.choice(candidatos)
        _, lit, (c1, c2) = estado[i]
        t1, t2 = Termino(c1, lit), Termino(c2, lit)
        bien = Termino(c1 + c2, lit)
        if error == "multiplicar_en_vez_de_sumar":
            malo = t1 * t2                    # ¡multiplicó en vez de sumar!
            explicacion = (f"En el paso «paso», ${tex_termino(t1)}$ y ${tex_termino(t2)}$ se "
                           f"**multiplicaron** (quedó ${tex_termino(malo)}$). Son términos "
                           "semejantes: se **suman** sus coeficientes y el exponente no cambia. "
                           f"Lo correcto es ${tex_termino(bien)}$.")
        else:
            malo = Termino(c1 + c2, _multiplicar_literal(lit, lit))   # ¡sumó los exponentes!
            explicacion = (f"En el paso «paso», al sumar ${tex_termino(t1)}$ y "
                           f"${tex_termino(t2)}$ también se **sumaron los exponentes** (quedó "
                           f"${tex_termino(malo)}$). Al reducir términos semejantes solo se suman "
                           "los coeficientes; la parte literal se copia igual. Lo correcto es "
                           f"${tex_termino(bien)}$.")
        estado[i] = ("listo", malo)
        info = (len(pasos), explicacion)

    def parte(e):
        if e[0] == "listo":
            return NTermino(e[1])
        return NSumaCoefs([NTermino(Termino(c)) for c in e[2]], e[1])

    if neutral:
        texto = "Sumamos los coeficientes de cada grupo."
    else:
        texto = ("Sumamos los coeficientes de cada grupo; la parte literal se copia igual "
                 "(los exponentes no se suman).")
        uno = next((Termino(Fraction(1), e[1]) for e in estado
                    if e[0] == "sumar" and e[1] and any(abs(c) == 1 for c in e[2])), None)
        if uno:
            lt = tex_literal(uno.literal)
            texto += f" Recuerda: ${lt}$ es $1{lt}$ y $-{lt}$ es $-1{lt}$."
    paso_b = _paso(NSuma([parte(e) for e in estado]), texto)
    # Si el único grupo que se suma es de números sin letra, por ejemplo (4 - 5),
    # este paso se vería idéntico al anterior: no lo repetimos.
    if not (pasos and pasos[-1].latex == paso_b.latex):
        pasos.append(paso_b)

    # --- Paso C: común denominador (si hay fracciones con distinto denominador) ---
    def necesita_comun(coefs):
        return len({c.denominator for c in coefs}) > 1

    if any(e[0] == "sumar" and necesita_comun(e[2]) for e in estado):
        partes = []
        for e in estado:
            if e[0] == "sumar" and necesita_comun(e[2]):
                m = lcm(*[c.denominator for c in e[2]])
                partes.append(NSumaCoefs([NFraccion(int(c * m), m) for c in e[2]], e[1]))
            else:
                partes.append(parte(e))
        texto = ("Común denominador." if neutral else
                 "Para sumar fracciones las llevamos a común denominador (el m.c.m. de los "
                 "denominadores) y así solo sumamos los numeradores.")
        pasos.append(_paso(NSuma(partes), texto))

    # --- Paso D: resultado, ordenado de mayor a menor grado ---
    finales, cancelacion = [], False
    for e in estado:
        t = e[1] if e[0] == "listo" else Termino(sum(e[2]), e[1])
        if t.coef == 0:
            cancelacion = True
        else:
            finales.append(t)
    finales.sort(key=lambda t: _clave_orden(t.literal))
    texto = "Resultado." if neutral else "Resolvemos cada suma de coeficientes: este es el resultado."
    pasos.append(_paso(_nodo_terminos(finales), texto))
    return _Reduccion(pasos, info, cancelacion)


# =============================================================================
# 7. Módulo "lenguaje": reducción de términos semejantes
# =============================================================================
def construir_lenguaje(terminos: list[Termino], nivel: str = "facil") -> Ejercicio:
    """Arma el ejercicio a partir de una lista de términos dada (útil para pruebas)."""
    return _armar("lenguaje", nivel, 0, _borrador_lenguaje(terminos))


def _borrador_lenguaje(terminos: list[Termino]) -> "_Borrador":
    enunciado = _nodo_terminos(terminos)
    pasos = [Paso(enunciado.tex(), "Ejercicio original.", enunciado.expr())]
    red = _pasos_reduccion(terminos)
    pasos += red.pasos
    datos = _datos_basicos(terminos)
    datos["estructura"] = {"grupos": len(_agrupar(terminos))}
    datos["grupo_cancelado"] = red.hubo_cancelacion
    return _Borrador(enunciado, pasos, datos)


def _generar_lenguaje(rng: random.Random, nivel: str, con_error: bool) -> "_Borrador":
    cfg = NIVELES[nivel]
    est = cfg["lenguaje"]
    letras = _elegir_letras(rng, cfg)
    n_terminos = rng.randint(*est["terminos"])
    n_grupos = min(rng.randint(*est["grupos"]), n_terminos - 1)
    pool = _monomios(letras, est["grado_max"])

    literales = []
    if est.get("semejantes_falsos") and len(letras) >= 2:
        l1, l2 = sorted(rng.sample(letras, 2))
        literales = [hacer_literal({l1: 2, l2: 1}), hacer_literal({l1: 1, l2: 2})]
    elif est.get("trampa_exponente_uno"):
        letra = rng.choice(letras)
        literales = [hacer_literal({letra: 1}),
                     hacer_literal({letra: rng.randint(2, est["grado_max"])})]
    literales = _completar_literales(rng, literales, pool, letras, n_grupos)
    n_grupos = len(literales)
    n_terminos = max(n_terminos, n_grupos + 1)
    if n_terminos > est["terminos"][1]:
        raise _Descartar("demasiados términos")

    # Repartimos los términos: cada grupo tiene al menos 1 y alguno tiene 2 o más.
    tamanos = [1] * n_grupos
    for _ in range(n_terminos - n_grupos):
        tamanos[rng.randrange(n_grupos)] += 1

    terminos = []
    for lit, tam in zip(literales, tamanos):
        coefs = [_coef(rng, cfg, con_letra=bool(lit)) for _ in range(tam)]
        coefs = _negativo_pesa_mas(rng, cfg, coefs)
        terminos += [Termino(c, lit) for c in coefs]
    terminos = _meter_coef_uno(rng, cfg, terminos)
    rng.shuffle(terminos)
    return _borrador_lenguaje(terminos)


# =============================================================================
# 8. Módulo "suma_resta": suma y resta de polinomios (con agrupación anidada)
# =============================================================================
@dataclass
class Agrupacion:
    """Un signo de agrupación con lo que tiene adentro y el signo que va delante."""
    signo: int                 # +1 o -1
    contenido: list            # lista de Termino y/o Agrupacion
    tipo: str = "()"           # "()", "[]" o "{}"
    ident: int | None = None   # número interno para ubicarla (lo pone el programa)


def _numerar(sumandos, contador=None) -> list:
    """Copia la estructura poniéndole un número único a cada agrupación."""
    contador = contador if contador is not None else [0]
    nuevos = []
    for s in sumandos:
        if isinstance(s, Termino):
            nuevos.append(s)
        else:
            contador[0] += 1
            ident = contador[0]
            nuevos.append(Agrupacion(s.signo, _numerar(s.contenido, contador), s.tipo, ident))
    return nuevos


def _nodo_sumandos(sumandos) -> NSuma:
    partes = []
    for s in sumandos:
        if isinstance(s, Termino):
            partes.append(NTermino(s))
        else:
            partes.append(NGrupo(_nodo_sumandos(s.contenido), s.signo, s.tipo))
    return NSuma(partes)


def _tiene_grupos(sumandos) -> bool:
    return any(isinstance(s, Agrupacion) for s in sumandos)


def _todas_agrupaciones(sumandos) -> list[Agrupacion]:
    lista = []
    for s in sumandos:
        if isinstance(s, Agrupacion):
            lista.append(s)
            lista += _todas_agrupaciones(s.contenido)
    return lista


def _todos_terminos(sumandos) -> list[Termino]:
    lista = []
    for s in sumandos:
        lista += [s] if isinstance(s, Termino) else _todos_terminos(s.contenido)
    return lista


def _profundidad(sumandos) -> int:
    grupos = [s for s in sumandos if isinstance(s, Agrupacion)]
    return 0 if not grupos else 1 + max(_profundidad(g.contenido) for g in grupos)


def _quitar_con_error(g: Agrupacion, error: str) -> tuple[list[Termino], str]:
    """Quita una agrupación con signo menos, pero cometiendo el error pedido."""
    nombre = NOMBRE_DELIMITADOR[g.tipo]
    adentro = g.contenido
    if g.signo > 0 or len(adentro) < 2 and error != "menos_por_menos":
        raise _Descartar("la agrupación no sirve para este error")
    if error == "no_cambiar_signos":
        return list(adentro), (
            f"En el paso «paso» se quitaron los {nombre} que tenían un **menos** delante sin "
            "cambiar los signos de adentro: así se **suma** el polinomio en vez de restarlo. "
            "Cada término de adentro debía cambiar de signo.")
    if error == "signo_solo_primero":
        return [-adentro[0]] + list(adentro[1:]), (
            f"En el paso «paso» el signo menos solo se aplicó al **primer** término "
            f"(${tex_termino(adentro[0])}$). El menos delante de los {nombre} cambia el signo "
            "de **todos** los términos de adentro.")
    if error == "menos_por_menos":
        negativos = [t for t in adentro if t.coef < 0]
        if not negativos:
            raise _Descartar("no hay negativo adentro")
        neg = negativos[0]
        i_neg = adentro.index(neg)
        # Solo ese término negativo conserva su signo (los demás cambian bien),
        # para que la explicación describa exactamente el error que se ve.
        return [t if i == i_neg else -t for i, t in enumerate(adentro)], (
            f"En el paso «paso», $-\\left({tex_termino(neg)}\\right)$ se escribió como "
            f"${tex_termino(neg)}$. Menos por menos da **más**: "
            f"$-\\left({tex_termino(neg)}\\right) = +{tex_termino(-neg)}$.")
    raise _Descartar(f"error desconocido {error}")


def _quitar_internos(sumandos, objetivo=None, error=None):
    """Quita los signos de agrupación más internos (los que solo tienen términos adentro).
    Devuelve (nuevos_sumandos, agrupaciones_quitadas, explicacion_error_o_None)."""
    nuevos, quitadas, info = [], [], None
    for s in sumandos:
        if isinstance(s, Termino):
            nuevos.append(s)
        elif all(isinstance(x, Termino) for x in s.contenido):
            quitadas.append(s)
            if objetivo is not None and s.ident == objetivo:
                malos, info = _quitar_con_error(s, error)
                nuevos.extend(malos)
            else:
                # El signo de afuera multiplica a cada término de adentro.
                nuevos.extend(Termino(s.signo * t.coef, t.literal) for t in s.contenido)
        else:
            sub, q, i2 = _quitar_internos(s.contenido, objetivo, error)
            nuevos.append(Agrupacion(s.signo, sub, s.tipo, s.ident))
            quitadas += q
            info = info or i2
    return nuevos, quitadas, info


def _explicar_quitar(quitadas: list[Agrupacion], quedan_grupos: bool, neutral: bool) -> str:
    nombres = sorted({NOMBRE_DELIMITADOR[g.tipo] for g in quitadas})
    nombre = " y ".join(nombres)
    if neutral:
        return f"Quitamos los {nombre}."
    texto = (f"Empezamos por adentro: quitamos los {nombre}." if quedan_grupos
             else f"Quitamos los {nombre}.")
    if any(g.signo < 0 for g in quitadas):
        texto += " El signo menos delante cambia el signo de **cada** término de adentro."
    if any(g.signo > 0 for g in quitadas):
        texto += " Un signo + delante deja los signos de adentro iguales."
    return texto


def construir_suma_resta(sumandos: list, nivel: str = "facil", error: str | None = None,
                         rng: random.Random | None = None) -> Ejercicio:
    """Arma el ejercicio desde una estructura dada (útil para pruebas).
    Ejemplo: [Agrupacion(1, [3x, 4]), Agrupacion(1, [5x, 2])] es (3x + 4) + (5x + 2)."""
    rng = rng or random.Random(0)
    return _armar("suma_resta", nivel, 0, _borrador_suma_resta(sumandos, error, rng))


def _borrador_suma_resta(sumandos: list, error: str | None, rng: random.Random) -> "_Borrador":
    sumandos = _numerar(sumandos)
    enunciado = _nodo_sumandos(sumandos)
    inicio = Paso(enunciado.tex(), "Ejercicio original.", enunciado.expr())

    # --- Solución correcta ---
    pasos = [inicio]
    actual = sumandos
    while _tiene_grupos(actual):
        nuevos, quitadas, _ = _quitar_internos(actual)
        pasos.append(_paso(_nodo_sumandos(nuevos),
                           _explicar_quitar(quitadas, _tiene_grupos(nuevos), neutral=False)))
        actual = nuevos
    red = _pasos_reduccion(actual)
    pasos += red.pasos

    terminos = _todos_terminos(sumandos)
    datos = _datos_basicos(terminos)
    datos["grupo_cancelado"] = red.hubo_cancelacion
    datos["terminos_sin_agrupacion"] = len(actual)
    datos["estructura"] = {
        "profundidad": _profundidad(sumandos),
        "polinomios": [len(s.contenido) for s in sumandos if isinstance(s, Agrupacion)],
        "signos": [g.signo for g in _todas_agrupaciones(sumandos)],
        "grados": [max((t.grado for t in s.contenido if isinstance(t, Termino)), default=0)
                   for s in sumandos if isinstance(s, Agrupacion)],
    }
    borrador = _Borrador(enunciado, pasos, datos)
    if error:
        _solucion_con_error_suma_resta(borrador, sumandos, error, rng)
    return borrador


def _solucion_con_error_suma_resta(b: "_Borrador", sumandos, error: str, rng) -> None:
    pasos = [Paso(b.pasos[0].latex, "Ejercicio original.", b.pasos[0].expr)]
    indice, explicacion, objetivo = None, None, None
    if error not in ERRORES_DE_REDUCCION:
        con_menos = [g.ident for g in _todas_agrupaciones(sumandos) if g.signo < 0]
        if not con_menos:
            raise _Descartar("no hay resta")
        objetivo = rng.choice(con_menos)
    actual = sumandos
    while _tiene_grupos(actual):
        nuevos, quitadas, info = _quitar_internos(actual, objetivo, error)
        if info:
            indice, explicacion = len(pasos), info
        pasos.append(_paso(_nodo_sumandos(nuevos),
                           _explicar_quitar(quitadas, _tiene_grupos(nuevos), neutral=True)))
        actual = nuevos
    red = _pasos_reduccion(actual, neutral=True,
                           error=error if error in ERRORES_DE_REDUCCION else None,
                           rng=rng)
    if red.info_error:
        indice, explicacion = len(pasos) + red.info_error[0], red.info_error[1]
    pasos += red.pasos
    if indice is None:
        raise _Descartar("no se pudo meter el error")
    b.solucion_con_error = pasos
    b.indice_paso_erroneo = indice
    b.explicacion_error = explicacion.replace("«paso»", str(indice))
    b.datos["error"] = error


def _generar_suma_resta(rng: random.Random, nivel: str, con_error: bool) -> "_Borrador":
    cfg = NIVELES[nivel]
    est = cfg["suma_resta"]
    error = rng.choice(ERRORES_POR_MODULO["suma_resta"]) if con_error else None
    if est.get("anidado"):
        sumandos = _estructura_anidada(rng, cfg, est)
    else:
        sumandos = _estructura_polinomios(rng, cfg, est)
    return _borrador_suma_resta(sumandos, error, rng)


def _estructura_polinomios(rng, cfg, est) -> list[Agrupacion]:
    """(P1) ± (P2) ± (P3): polinomios ordenados, sin anidar."""
    letras = _elegir_letras(rng, cfg)
    pool = _monomios(letras, est["grado_max"])
    polis = []
    for _ in range(est["polinomios"]):
        n = rng.randint(*est["terminos_por_polinomio"])
        if est.get("grados_faltantes") and len(letras) == 1:
            # Grado d con menos de d + 1 términos: siempre falta algún grado.
            d = rng.randint(2, est["grado_max"])
            n = min(n, d)
            grados = [d] + rng.sample(range(d), n - 1)
            lits = [hacer_literal({letras[0]: g}) for g in grados]
        else:
            lits = rng.sample(pool, min(n, len(pool)))
        lits.sort(key=_clave_orden)
        polis.append([Termino(_coef(rng, cfg, con_letra=bool(lit)), lit) for lit in lits])

    signos = [1] + [-1 if rng.random() < est["prob_resta"] else 1 for _ in polis[1:]]
    if est.get("al_menos_una_resta") and all(s == 1 for s in signos[1:]):
        signos[rng.randrange(1, len(signos))] = -1

    # Trampa de Difícil: en cada grupo de semejantes (ya con el signo de afuera
    # aplicado) a menudo el negativo pesa más. Si no, cambiamos el signo de ese
    # monomio en todos los polinomios.
    if cfg["prob_negativo_mayor"] > 0:
        efectivos: dict[Literal, list[Fraction]] = {}
        for s, poli in zip(signos, polis):
            for t in poli:
                efectivos.setdefault(t.literal, []).append(s * t.coef)
        for lit, coefs in efectivos.items():
            if len(coefs) >= 2 and rng.random() < cfg["prob_negativo_mayor"]:
                if max(coefs, key=abs) > 0:
                    polis = [[-t if t.literal == lit else t for t in poli] for poli in polis]

    # Trampa de Medio: un coeficiente ±1.
    planos = [t for poli in polis for t in poli]
    planos = _meter_coef_uno(rng, cfg, planos)
    k, nuevos = 0, []
    for poli in polis:
        nuevos.append(planos[k:k + len(poli)])
        k += len(poli)
    return [Agrupacion(s, poli, "()") for s, poli in zip(signos, nuevos)]


def _estructura_anidada(rng, cfg, est) -> list:
    """Demoníaco: a - [b - (c - d)] con fracciones; paréntesis dentro de corchetes."""
    letras = _elegir_letras(rng, cfg)
    n_total = rng.randint(*est["terminos"])
    c = rng.randint(2, 3)                          # términos dentro del paréntesis
    a = rng.randint(1, 2)                          # términos afuera
    b = max(1, n_total - a - c)                    # términos dentro del corchete
    # Pocas partes literales para que haya semejantes entre niveles.
    pool = _monomios(letras, 2)
    base = []
    if rng.random() < 0.5:
        l1, l2 = sorted(rng.sample(letras, 2))
        base = [hacer_literal({l1: 2, l2: 1}), hacer_literal({l1: 1, l2: 2})]
    literales = _completar_literales(rng, base, pool, letras, max(3, a, b, c))

    def nivel_de_terminos(n):
        return [Termino(_coef(rng, cfg, con_letra=bool(lit)), lit)
                for lit in sorted(rng.sample(literales, n), key=_clave_orden)]

    parentesis = Agrupacion(-1 if rng.random() < 0.8 else 1, nivel_de_terminos(c), "()")
    adentro = nivel_de_terminos(b)
    posicion = rng.randint(0, len(adentro))
    corchete = Agrupacion(-1 if rng.random() < 0.8 else 1,
                          adentro[:posicion] + [parentesis] + adentro[posicion:], "[]")
    if corchete.signo > 0 and parentesis.signo > 0:
        corchete.signo = -1
    afuera = nivel_de_terminos(a)
    if a == 2 and rng.random() < 0.5:
        return [afuera[0], corchete, afuera[1]]
    return afuera + [corchete]


# =============================================================================
# 9. Módulo "multiplicacion"
# =============================================================================
def construir_multiplicacion(factores: list[list[Termino]], nivel: str = "facil",
                             error: str | None = None,
                             rng: random.Random | None = None) -> Ejercicio:
    """Arma el ejercicio desde factores dados. Ejemplo: [[3x²], [4x³]] es 3x²·4x³."""
    rng = rng or random.Random(0)
    return _armar("multiplicacion", nivel, 0, _borrador_multiplicacion(factores, error, rng))


def _producto_con_error(a: Termino, b: Termino, error: str) -> tuple[Termino, str] | None:
    """Devuelve (producto equivocado, explicación) o None si el error no aplica a este par."""
    bien = a * b
    tex_ab = tex_termino(a) + r" \cdot " + (r"\left(" + tex_termino(b) + r"\right)"
                                           if b.coef < 0 else tex_termino(b))
    if error == "menos_por_menos" and a.coef < 0 and b.coef < 0:
        malo = -bien
        return malo, (f"En el paso «paso», ${tex_ab}$ dio ${tex_termino(malo)}$. Menos por menos "
                      f"da **más**: lo correcto es ${tex_termino(bien)}$.")
    if error == "olvidar_exponente_uno":
        da, db = dict(a.literal), dict(b.literal)
        comunes = [letra for letra in sorted(set(da) & set(db)) if da[letra] == 1 or db[letra] == 1]
        if comunes:
            letra = comunes[0]
            exps = dict(bien.literal)
            exps[letra] -= 1                  # ¡tomó la letra sola como si no tuviera exponente!
            malo = Termino(bien.coef, hacer_literal(exps))
            return malo, (f"En el paso «paso», ${tex_ab}$ se escribió como ${tex_termino(malo)}$: "
                          f"se olvidó que ${letra}$ es ${letra}^{{1}}$, y los exponentes de la "
                          f"misma letra se suman. Lo correcto es ${tex_termino(bien)}$.")
    return None


def _borrador_multiplicacion(factores: list[list[Termino]], error: str | None,
                             rng: random.Random) -> "_Borrador":
    enunciado = NFactores(factores)
    inicio = Paso(enunciado.tex(), "Ejercicio original.", enunciado.expr())
    todos = [t for f in factores for t in f]
    datos = _datos_basicos(todos)
    datos["estructura"] = {"terminos_por_factor": [len(f) for f in factores]}
    pasos = [inicio]

    if all(len(f) == 1 for f in factores):
        # --- A. Monomio por monomio ---
        datos["estructura"]["forma"] = "monomios"
        monos = [f[0] for f in factores]
        pasos.append(_paso(NProductoMonomios(monos),
                           "Multiplicamos los coeficientes entre sí y **sumamos** los exponentes "
                           "de la misma letra: $x^{m} \\cdot x^{n} = x^{m+n}$."))
        resultado = monos[0]
        for m in monos[1:]:
            resultado = resultado * m
        pasos.append(_paso(NTermino(resultado), "Hacemos las cuentas: este es el resultado."))
        productos = [resultado]

    elif len(factores) == 2 and len(factores[0]) == 1:
        # --- B. Monomio por polinomio ---
        datos["estructura"]["forma"] = "monomio_por_polinomio"
        m, poli = factores[0][0], factores[1]
        pasos.append(_paso(
            NSuma([NProducto([NGrupo(NTermino(m)), NGrupo(NTermino(p))]) for p in poli]),
            f"Propiedad distributiva: ${tex_termino(m)}$ multiplica a **cada** término del "
            "paréntesis."))
        pasos.append(_paso(
            NSuma([NProductoMonomios([m, p]) for p in poli]),
            "En cada producto multiplicamos los coeficientes (ley de signos) y sumamos los "
            "exponentes. Una letra sin exponente tiene exponente 1."))
        productos = [m * p for p in poli]
        pasos.append(_paso(_nodo_terminos(productos),
                           "Resolvemos cada producto. Ley de signos: menos por menos da más; "
                           "menos por más da menos."))

    elif len(factores) == 2:
        # --- C. Polinomio por polinomio ---
        datos["estructura"]["forma"] = "polinomio_por_polinomio"
        p1, p2 = factores
        pasos.append(_paso(
            NSuma([NProducto([NTermino(a), NGrupo(_nodo_terminos(p2))]) for a in p1]),
            "Propiedad distributiva: cada término del primer paréntesis multiplica a **todo** "
            "el segundo."))
        productos = [a * b for a in p1 for b in p2]
        pasos.append(_paso(_nodo_terminos(productos),
                           "Multiplicamos término a término: coeficientes con la ley de signos y "
                           "exponentes de la misma letra sumados (una letra sola tiene "
                           "exponente 1)."))
    else:
        raise ValueError("Forma de multiplicación no soportada")

    red = _pasos_reduccion(productos)
    pasos += red.pasos
    datos["grupo_cancelado"] = red.hubo_cancelacion
    borrador = _Borrador(enunciado, pasos, datos)

    if error:
        if datos["estructura"]["forma"] != "polinomio_por_polinomio":
            raise _Descartar("encuentra el error solo en polinomio por polinomio")
        _solucion_con_error_multiplicacion(borrador, factores, error, rng)
    return borrador


def _solucion_con_error_multiplicacion(b: "_Borrador", factores, error: str, rng) -> None:
    p1, p2 = factores
    pasos = [Paso(b.pasos[0].latex, "Ejercicio original.", b.pasos[0].expr)]
    pasos.append(Paso(b.pasos[1].latex, "Distribuimos.", b.pasos[1].expr))
    pares = [(a, c) for a in p1 for c in p2]
    productos = [a * c for a, c in pares]
    indice, explicacion = None, None
    if error in ("menos_por_menos", "olvidar_exponente_uno"):
        opciones = [(i, r) for i, (a, c) in enumerate(pares)
                    if (r := _producto_con_error(a, c, error))]
        if not opciones:
            raise _Descartar("el error no aplica")
        i, (malo, explicacion) = rng.choice(opciones)
        productos[i] = malo
        indice = len(pasos)
    pasos.append(_paso(_nodo_terminos(productos), "Multiplicamos término a término."))
    red = _pasos_reduccion(productos, neutral=True,
                           error=error if error in ERRORES_DE_REDUCCION else None,
                           rng=rng)
    if red.info_error:
        indice, explicacion = len(pasos) + red.info_error[0], red.info_error[1]
    pasos += red.pasos
    if indice is None:
        raise _Descartar("no se pudo meter el error")
    b.solucion_con_error = pasos
    b.indice_paso_erroneo = indice
    b.explicacion_error = explicacion.replace("«paso»", str(indice))
    b.datos["error"] = error


def _generar_multiplicacion(rng: random.Random, nivel: str, con_error: bool) -> "_Borrador":
    cfg = NIVELES[nivel]
    est = cfg["multiplicacion"]
    error = rng.choice(ERRORES_POR_MODULO["multiplicacion"]) if con_error else None
    forma = est["forma"]
    coef_max = est.get("coef_max")

    def coef(con_letra=True):
        return _coef(rng, cfg, con_letra=con_letra, coef_max=coef_max)

    if forma == "monomios":
        letra = _elegir_letras(rng, cfg)[0]
        k = rng.randint(*est["factores"])
        tope = cfg["coef_max"] if k == 2 else est["coef_max_3_factores"]
        factores = [[Termino(Fraction(rng.randint(2, tope)),
                             hacer_literal({letra: rng.randint(*est["exponentes"])}))]
                    for _ in range(k)]

    elif forma == "monomio_por_polinomio":
        letra = _elegir_letras(rng, cfg)[0]
        m = Termino(coef(), hacer_literal({letra: rng.randint(1, 2)}))
        n = rng.randint(*est["terminos_polinomio"])
        grados = sorted(rng.sample(range(4), n), reverse=True)
        poli = [Termino(coef(con_letra=g > 0), hacer_literal({letra: g})) for g in grados]
        todos = _meter_coef_uno(rng, cfg, [m] + poli)
        factores = [[todos[0]], todos[1:]]

    elif nivel == "demoniaco":
        factores = _factores_demoniaco(rng, cfg)

    else:  # Difícil: binomio por polinomio de 2 a 4 términos
        letras = _elegir_letras(rng, cfg)
        if len(letras) == 1:
            x = letras[0]
            g1 = rng.choice([(1, 0), (1, 0), (2, 0), (2, 1)])
            p1 = [Termino(coef(g > 0), hacer_literal({x: g})) for g in g1]
            n = rng.randint(*est["terminos_segundo"])
            d = rng.randint(2, 3)
            if rng.random() < est["prob_grado_faltante"]:
                n = min(n, d)                       # falta al menos un grado
            n = min(n, d + 1)
            grados = sorted([d] + rng.sample(range(d), n - 1), reverse=True)
            p2 = [Termino(coef(g > 0), hacer_literal({x: g})) for g in grados]
        else:
            x, y = letras
            p1 = [Termino(coef(), hacer_literal({x: 1})), Termino(coef(), hacer_literal({y: 1}))]
            if rng.random() < 0.6:
                opciones = [{x: 2}, {x: 1, y: 1}, {y: 2}]
            else:
                opciones = [{x: 1}, {y: 1}, {}]
            n = rng.randint(2, 3)
            elegidos = sorted(rng.sample(range(3), n))
            p2 = [Termino(coef(bool(opciones[i])), hacer_literal(opciones[i])) for i in elegidos]
        factores = [p1, p2]

    return _borrador_multiplicacion(factores, error, rng)


def _factores_demoniaco(rng, cfg) -> list[list[Termino]]:
    """Binomio por trinomio con fracciones y 2 o 3 letras."""
    def coef():
        return _coef(rng, cfg)

    plantilla = rng.choice(["cuadrados", "con_constante", "tres_letras"])
    if plantilla == "tres_letras":
        a, b, c = rng.choice(GRUPOS_DE_LETRAS[3])
        segundo = [{a: 1}, {b: 1}, {c: 1}]
    else:
        a, b = rng.choice(GRUPOS_DE_LETRAS[2])
        segundo = ([{a: 2}, {a: 1, b: 1}, {b: 2}] if plantilla == "cuadrados"
                   else [{a: 1}, {b: 1}, {}])
    p1 = [Termino(coef(), hacer_literal({a: 1})), Termino(coef(), hacer_literal({b: 1}))]
    p2 = [Termino(coef(), hacer_literal(e)) for e in segundo]
    return [p1, p2]


# =============================================================================
# 10. Armado final, verificación y palancas
# =============================================================================
@dataclass
class _Borrador:
    enunciado: Nodo
    pasos: list
    datos: dict
    solucion_con_error: list | None = None
    indice_paso_erroneo: int | None = None
    explicacion_error: str | None = None


def _datos_basicos(terminos: list[Termino]) -> dict:
    return {
        "terminos": list(terminos),
        "letras": tuple(sorted({letra for t in terminos for letra, _ in t.literal})),
        "num_terminos": len(terminos),
        "error": None,
    }


def _terminos_desde_sympy(expr: sp.Expr, letras) -> list[Termino]:
    """Convierte la respuesta de SymPy en términos ordenados (para escribirla)."""
    if expr == 0:
        return []
    simbolos = [simbolo(letra) for letra in letras]
    terminos = []
    for exps, c in sp.Poly(expr, *simbolos).terms():
        c = sp.Rational(c)
        terminos.append(Termino(Fraction(int(c.p), int(c.q)),
                                hacer_literal(dict(zip(letras, exps)))))
    return sorted(terminos, key=lambda t: _clave_orden(t.literal))


def _armar(modulo: str, nivel: str, semilla: int, b: _Borrador) -> Ejercicio:
    enunciado_expr = b.enunciado.expr()
    respuesta = sp.expand(enunciado_expr)                   # ← la respuesta la calcula SymPy
    respuesta_latex = _nodo_terminos(_terminos_desde_sympy(respuesta, b.datos["letras"])).tex()
    tipo = "encuentra_el_error" if b.solucion_con_error else "resolver"
    instruccion = (INSTRUCCION_ENCUENTRA_EL_ERROR if tipo == "encuentra_el_error"
                   else MODULOS[modulo].instruccion)
    return Ejercicio(
        modulo=modulo, nivel=nivel, semilla=semilla, tipo=tipo, instruccion=instruccion,
        enunciado_latex=b.enunciado.tex(), respuesta_latex=respuesta_latex,
        respuesta=respuesta, pasos=b.pasos, enunciado=enunciado_expr,
        solucion_con_error=b.solucion_con_error, indice_paso_erroneo=b.indice_paso_erroneo,
        explicacion_error=b.explicacion_error, datos=b.datos,
    )


def revisar_ejercicio(ej: Ejercicio) -> list[str]:
    """Lista de problemas del ejercicio (vacía = el ejercicio sirve)."""
    problemas = []
    pasos = ej.pasos
    # 1. Cada paso equivale al anterior y el último es la respuesta.
    if pasos[0].latex != ej.enunciado_latex or not son_equivalentes(pasos[0].expr, ej.enunciado):
        problemas.append("el primer paso no es el enunciado")
    for i in range(1, len(pasos)):
        if not son_equivalentes(pasos[i - 1].expr, pasos[i].expr):
            problemas.append(f"el paso {i} no equivale al anterior")
    if not son_equivalentes(pasos[-1].expr, ej.respuesta) or pasos[-1].latex != ej.respuesta_latex:
        problemas.append("el último paso no es la respuesta")
    if not son_equivalentes(sp.expand(ej.enunciado), ej.respuesta):
        problemas.append("la respuesta no coincide con el enunciado expandido")
    # 2. Triviales.
    if ej.respuesta == 0:
        problemas.append("respuesta 0")
    if ej.respuesta_latex == ej.enunciado_latex:
        problemas.append("la respuesta es igual al enunciado")
    if ej.datos.get("grupo_cancelado"):
        problemas.append("un grupo de semejantes se cancela")
    if ej.modulo in ("lenguaje", "suma_resta"):
        sin_agrupar = ej.datos.get("terminos_sin_agrupacion", ej.datos["num_terminos"])
        if len(_terminos_desde_sympy(ej.respuesta, ej.datos["letras"])) >= sin_agrupar:
            problemas.append("no hay nada que reducir")
    # 3. "Encuentra el error": exactamente un paso no equivale al anterior.
    if ej.tipo == "encuentra_el_error":
        malos = [i for i in range(1, len(ej.solucion_con_error))
                 if not son_equivalentes(ej.solucion_con_error[i - 1].expr,
                                         ej.solucion_con_error[i].expr)]
        if malos != [ej.indice_paso_erroneo]:
            problemas.append(f"encuentra el error: pasos no equivalentes {malos}")
    # 4. Palancas del nivel.
    problemas += revisar_palancas(ej)
    return problemas


def revisar_palancas(ej: Ejercicio) -> list[str]:
    """Comprueba que el enunciado respete las palancas de su nivel."""
    cfg = NIVELES[ej.nivel]
    est = cfg[ej.modulo]
    d = ej.datos
    terminos: list[Termino] = d["terminos"]
    coefs = [t.coef for t in terminos]
    p = []
    # Números
    if cfg["numeros"] == "enteros":
        if any(c.denominator != 1 for c in coefs):
            p.append("hay fracciones fuera de Demoníaco")
        tope = est.get("coef_max") or cfg["coef_max"]
        if any(abs(c) > tope for c in coefs):
            p.append(f"coeficiente mayor que {tope}")
    else:
        if all(c.denominator == 1 for c in coefs):
            p.append("Demoníaco sin fracciones")
        if any(c.denominator not in (1,) + cfg["denominadores"] for c in coefs):
            p.append("denominador no permitido")
    # Signos
    if not cfg["negativos"]:
        if any(c < 0 for c in coefs) or any(s < 0 for s in d.get("estructura", {}).get("signos", [])):
            p.append("hay negativos en un nivel de solo positivos")
    elif not (any(c < 0 for c in coefs) and any(c > 0 for c in coefs)):
        p.append("los signos no están mezclados")
    if cfg["evitar_coef_uno"] and any(abs(t.coef) == 1 and t.literal for t in terminos):
        p.append("coeficiente 1 invisible en Fácil")
    # Letras
    lo, hi = cfg["letras"]
    if not lo <= len(d["letras"]) <= hi:
        p.append(f"{len(d['letras'])} letras (se piden {lo} a {hi})")
    # Términos según el módulo
    e = d.get("estructura", {})
    n = d["num_terminos"]
    if ej.modulo == "lenguaje":
        if not est["terminos"][0] <= n <= est["terminos"][1]:
            p.append(f"{n} términos en lenguaje")
        if est.get("semejantes_falsos") and not _par_semejantes_falsos(
                list({t.literal for t in terminos})):
            p.append("faltan los semejantes falsos")
    elif ej.modulo == "suma_resta":
        if est.get("anidado"):
            if e["profundidad"] < 2:
                p.append("falta anidar paréntesis dentro de corchetes")
            if not est["terminos"][0] <= n <= est["terminos"][1]:
                p.append(f"{n} términos en suma_resta anidada")
        else:
            if e["profundidad"] != 1 or len(e["polinomios"]) != est["polinomios"]:
                p.append("cantidad de polinomios incorrecta")
            lo, hi = est["terminos_por_polinomio"]
            if any(not lo <= k <= hi for k in e["polinomios"]):
                p.append("términos por polinomio fuera de rango")
            if est.get("al_menos_una_resta") and -1 not in e["signos"]:
                p.append("falta restar un polinomio")
            if est.get("grados_faltantes") and len(d["letras"]) == 1:
                if any(k >= g + 1 for k, g in zip(e["polinomios"], e["grados"])):
                    p.append("un polinomio no tiene grados faltantes")
    elif ej.modulo == "multiplicacion":
        tpf = e["terminos_por_factor"]
        if e["forma"] != est["forma"]:
            p.append("forma de multiplicación incorrecta")
        if est["forma"] == "monomios" and not est["factores"][0] <= len(tpf) <= est["factores"][1]:
            p.append("cantidad de factores incorrecta")
        if est["forma"] == "monomio_por_polinomio":
            lo, hi = est["terminos_polinomio"]
            if not lo <= tpf[1] <= hi:
                p.append("términos del polinomio fuera de rango")
        if est["forma"] == "polinomio_por_polinomio":
            lo, hi = est["terminos_segundo"]
            if tpf[0] != 2 or not lo <= tpf[1] <= hi:
                p.append("términos de los factores fuera de rango")
    return p


# =============================================================================
# 11. Registro de módulos y función principal
# =============================================================================
INSTRUCCION_ENCUENTRA_EL_ERROR = ("Esta solución tiene **un solo paso con error**. "
                                  "¿Cuál es y qué se hizo mal?")


@dataclass
class Modulo:
    nombre: str
    teoria: str
    instruccion: str
    generar: Callable          # (rng, nivel, con_error) -> _Borrador
    admite_encuentra_el_error: bool = False


# Para agregar un módulo (por ejemplo "division"): escribe su función
# _generar_division(rng, nivel, con_error) que devuelva un _Borrador, agrega
# su estructura en cada nivel de NIVELES y regístralo aquí.
MODULOS: dict[str, Modulo] = {
    "lenguaje": Modulo(
        nombre="Términos semejantes",
        teoria=(
            "Un **término** tiene signo, coeficiente y parte literal: en $-7x^{2}y$ el "
            "coeficiente es $-7$ y la parte literal es $x^{2}y$. Dos términos son **semejantes** "
            "si tienen exactamente la misma parte literal (mismas letras, mismos exponentes). "
            "Para **reducirlos** se suman los coeficientes y la parte literal se copia igual. "
            "Si no hay número delante, el coeficiente es 1: $x = 1x$."
        ),
        instruccion="Reduce los términos semejantes.",
        generar=_generar_lenguaje,
    ),
    "suma_resta": Modulo(
        nombre="Suma y resta de polinomios",
        teoria=(
            "Para **sumar** polinomios se quitan los paréntesis (un $+$ delante no cambia "
            "ningún signo) y se reducen los términos semejantes. Para **restar**, el $-$ "
            "delante del paréntesis cambia el signo de **todos** los términos de adentro: "
            "$-(a - b) = -a + b$. Si hay signos de agrupación unos dentro de otros, se empieza "
            "por el de más adentro."
        ),
        instruccion="Quita los signos de agrupación y reduce los términos semejantes.",
        generar=_generar_suma_resta,
        admite_encuentra_el_error=True,
    ),
    "multiplicacion": Modulo(
        nombre="Multiplicación",
        teoria=(
            "Monomio por monomio: se multiplican los coeficientes (ley de signos) y se "
            "**suman** los exponentes de la misma letra: $x^{m} \\cdot x^{n} = x^{m+n}$. Una "
            "letra sin exponente tiene exponente 1. Con polinomios se usa la propiedad "
            "distributiva: cada término del primero multiplica a cada término del segundo, y "
            "al final se reducen los semejantes."
        ),
        instruccion="Multiplica y reduce los términos semejantes.",
        generar=_generar_multiplicacion,
        admite_encuentra_el_error=True,
    ),
}


def generar(modulo: str, nivel: str, semilla: int | None = None) -> Ejercicio:
    """Genera un ejercicio verificado. La misma semilla da el mismo ejercicio."""
    if modulo not in MODULOS:
        raise ValueError(f"Módulo desconocido: {modulo!r}. Opciones: {list(MODULOS)}")
    if nivel not in NIVELES:
        raise ValueError(f"Nivel desconocido: {nivel!r}. Opciones: {list(NIVELES)}")
    if semilla is None:
        semilla = random.SystemRandom().randrange(100_000, 1_000_000)
    rng = random.Random(semilla)
    info = MODULOS[modulo]
    con_error = info.admite_encuentra_el_error and rng.random() < NIVELES[nivel]["prob_encuentra_error"]

    for _ in range(MAX_INTENTOS):
        try:
            borrador = info.generar(rng, nivel, con_error)
        except _Descartar:
            continue
        ej = _armar(modulo, nivel, semilla, borrador)
        if not revisar_ejercicio(ej):
            return ej
    raise RuntimeError(
        f"No se pudo generar un ejercicio válido de {modulo!r} en nivel {nivel!r} "
        f"(semilla {semilla}) después de {MAX_INTENTOS} intentos. Revisa las palancas de NIVELES."
    )
