import re
import shutil
import unicodedata
from datetime import date, datetime, time
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.datetime import from_excel

from config import (
    BASE_DIR,
    HORARIO_PATH,
    TEMPORALES_PATH,
    EXCEPCIONES_PATH,
    HISTORIAL_PATH,
)

HOJA_HORARIO = "horario"
HOJA_TEMPORALES = "AUTORIZACIONES_TEMPORALES"
HOJA_EXCEPCIONES = "EXCEPCIONES"

ENCABEZADOS_HORARIO = [
    "PLACA", "RESPONSABLE", "DEPARTAMENTO",
    "LUN", "MAR", "MIE", "JUE", "VIE", "SAB", "DOM",
    "HORA_INICIO", "HORA_FIN",
]

ENCABEZADOS_TEMPORALES = [
    "PLACA", "RESPONSABLE", "DEPARTAMENTO",
    "DESDE", "HASTA", "REEMPLAZA_A", "MOTIVO", "ACTIVO",
]

ENCABEZADOS_EXCEPCIONES = [
    "PLACA", "FECHA", "TIPO",
    "HORA_INICIO", "HORA_FIN", "MOTIVO", "ACTIVO",
]

ENCABEZADOS_HISTORIAL = [
    "ID", "Fecha", "Hora", "Placa", "Responsable", "Departamento",
    "Tipo autorización", "Horario", "Estado", "Advertencia", "Motivo",
    "Cámara", "Confianza (%)", "Captura",
]

# Índice dentro de la tupla fila[3:10]: lunes=0 ... domingo=6
INDICE_DIA = {
    0: 0,
    1: 1,
    2: 2,
    3: 3,
    4: 4,
    5: 5,
    6: 6,
}


