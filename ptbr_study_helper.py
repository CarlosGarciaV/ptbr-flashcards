#!/usr/bin/env python3
"""
ptbr_study_helper.py
Herramienta de apoyo en Google Antigravity para el Tutor Socrático de Portugués Brasileño (PT-BR).

Funciones principales:
1. Ingiere el bloque JSON emitido por el comando "guardar estado" del Skill socratic-ptbr-tutor.
2. Mantiene un historial acumulativo en 'historial_ptbr.json' (progreso MCER, errores fósiles, glosario, reglas y conjugaciones).
3. Genera un reporte visual de evolución en Markdown ('progreso_ptbr.md').
4. Genera una chuleta acumulativa de gramática y conjugación ('gramatica_referencia_ptbr.md').
5. Exporta tarjetas de repetición espaciada listas para importar en Anki ('tarjetas_anki_ptbr.csv'), incluyendo conjugaciones.
6. Genera una guía de entrenamiento fonético de pares mínimos ES vs. PT-BR ('entrenamiento_fonetico.md').

Uso:
    python ptbr_study_helper.py --estado nuevo_estado.json
    python ptbr_study_helper.py --pegar   (permite pegar el JSON directamente en consola)
    python ptbr_study_helper.py --reporte (regenera reportes y tarjetas desde el historial)
"""

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent
HISTORIAL_PATH = BASE_DIR / "historial_ptbr.json"
REPORTE_MD_PATH = BASE_DIR / "progreso_ptbr.md"
GRAMATICA_MD_PATH = BASE_DIR / "gramatica_referencia_ptbr.md"
ANKI_CSV_PATH = BASE_DIR / "tarjetas_anki_ptbr.csv"
FONETICA_MD_PATH = BASE_DIR / "entrenamiento_fonetico.md"

PARES_MINIMOS_BASE = [
    {
        "categoria": "Falsos Amigos Críticos (Heterossemânticos)",
        "ptbr": "obrigado / forçado",
        "esp_trampa": "obligado",
        "explicacion": "'Obrigado' significa 'gracias' (y concuerda en género: obrigado/obrigada) o 'forzado por obligación legal'. Para 'me vi obligado a hacerlo', usa 'fui forçado / tive que fazer'.",
        "ejemplo": "Fui forçado a reiniciar o servidor; muito obrigado pela paciência."
    },
    {
        "categoria": "Falsos Amigos Críticos (Heterossemânticos)",
        "ptbr": "todavia / ainda",
        "esp_trampa": "todavía",
        "explicacion": "'Todavia' en portugués significa 'sin embargo / no obstante'. Para 'todavía' (aún), usa 'ainda'.",
        "ejemplo": "O equipamento chegou; todavia, ainda não fizemos o teste final."
    },
    {
        "categoria": "Falsos Amigos Críticos (Heterossemânticos)",
        "ptbr": "apontar / apontamento",
        "esp_trampa": "apuntar (tomar nota)",
        "explicacion": "En ingeniería en Brasil, 'apontar' significa señalar/indicar un fallo o dirigir un sensor; 'apontamento' es el registro de horas o desviaciones.",
        "ejemplo": "O sensor apontou uma falha de pressão durante o turno."
    },
    {
        "categoria": "Falsos Amigos Críticos (Heterossemânticos)",
        "ptbr": "exquisito / requintado",
        "esp_trampa": "exquisito (delicioso)",
        "explicacion": "'Esquisito' significa raro, extraño o sospechoso. Si dices que la comida está 'esquisita', ofendes al anfitrión.",
        "ejemplo": "Esse ruído no motor está muito esquisito, precisamos verificar."
    },
    {
        "categoria": "Falsos Amigos Críticos (Heterossemânticos)",
        "ptbr": "escritório / escrivaninha",
        "esp_trampa": "escritorio",
        "explicacion": "'Escritório' es la oficina (lugar de trabajo). El mueble es 'escrivaninha'.",
        "ejemplo": "Amanhã estarei no escritório em São Paulo."
    },
    {
        "categoria": "Fonética PT-BR (Palatalización T/D + I)",
        "ptbr": "dia, ótimo, diferente, cliente",
        "esp_trampa": "Pronunciar T y D dentales secas como en español",
        "explicacion": "En la mayor parte de Brasil (SP, RJ, Sul), 'ti' suena como 'chi' y 'di' como 'dji'. 'Cliente' termina en '-tchi'.",
        "ejemplo": "Bom dia! O atendimento ao cliente foi ótimo."
    },
    {
        "categoria": "Fonética PT-BR (Nasalización -ão / -ões)",
        "ptbr": "manutenção, informações, não, então",
        "esp_trampa": "Pronunciar como '-on' alveolar",
        "explicacion": "El aire debe salir simultáneamente por nariz y boca sin tocar el paladar con la punta de la lengua al final.",
        "ejemplo": "Não temos todas as informações da manutenção ainda."
    }
]


