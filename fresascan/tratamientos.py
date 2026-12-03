"""
tratamientos.py - Convierte las detecciones del modelo en un diagnóstico legible y un tratamiento.

Textos revisados en octubre de 2026 con guías de extensión universitaria (UC IPM, UF/IFAS,
NC State, Univ. de Minnesota y UMass); el detalle y las fuentes están en el documento
"Fichas de manejo: enfermedades de la fresa (FresaScan)". Es información orientativa: todo
producto debe tener registro COFEPRIS para fresa y aplicarse según su etiqueta, con la
asesoría de un ingeniero agrónomo.
"""

INFO_MANCHA_ANGULAR = {
    "nombre": "Mancha Angular",
    "agente": "Bacteria Xanthomonas fragariae",
    "descripcion": ("Manchas pequeñas, angulosas y de aspecto acuoso en el envés, limitadas por las "
                    "nervaduras; a contraluz se ven translúcidas. Con humedad sueltan gotas pegajosas "
                    "de bacteria. Se favorece con días frescos, noches frías y hoja mojada. Es una "
                    "bacteria: no hay producto que la cure, el control es preventivo."),
    "inmediato": [
        "No trabajes ni coseches cuando las plantas estén mojadas: el agua y el contacto dispersan la bacteria.",
        "Atiende y cosecha primero los surcos sanos y al final los que tienen la mancha.",
        "Retira las hojas más afectadas y sácalas del cultivo.",
    ],
    "manejo": [
        "Riega por goteo y evita la aspersión, también la usada contra heladas (mejor cubierta flotante o túnel).",
        "Favorece que el follaje seque rápido: sitio soleado y ventilado, sin malezas.",
        "El cobre solo ayuda como preventivo y a dosis baja; aplicado seguido enrojece hojas y baja el "
        "rendimiento. Consulta a un agrónomo y usa solo productos con registro COFEPRIS para fresa.",
    ],
    "prevencion": [
        "Usa plántulas certificadas libres de la bacteria: es la medida más eficaz.",
        "Retira o incorpora al suelo los restos de plantas al terminar el ciclo.",
        "Monitorea el envés de las hojas cada semana en temporadas frescas y húmedas.",
    ],
}

INFO_SANA = {
    "nombre": "Sana",
    "descripcion": "No se encontraron síntomas de ninguna enfermedad por encima del umbral de confianza.",
    "inmediato": [],
    "manejo": [
        "Mantén el riego por goteo y evita mojar el follaje.",
        "Repite el monitoreo semanal, sobre todo después de lluvias o noches frías.",
    ],
    "prevencion": [
        "Usa plántulas certificadas y limpia herramientas y equipo al pasar de un lote a otro.",
    ],
}


# Clases del dataset de enfermedades de fresa (7 clases) con su nombre en español
NOMBRES_ES = {
    "angular_leafspot": "Mancha Angular",
    "anthracnose_fruit_rot": "Antracnosis del fruto",
    "blossom_blight": "Tizón de la flor",
    "gray_mold": "Moho gris (Botrytis)",
    "leaf_spot": "Mancha foliar común",
    "powdery_mildew_fruit": "Oídio en fruto",
    "powdery_mildew_leaf": "Oídio en hoja",
}

# El oídio es la misma enfermedad en hoja y en fruto; el manejo es uno solo
_OIDIO_MANEJO = [
    "Ventila túneles e invernaderos para bajar la humedad relativa; el goteo no lo previene.",
    "Evita el exceso de nitrógeno y la sombra.",
    "La protección debe ser preventiva: desde un mes después del trasplante y en floración. El azufre "
    "funciona pero quema con calor intenso; rota grupos FRAC según indique un agrónomo y la etiqueta.",
]