def normalizar_texto(valor):
    if valor is None:
        return ""

    texto = str(valor).strip().upper()
    texto = "".join(
        c
        for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", texto)


def normalizar_placa(valor):
    return re.sub(r"[^A-Z0-9]", "", normalizar_texto(valor))


def es_si(valor):
    return normalizar_texto(valor) in {"SI", "S", "TRUE", "1", "ACTIVO"}


def a_fecha(valor):
    if isinstance(valor, datetime):
        return valor.date()

    if isinstance(valor, date):
        return valor

    if isinstance(valor, (int, float)):
        try:
            convertido = from_excel(valor)
            if isinstance(convertido, datetime):
                return convertido.date()
            return convertido
        except Exception:
            return None

    if isinstance(valor, str):
        for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
            try:
                return datetime.strptime(valor.strip(), formato).date()
            except ValueError:
                pass

    return None


def a_hora(valor):
    if isinstance(valor, datetime):
        return valor.time().replace(microsecond=0)

    if isinstance(valor, time):
        return valor.replace(microsecond=0)

    if isinstance(valor, (int, float)):
        numero = float(valor)

        if 0 <= numero < 1:
            segundos = round(numero * 86400) % 86400
            return time(
                segundos // 3600,
                (segundos % 3600) // 60,
                segundos % 60,
            )

        try:
            convertido = from_excel(valor)
            if isinstance(convertido, datetime):
                return convertido.time().replace(microsecond=0)
            if isinstance(convertido, time):
                return convertido.replace(microsecond=0)
        except Exception:
            return None

    if isinstance(valor, str):
        for formato in ("%H:%M", "%H:%M:%S", "%I:%M %p"):
            try:
                return datetime.strptime(valor.strip(), formato).time()
            except ValueError:
                pass

    return None


def a_datetime(valor):
    if isinstance(valor, datetime):
        return valor.replace(microsecond=0)

    if isinstance(valor, date):
        return datetime.combine(valor, time.min)

    if isinstance(valor, (int, float)):
        try:
            convertido = from_excel(valor)
            if isinstance(convertido, datetime):
                return convertido.replace(microsecond=0)
            if isinstance(convertido, date):
                return datetime.combine(convertido, time.min)
        except Exception:
            return None

    if isinstance(valor, str):
        for formato in (
            "%d/%m/%Y %H:%M",
            "%d/%m/%Y %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d %H:%M:%S",
            "%d/%m/%Y",
            "%Y-%m-%d",
        ):
            try:
                return datetime.strptime(valor.strip(), formato)
            except ValueError:
                pass

    return None


def hora_en_rango(actual, inicio, fin):
    if inicio is None or fin is None:
        return False

    if inicio <= fin:
        return inicio <= actual <= fin

    # También soporta horarios que crucen medianoche.
    return actual >= inicio or actual <= fin


def hora_texto(valor):
    return valor.strftime("%H:%M") if valor else "--:--"


def _leer_encabezados(ws, cantidad):
    return [
        normalizar_texto(ws.cell(1, columna).value)
        for columna in range(1, cantidad + 1)
    ]


def _validar_archivo(ruta, hoja, encabezados):
    if not ruta.exists():
        return f"Falta el archivo {ruta.name}"

    try:
        wb = load_workbook(ruta, read_only=True, data_only=True)

        if hoja not in wb.sheetnames:
            wb.close()
            return f"{ruta.name}: falta la hoja '{hoja}'"

        ws = wb[hoja]
        actuales = _leer_encabezados(ws, len(encabezados))
        esperados = [normalizar_texto(x) for x in encabezados]
        wb.close()

        if actuales != esperados:
            return f"{ruta.name}: encabezados incorrectos"

    except Exception as error:
        return f"{ruta.name}: {error}"

    return None


def validar_configuracion():
    errores = [
        error
        for error in (
            _validar_archivo(HORARIO_PATH, HOJA_HORARIO, ENCABEZADOS_HORARIO),
            _validar_archivo(
                TEMPORALES_PATH,
                HOJA_TEMPORALES,
                ENCABEZADOS_TEMPORALES,
            ),
            _validar_archivo(
                EXCEPCIONES_PATH,
                HOJA_EXCEPCIONES,
                ENCABEZADOS_EXCEPCIONES,
            ),
        )
        if error
    ]

    if errores:
        print("\nERROR DE CONFIGURACION")
        for error in errores:
            print(" -", error)
        print()
        return False

    return True


def buscar_permanente(placa):
    placa = normalizar_placa(placa)

    wb = load_workbook(HORARIO_PATH, read_only=True, data_only=True)
    ws = wb[HOJA_HORARIO]

    try:
        for fila in ws.iter_rows(min_row=2, values_only=True):
            if normalizar_placa(fila[0]) != placa:
                continue

            return {
                "placa": placa,
                "responsable": str(fila[1] or "").strip(),
                "departamento": str(fila[2] or "").strip(),
                "dias": tuple(fila[3:10]),
                "hora_inicio": a_hora(fila[10]),
                "hora_fin": a_hora(fila[11]),
            }
    finally:
        wb.close()

    return None


def evaluar_horario_habitual(permanente, momento):
    dia_activo = es_si(permanente["dias"][INDICE_DIA[momento.weekday()]])
    inicio = permanente["hora_inicio"]
    fin = permanente["hora_fin"]

    if not dia_activo:
        return {
            "estado_horario": "DIA FUERA DE HORARIO HABITUAL",
            "advertencia": "VEHICULO REGISTRADO EN DIA NO HABITUAL",
        }

    if inicio is None or fin is None:
        return {
            "estado_horario": "HORARIO INCOMPLETO",
            "advertencia": "HORARIO HABITUAL INCOMPLETO EN EXCEL",
        }

    etiqueta = f"{hora_texto(inicio)}-{hora_texto(fin)}"

    if hora_en_rango(momento.time(), inicio, fin):
        return {
            "estado_horario": f"DENTRO DE HORARIO ({etiqueta})",
            "advertencia": "",
        }

    return {
        "estado_horario": f"FUERA DE HORARIO ({etiqueta})",
        "advertencia": "VEHICULO REGISTRADO FUERA DE HORARIO HABITUAL",
    }


def buscar_excepcion(placa, momento):
    placa = normalizar_placa(placa)

    wb = load_workbook(EXCEPCIONES_PATH, read_only=True, data_only=True)
    ws = wb[HOJA_EXCEPCIONES]

    try:
        for fila in ws.iter_rows(min_row=2, values_only=True):
            if normalizar_placa(fila[0]) != placa:
                continue

            if a_fecha(fila[1]) != momento.date():
                continue

            if not es_si(fila[6]):
                continue

            return {
                "tipo": normalizar_texto(fila[2]),
                "hora_inicio": a_hora(fila[3]),
                "hora_fin": a_hora(fila[4]),
                "motivo": str(fila[5] or "").strip(),
            }
    finally:
        wb.close()

    return None


def evaluar_excepcion(excepcion, momento):
    tipo = excepcion["tipo"]

    if tipo == "SIN_OPERACION":
        return {
            "estado_horario": "SIN OPERACION PROGRAMADA",
            "advertencia": (
                "VEHICULO REGISTRADO FUERA DE OPERACION PROGRAMADA"
            ),
            "motivo": excepcion["motivo"],
        }

    if tipo == "HORARIO_ESPECIAL":
        inicio = excepcion["hora_inicio"]
        fin = excepcion["hora_fin"]

        if inicio is None or fin is None:
            return {
                "estado_horario": "EXCEPCION INCOMPLETA",
                "advertencia": "HORARIO ESPECIAL INCOMPLETO EN EXCEL",
                "motivo": excepcion["motivo"],
            }

        etiqueta = f"{hora_texto(inicio)}-{hora_texto(fin)}"

        if hora_en_rango(momento.time(), inicio, fin):
            return {
                "estado_horario": f"DENTRO DE HORARIO ESPECIAL ({etiqueta})",
                "advertencia": "",
                "motivo": excepcion["motivo"],
            }

        return {
            "estado_horario": f"FUERA DE HORARIO ESPECIAL ({etiqueta})",
            "advertencia": (
                "VEHICULO REGISTRADO FUERA DE HORARIO ESPECIAL"
            ),
            "motivo": excepcion["motivo"],
        }

    return {
        "estado_horario": "EXCEPCION NO VALIDA",
        "advertencia": "TIPO DE EXCEPCION NO RECONOCIDO",
        "motivo": excepcion["motivo"],
    }


def evaluar_temporal(placa, momento):
    placa = normalizar_placa(placa)

    wb = load_workbook(TEMPORALES_PATH, read_only=True, data_only=True)
    ws = wb[HOJA_TEMPORALES]

    encontrados = []

    try:
        for fila in ws.iter_rows(min_row=2, values_only=True):
            if normalizar_placa(fila[0]) != placa:
                continue

            registro = {
                "responsable": str(fila[1] or "").strip(),
                "departamento": str(fila[2] or "").strip(),
                "desde": a_datetime(fila[3]),
                "hasta": a_datetime(fila[4]),
                "reemplaza_a": normalizar_placa(fila[5]),
                "motivo": str(fila[6] or "").strip(),
                "activo": es_si(fila[7]),
            }

            encontrados.append(registro)

            if (
                registro["activo"]
                and registro["desde"] is not None
                and registro["hasta"] is not None
                and registro["desde"] <= momento <= registro["hasta"]
            ):
                motivo = registro["motivo"]

                if registro["reemplaza_a"]:
                    reemplazo = f"Reemplaza a {registro['reemplaza_a']}"
                    motivo = f"{motivo} | {reemplazo}" if motivo else reemplazo

                return {
                    "placa": placa,
                    "autorizado": True,
                    "responsable": registro["responsable"],
                    "departamento": registro["departamento"],
                    "tipo_autorizacion": "TEMPORAL",
                    "estado_horario": (
                        "VIGENTE HASTA "
                        + registro["hasta"].strftime("%d/%m/%Y %H:%M")
                    ),
                    "advertencia": "",
                    "motivo": motivo,
                }
    finally:
        wb.close()

    if not encontrados:
        advertencia = "VEHICULO NO REGISTRADO"
    else:
        activos = [item for item in encontrados if item["activo"]]

        if not activos:
            advertencia = "AUTORIZACION TEMPORAL INACTIVA"
        elif all(
            item["hasta"] is not None and item["hasta"] < momento
            for item in activos
        ):
            advertencia = "AUTORIZACION TEMPORAL VENCIDA"
        elif all(
            item["desde"] is not None and item["desde"] > momento
            for item in activos
        ):
            advertencia = "AUTORIZACION TEMPORAL AUN NO VIGENTE"
        else:
            advertencia = "AUTORIZACION TEMPORAL NO VIGENTE"

    return {
        "placa": placa,
        "autorizado": False,
        "responsable": "",
        "departamento": "",
        "tipo_autorizacion": "NO REGISTRADO",
        "estado_horario": "-",
        "advertencia": advertencia,
        "motivo": "",
    }


def evaluar_acceso(placa, momento=None):
    momento = momento or datetime.now()
    placa = normalizar_placa(placa)

    permanente = buscar_permanente(placa)

    if permanente is None:
        return evaluar_temporal(placa, momento)

    resultado = {
        "placa": placa,
        "autorizado": True,
        "responsable": permanente["responsable"],
        "departamento": permanente["departamento"],
        "tipo_autorizacion": "PERMANENTE",
        "estado_horario": "",
        "advertencia": "",
        "motivo": "",
    }

    excepcion = buscar_excepcion(placa, momento)

    if excepcion is not None:
        resultado.update(evaluar_excepcion(excepcion, momento))
        return resultado

    resultado.update(evaluar_horario_habitual(permanente, momento))
    return resultado


def crear_historial():
    wb = Workbook()
    ws = wb.active
    ws.title = "Historial de Accesos"
    ws.append(ENCABEZADOS_HISTORIAL)

    for celda in ws[1]:
        celda.fill = PatternFill("solid", fgColor="1F4E78")
        celda.font = Font(color="FFFFFF", bold=True)
        celda.alignment = Alignment(horizontal="center", vertical="center")

    anchos = {
        "A": 9,
        "B": 13,
        "C": 12,
        "D": 15,
        "E": 34,
        "F": 23,
        "G": 20,
        "H": 38,
        "I": 18,
        "J": 46,
        "K": 48,
        "L": 16,
        "M": 18,
        "N": 18,
    }

    for columna, ancho in anchos.items():
        ws.column_dimensions[columna].width = ancho

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:N100000"
    wb.save(HISTORIAL_PATH)
    wb.close()


def preparar_historial():
    if not HISTORIAL_PATH.exists():
        crear_historial()
        return True

    try:
        wb = load_workbook(HISTORIAL_PATH, read_only=True, data_only=True)
        ws = wb.active

        actuales = _leer_encabezados(ws, len(ENCABEZADOS_HISTORIAL))
        esperados = [normalizar_texto(x) for x in ENCABEZADOS_HISTORIAL]
        wb.close()

        if actuales == esperados:
            return True

        backup = BASE_DIR / (
            "historial_accesos_backup_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".xlsx"
        )

        shutil.copy2(HISTORIAL_PATH, backup)
        HISTORIAL_PATH.unlink()
        crear_historial()

        print(f"Historial anterior respaldado como {backup.name}")
        return True

    except PermissionError:
        print("Cierre historial_accesos.xlsx antes de iniciar el sistema.")
        return False

    except Exception as error:
        print("No se pudo preparar el historial:", error)
        return False


def registrar_acceso(evaluacion, confianza, camara, imagen=None):
    try:
        wb = load_workbook(HISTORIAL_PATH)
        ws = wb.active
        ahora = datetime.now()

        estado = "AUTORIZADO" if evaluacion["autorizado"] else "DENEGADO"

        ws.append([
            ws.max_row,
            ahora.date(),
            ahora.time().replace(microsecond=0),
            evaluacion["placa"],
            evaluacion.get("responsable") or "No registrado",
            evaluacion.get("departamento") or "-",
            evaluacion.get("tipo_autorizacion") or "-",
            evaluacion.get("estado_horario") or "-",
            estado,
            evaluacion.get("advertencia") or "",
            evaluacion.get("motivo") or "",
            camara,
            round(float(confianza), 2),
            "Ver imagen" if imagen else "",
        ])

        fila = ws.max_row
        ws.cell(fila, 2).number_format = "dd/mm/yyyy"
        ws.cell(fila, 3).number_format = "hh:mm:ss"
        ws.cell(fila, 13).number_format = '0.00"%"'

        celda_estado = ws.cell(fila, 9)

        if not evaluacion["autorizado"]:
            celda_estado.fill = PatternFill("solid", fgColor="FFC7CE")
            celda_estado.font = Font(color="9C0006", bold=True)
        elif evaluacion.get("advertencia"):
            celda_estado.fill = PatternFill("solid", fgColor="FFEB9C")
            celda_estado.font = Font(color="9C6500", bold=True)
        else:
            celda_estado.fill = PatternFill("solid", fgColor="C6EFCE")
            celda_estado.font = Font(color="006100", bold=True)

        if imagen:
            celda_captura = ws.cell(fila, 14)
            celda_captura.hyperlink = Path(imagen).resolve().as_uri()
            celda_captura.style = "Hyperlink"

        wb.save(HISTORIAL_PATH)
        wb.close()
        return True

    except PermissionError:
        print(
            "ADVERTENCIA: historial_accesos.xlsx esta abierto. "
            "Cierre el archivo para guardar nuevos eventos."
        )
        return False

    except Exception as error:
        print("Error guardando historial:", error)
        return False


def inicializar_sistema():
    return validar_configuracion() and preparar_historial()
