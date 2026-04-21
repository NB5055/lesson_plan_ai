# Planes de Clase con IA (`lesson_plan_ai`)

Módulo de Odoo 19 para generar planes de clase completos con IA, alineados al currículo del MINERD (República Dominicana).

## Funcionalidades

- **Dos modos de plan**: por sesión (clase puntual o mini-serie) o Unidad / Proyecto (ABP).
- **Generación con IA** (Claude / Gemini / GPT, seleccionable en Ajustes).
- **Distribución automática por sesiones** según fecha de inicio, cantidad de semanas y días.
- **Formato MINERD-ABP oficial** en PDF (A4 horizontal) con tablas de Elementos de la Unidad y Fases del ABP.
- **Plan de clase individual por sesión**: objetivo + tabla 3×2 (momento × docente/estudiante).
- **Plantillas reutilizables** por profesor.
- **Catálogos configurables**: modalidades (Académica, Artes, Técnico-Profesional), menciones, metodologías (ABP, ABPr, STEAM…), materias, niveles, secciones.

## Requisitos

- Odoo 19.0
- Python: `anthropic`, `google-genai` y/o `openai` (según proveedor elegido)
- `wkhtmltopdf 0.12.6` para los reportes PDF

## Instalación

1. Clonar en `custom_addons/19/`.
2. Reiniciar Odoo con `-u lesson_plan_ai` para instalar o actualizar.
3. Ajustes → Planes de Clase con IA: configurar proveedor y API key.

## Seguridad

Tres grupos: Profesor (sus propios planes), Coordinador (todos los planes), Administrador (catálogos + API).

## Licencia

LGPL-3