# Información específica de las otras 6 enfermedades que reconoce el modelo
INFO_POR_CLASE = {
    "anthracnose_fruit_rot": {
        "agente": "Hongo Colletotrichum acutatum",
        "descripcion": ("Manchas hundidas y oscuras en el fruto, con tejido firme y seco; con humedad "
                        "aparece una masa de esporas color salmón o naranja. Es de clima cálido y "
                        "lluvioso, y suele llegar en plántulas de vivero infectadas."),
        "inmediato": ["Retira del cultivo los frutos enfermos, las plantas muertas y los restos vegetales.",
                      "No pases de un lote enfermo a uno sano sin limpiar equipo y calzado, ni trabajes con plantas mojadas."],
        "manejo": ["Riega por goteo y usa acolchado para evitar salpicaduras.",
                   "El control químico es preventivo (captan como base, rotando grupos FRAC). Las "
                   "estrobilurinas (FRAC 11) ya no son confiables contra esta enfermedad."],
        "prevencion": ["Compra plántulas sanas de un vivero confiable: es la fuente más común de infección.",
                       "Rota con cultivos que no sean hospederos y evita plantaciones de varios años."],
    },
    "blossom_blight": {
        "agente": "Botrytis cinerea o Colletotrichum acutatum (síntoma, no enfermedad única)",
        "descripcion": ("Flores y pedicelos que se secan y se ponen café. Lo causan el moho gris (con "
                        "lluvia y 18 a 24 °C) o la antracnosis (con lluvia y 25 a 30 °C). La infección "
                        "ocurre en la flor y la pudrición del fruto aparece semanas después."),
        "inmediato": ["Retira las flores secas y sácalas del cultivo.",
                      "Si puedes, confirma el hongo causante con un laboratorio de sanidad vegetal."],
        "manejo": ["Protege la floración desde 5 a 10 % de flores abiertas hasta el final, con productos "
                   "para el hongo causante y rotando grupos FRAC.",
                   "Los túneles y el riego por goteo reducen mucho la enfermedad."],
        "prevencion": ["Monitorea cada semana desde antes de la floración, sobre todo con lluvia."],
    },
    "gray_mold": {
        "agente": "Hongo Botrytis cinerea",
        "descripcion": ("Mancha café claro que suele empezar bajo el cáliz y se cubre de moho gris "
                        "aterciopelado. Infecta por la flor con 17 a 25 °C y muchas horas de follaje "
                        "mojado; el síntoma aparece en el fruto 2 a 4 semanas después."),
        "inmediato": ["Retira con cuidado los frutos podridos, dañados o momificados, sin sacudirlos (liberan esporas).",
                      "Cosecha toda la fruta madura en cada pasada y enfríala cuanto antes."],
        "manejo": ["Usa túneles y acolchado plástico, evitando charcos donde toca el fruto.",
                   "Protege desde inicio de floración cuando el clima sea fresco y húmedo. Botrytis "
                   "resiste a muchos fungicidas: rota grupos FRAC y combina con un multisitio (captan)."],
        "prevencion": ["Elimina restos de plantas muertas, que son fuente de esporas."],
    },
    "leaf_spot": {
        "agente": "Hongo Mycosphaerella fragariae",
        "descripcion": ("Manchas redondas de 3 a 6 mm, moradas, que luego tienen centro gris o blanco "
                        "y borde morado; a contraluz no son translúcidas, a diferencia de la Mancha "
                        "Angular. Con acolchado plástico rara vez es grave."),
        "inmediato": ["Retira las hojas infectadas cuando sea práctico."],
        "manejo": ["Riega por goteo y evita mojar las hojas.",
                   "Normalmente no requiere fungicida propio; solo si el monitoreo muestra mucha "
                   "infección en hojas nuevas, consulta a un agrónomo."],
        "prevencion": ["Usa plántulas sanas y descarta las muy manchadas al trasplantar."],
    },
    "powdery_mildew_fruit": {
        "agente": "Hongo Podosphaera aphanis",
        "descripcion": ("Polvo blanco sobre flores y frutos; el fruto queda duro, opaco y sin valor "
                        "comercial. No necesita hoja mojada: prospera con humedad relativa alta, "
                        "follaje seco y 15 a 27 °C, típico de túnel e invernadero."),
        "inmediato": ["Retira los frutos afectados y revisa el envés de las hojas cercanas."],
        "manejo": _OIDIO_MANEJO,
        "prevencion": ["Monitorea el envés de las hojas cada semana; se controla mejor en sus primeros síntomas."],
    },
    "powdery_mildew_leaf": {
        "agente": "Hongo Podosphaera aphanis",
        "descripcion": ("Polvo blanco en el envés de las hojas, que se enrollan hacia arriba y toman "
                        "manchas rojizas. No necesita hoja mojada: prospera con humedad relativa alta, "
                        "follaje seco y 15 a 27 °C, típico de túnel e invernadero."),
        "inmediato": ["Retira las hojas más afectadas y sácalas del cultivo."],
        "manejo": _OIDIO_MANEJO,
        "prevencion": ["Elige variedades menos susceptibles y monitorea el envés de las hojas cada semana."],
    },
}