def cargar_historial() -> Dict[str, Any]:
    if HISTORIAL_PATH.exists():
        with open(HISTORIAL_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        data.setdefault("reglas_aprendidas_acumuladas", [])
        data.setdefault("conjugaciones_clave_acumuladas", [])
        return data
    return {
        "sesiones": [],
        "skill_map_actual": {},
        "errores_fosiles_acumulados": [],
        "vocabulario_tecnico_acumulado": [],
        "reglas_aprendidas_acumuladas": [],
        "conjugaciones_clave_acumuladas": []
    }


def guardar_historial(data: Dict[str, Any]) -> None:
    with open(HISTORIAL_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def normalizar_clave(texto: str) -> str:
    return texto.strip().lower()


def integrar_estado(nuevo_estado: Dict[str, Any]) -> Dict[str, Any]:
    historial = cargar_historial()
    fecha = nuevo_estado.get("fecha") or datetime.now().strftime("%Y-%m-%d")
    nuevo_estado["fecha_registro"] = datetime.now().isoformat(timespec="seconds")

    historial["sesiones"].append(nuevo_estado)
    if "skill_map" in nuevo_estado:
        historial["skill_map_actual"] = nuevo_estado["skill_map"]

    existentes_err = {
        normalizar_clave(e.get("ptbr_erroneo", "")): e
        for e in historial["errores_fosiles_acumulados"]
    }
    for err in nuevo_estado.get("errores_fosiles", []):
        clave = normalizar_clave(err.get("ptbr_erroneo", ""))
        if clave:
            err["ultima_vez"] = fecha
            err["veces_detectado"] = existentes_err.get(clave, {}).get("veces_detectado", 0) + 1
            existentes_err[clave] = err
    historial["errores_fosiles_acumulados"] = list(existentes_err.values())

    existentes_voc = {
        normalizar_clave(v.get("ptbr", "")): v
        for v in historial["vocabulario_tecnico_acumulado"]
    }
    for voc in nuevo_estado.get("vocabulario_tecnico", []):
        clave = normalizar_clave(voc.get("ptbr", ""))
        if clave:
            voc["fecha_agregado"] = existentes_voc.get(clave, {}).get("fecha_agregado", fecha)
            existentes_voc[clave] = voc
    historial["vocabulario_tecnico_acumulado"] = list(existentes_voc.values())

    existentes_reglas = {
        normalizar_clave(r.get("titulo", "")): r
        for r in historial["reglas_aprendidas_acumuladas"]
    }
    for reg in nuevo_estado.get("reglas_aprendidas", []):
        clave = normalizar_clave(reg.get("titulo", ""))
        if clave:
            reg["fecha_agregado"] = existentes_reglas.get(clave, {}).get("fecha_agregado", fecha)
            existentes_reglas[clave] = reg
    historial["reglas_aprendidas_acumuladas"] = list(existentes_reglas.values())

    existentes_conj = {
        normalizar_clave(f"{c.get('verbo', '')}|{c.get('tiempo', '')}|{c.get('persona', '')}"): c
        for c in historial["conjugaciones_clave_acumuladas"]
    }
    for conj in nuevo_estado.get("conjugaciones_clave", []):
        clave = normalizar_clave(f"{conj.get('verbo', '')}|{conj.get('tiempo', '')}|{conj.get('persona', '')}")
        if clave != "||":
            conj["fecha_agregado"] = existentes_conj.get(clave, {}).get("fecha_agregado", fecha)
            existentes_conj[clave] = conj
    historial["conjugaciones_clave_acumuladas"] = list(existentes_conj.values())

    guardar_historial(historial)
    return historial


def generar_reporte_md(historial: Dict[str, Any]) -> None:
    smap = historial.get("skill_map_actual", {})
    sesiones = historial.get("sesiones", [])
    errores = sorted(
        historial.get("errores_fosiles_acumulados", []),
        key=lambda x: x.get("veces_detectado", 1),
        reverse=True
    )
    vocab = historial.get("vocabulario_tecnico_acumulado", [])

    etiquetas = {
        "gramatica_contraste": "Gramática y Contraste",
        "lectura_inferencia": "Lectura e Inferencia",
        "escritura_corporativa": "Escritura Corporativa",
        "produccion_oral": "Producción Oral",
        "comprension_auditiva": "Comprensión Auditiva"
    }

    lineas = [
        "# Panel de Progreso — Portugués Brasileño (PT-BR)",
        f"*Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Sesiones registradas: {len(sesiones)}*",
        "",
        "## 1. Mapa de Habilidades Actual (Escala 0–4)",
        "| Dimensión | Nivel | Barra |",
        "| :--- | :---: | :--- |"
    ]

    for k, nombre in etiquetas.items():
        val = int(smap.get(k, 0))
        barra = "█" * val + "░" * (4 - val)
        lineas.append(f"| {nombre} | `{val}/4` | `{barra}` |")

    if sesiones and sesiones[-1].get("proximo_foco"):
        lineas.extend([
            "",
            f"> **Próximo foco recomendado:** {sesiones[-1]['proximo_foco']}"
        ])

    lineas.extend([
        "",
        "## 2. Errores Fósiles Prioritarios (Interferencia ES -> PT-BR)",
        "| Tipo | Trampa Español | Error Detectado | Forma Natural PT-BR | Recurrencia |",
        "| :--- | :--- | :--- | :--- | :---: |"
    ])
    for e in errores:
        lineas.append(
            f"| {e.get('tipo', '-')} | {e.get('esp', '-')} | ~~{e.get('ptbr_erroneo', '-')}~~ | "
            f"**{e.get('ptbr_correcto', '-')}** | {e.get('veces_detectado', 1)}x |"
        )

    lineas.extend([
        "",
        "## 3. Glosario Técnico y Corporativo Acumulado",
        "| Término PT-BR | Equivalente Español | Contexto de Uso |",
        "| :--- | :--- | :--- |"
    ])
    for v in vocab:
        lineas.append(f"| **{v.get('ptbr', '-')}** | {v.get('esp', '-')} | {v.get('nota', '-')} |")

    with open(REPORTE_MD_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")


def generar_gramatica_referencia_md(historial: Dict[str, Any]) -> None:
    reglas = historial.get("reglas_aprendidas_acumuladas", [])
    conjs = historial.get("conjugaciones_clave_acumuladas", [])

    lineas = [
        "# Manual de Referencia Rápida — Fundamentos PT-BR",
        f"*Actualizado: {datetime.now().strftime('%Y-%m-%d %H:%M')}*",
        "",
        "## 1. Reglas y Patrones Estructurales Acumulados",
    ]

    if not reglas:
        lineas.append("*Aún no se han registrado fichas de `modo fundamentos`. Usa `guardar estado` al terminar una ficha.*")
    else:
        for idx, r in enumerate(reglas, 1):
            lineas.extend([
                f"### {idx}. [{r.get('bloque', 'General')}] {r.get('titulo', 'Regla')}",
                f"- **Regla:** {r.get('regla', '-')}",
                f"- **Ejemplo:** *{r.get('ejemplo', '-')}*",
                ""
            ])

    lineas.extend([
        "## 2. Banco de Conjugaciones Clave",
        "| Verbo | Tiempo | Persona | Forma PT-BR | Ejemplo en Contexto |",
        "| :--- | :--- | :--- | :--- | :--- |"
    ])
    for c in conjs:
        lineas.append(
            f"| **{c.get('verbo', '-')}** | {c.get('tiempo', '-')} | `{c.get('persona', '-')}` | "
            f"**{c.get('forma', '-')}** | {c.get('ejemplo', '-')} |"
        )

    with open(GRAMATICA_MD_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")


def exportar_anki_csv(historial: Dict[str, Any]) -> int:
    filas: List[List[str]] = []

    for e in historial.get("errores_fosiles_acumulados", []):
        frente = (
            f"[Corrección PT-BR - {e.get('tipo', 'error')}]<br>"
            f"Intención en español: <b>{e.get('esp', '')}</b><br>"
            f"Evitar: <i>{e.get('ptbr_erroneo', '')}</i>"
        )
        reverso = (
            f"<b>{e.get('ptbr_correcto', '')}</b><br><br>"
            f"Ejemplo: <i>{e.get('ejemplo_contexto', '')}</i>"
        )
        filas.append([frente, reverso, "ptbr_error_fosil"])

    for v in historial.get("vocabulario_tecnico_acumulado", []):
        frente = f"[Vocabulario Técnico PT-BR]<br>¿Cómo se dice y usa en Brasil: <b>{v.get('esp', '')}</b>?"
        reverso = f"<b>{v.get('ptbr', '')}</b><br>Nota: {v.get('nota', '')}"
        filas.append([frente, reverso, "ptbr_vocabulario_tecnico"])

    for c in historial.get("conjugaciones_clave_acumuladas", []):
        frente = (
            f"[Conjugación PT-BR]<br>"
            f"Verbo: <b>{c.get('verbo', '')}</b><br>"
            f"Tiempo: {c.get('tiempo', '')} | Persona: <b>{c.get('persona', '')}</b>"
        )
        reverso = (
            f"<b>{c.get('forma', '')}</b><br><br>"
            f"Ejemplo: <i>{c.get('ejemplo', '')}</i>"
        )
        filas.append([frente, reverso, "ptbr_conjugacion"])

    for p in PARES_MINIMOS_BASE:
        frente = f"[{p['categoria']}]<br>Trampa desde español: <b>{p['esp_trampa']}</b>"
        reverso = f"<b>{p['ptbr']}</b><br>{p['explicacion']}<br><i>Ex.: {p['ejemplo']}</i>"
        filas.append([frente, reverso, "ptbr_base_critica"])

    with open(ANKI_CSV_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerows(filas)

    return len(filas)


def generar_guia_fonetica() -> None:
    lineas = [
        "# Guía de Entrenamiento Fonético y Pares Críticos (ES -> PT-BR)",
        "Repasa estos contrastes en voz alta antes de llamadas con clientes o viajes a Brasil:",
        ""
    ]
    for idx, item in enumerate(PARES_MINIMOS_BASE, 1):
        lineas.extend([
            f"### {idx}. {item['categoria']}: `{item['ptbr']}`",
            f"- **Trampa del español:** {item['esp_trampa']}",
            f"- **Clave técnica:** {item['explicacion']}",
            f"- **Frase de práctica:** *\"{item['ejemplo']}\"*",
            ""
        ])
    with open(FONETICA_MD_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Asistente Antigravity para el Skill Socrático de PT-BR")
    parser.add_argument("--estado", type=str, help="Ruta a archivo JSON con el bloque 'guardar estado'")
    parser.add_argument("--pegar", action="store_true", help="Leer JSON directamente desde entrada estándar")
    parser.add_argument("--reporte", action="store_true", help="Regenerar reportes desde historial existente")
    args = parser.parse_args()

    if args.estado:
        with open(args.estado, "r", encoding="utf-8") as f:
            nuevo = json.load(f)
        historial = integrar_estado(nuevo)
    elif args.pegar:
        print("Pega el bloque JSON de 'guardar estado' y presiona Enter -> Ctrl+Z -> Enter (Windows) o Ctrl+D (Linux/Mac):")
        raw = sys.stdin.read().strip()
        if raw.startswith("```"):
            raw = "\n".join(raw.splitlines()[1:-1])
        nuevo = json.loads(raw)
        historial = integrar_estado(nuevo)
    else:
        historial = cargar_historial()
        if not HISTORIAL_PATH.exists():
            guardar_historial(historial)

    generar_reporte_md(historial)
    generar_gramatica_referencia_md(historial)
    total_cards = exportar_anki_csv(historial)
    generar_guia_fonetica()

    print(f"[OK] Historial actualizado: {HISTORIAL_PATH.name}")
    print(f"[OK] Reporte Markdown generado: {REPORTE_MD_PATH.name}")
    print(f"[OK] Manual de Gramática generado: {GRAMATICA_MD_PATH.name}")
    print(f"[OK] Tarjetas Anki exportadas ({total_cards} tarjetas): {ANKI_CSV_PATH.name}")
    print(f"[OK] Guía fonética lista: {FONETICA_MD_PATH.name}")


if __name__ == "__main__":
    main()