GENERALES = {
    "inmediato": ["Limpia herramientas, manos y equipo al pasar de plantas enfermas a sanas."],
    "prevencion": ["Revisa otras plantas del lote para ver qué tan extendida está, y confirma con un agrónomo."],
}


def nombre_es(nombre_clase):
    return NOMBRES_ES.get(nombre_clase, nombre_clase.replace("_", " ").capitalize())


def _es_mancha_angular(nombre_clase):
    # Solo "angular": "Mancha foliar común" (leaf_spot) es otra enfermedad
    return "angular" in nombre_clase.lower()


def _severidad(num_lesiones):
    """Heurística simple por conteo de lesiones en la foto (ajústala con un agrónomo)."""
    if num_lesiones == 0:
        return "Ninguna"
    if num_lesiones <= 3:
        return "Leve"
    if num_lesiones <= 9:
        return "Moderada"
    return "Severa"


def construir_diagnostico(detecciones, umbral):
    lesiones = [d for d in detecciones if _es_mancha_angular(d["clase"])]
    otras = [d for d in detecciones if not _es_mancha_angular(d["clase"])]
    if lesiones:
        info = INFO_MANCHA_ANGULAR
        confianza = max(d["confianza"] for d in lesiones) * 100
        estado = "enfermo"
    elif otras:
        # El modelo vio otra enfermedad: no se debe reportar la hoja como sana
        principal = max(otras, key=lambda d: d["confianza"])
        lesiones = [d for d in otras if d["clase"] == principal["clase"]]
        esp = INFO_POR_CLASE.get(principal["clase"], {"agente": None, "descripcion": "",
                                                       "inmediato": [], "manejo": [], "prevencion": []})
        info = {
            "nombre": nombre_es(principal["clase"]),
            "agente": esp["agente"],
            "descripcion": esp["descripcion"],
            "inmediato": esp["inmediato"] + GENERALES["inmediato"],
            "manejo": esp["manejo"],
            "prevencion": esp["prevencion"] + GENERALES["prevencion"],
        }
        confianza = principal["confianza"] * 100
        estado = "otra"
    else:
        info = INFO_SANA
        confianza = 0.0          # un detector no da "probabilidad de sana": solo ausencia de lesiones
        estado = "sana"

    recomendaciones = info["inmediato"] + info["manejo"] + info["prevencion"]
    return {
        "estado": estado,
        "plaga": info["nombre"],
        "agente": info.get("agente"),
        "descripcion": info["descripcion"],
        "confianza": round(confianza, 1),
        "num_detecciones": len(lesiones),
        "severidad": _severidad(len(lesiones)),
        "umbral": round(umbral * 100),
        "tratamiento": {
            "inmediato": info["inmediato"],
            "manejo": info["manejo"],
            "prevencion": info["prevencion"],
        },
        "tratamiento_texto": "\n".join(recomendaciones),
    }
