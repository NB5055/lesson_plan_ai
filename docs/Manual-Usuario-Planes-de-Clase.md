# Manual de Usuario — Planes de Clase con IA

**Generador de planes de clase alineados al MINERD, con Inteligencia Artificial (Odoo 19)**

Versión 1.0 · Indexa

---

## 1. ¿Qué hace este módulo?

Este módulo **redacta planes de clase por usted**, usando Inteligencia Artificial.
Usted escribe lo básico (materia, grado, tema) y la IA genera el plan completo, alineado al
currículo del **MINERD** (Rep. Dominicana): competencias, indicadores de logro, actividades de
inicio/desarrollo/cierre, recursos y evaluación.

Permite dos tipos de plan:

- **Por sesión:** una clase. La IA genera todas sus secciones.
- **Unidad / Proyecto (ABP):** un proyecto por fases (Aprendizaje Basado en Proyectos).

Al final, puede **imprimir el plan en PDF** con el formato oficial.

> Necesita una **clave de IA (API Key)** de Claude, Gemini o GPT para que la generación funcione. Se configura una sola vez (ver paso 2).

---

## 2. Configuración inicial (una sola vez)

Antes de generar planes, un administrador debe configurar la IA.
Vaya a **Configuración → Ajustes (IA)**.

![Pantalla de configuración](img/05-configuracion.png)

1. **Proveedor activo:** elija qué IA usar — **Claude (Anthropic)**, **Gemini (Google)** o **GPT (OpenAI)**.
2. **API Key:** pegue la clave del proveedor elegido. Cada bloque indica dónde obtenerla
   (ej. Claude: `console.anthropic.com/settings/keys`; Gemini tiene un nivel gratuito).
3. **Modelo:** ya viene uno por defecto (ej. `claude-sonnet-4-6`); déjelo así salvo indicación.
4. **Institución:** escriba el **Distrito Educativo** y el **Nombre del centro educativo**;
   estos datos aparecen en el encabezado del PDF.
5. Pulse **Save** (Guardar).

> **Instrucciones globales** (opcional): un texto que se añade a *todas* las generaciones (ej. una guía de estilo o un enfoque pedagógico que siempre debe seguir la IA).

---

## 3. Crear un plan de clase

Vaya a **Planes de Clase → Planes** y pulse **New** (Nuevo). Complete el formulario:

![Formulario del plan de clase](img/02-plan-formulario.png)

- **Título:** el tema de la clase (ej. *Las fracciones en la vida cotidiana*).
- **Tipo de plan:** *Por sesión* o *Unidad / Proyecto (ABP)*.
- **Materia, Nivel, Grado, Ciclo, Sección:** datos del grupo.
- **Profesor** y **Duración por clase (min)**.
- **Tema a desarrollar:** describa en una o dos frases qué se va a enseñar. *Esto es lo que más
  guía a la IA*, así que sea claro.
- **Contenidos curriculares** (pestaña): puede escribir los contenidos conceptuales,
  procedimentales y actitudinales, o dejar que la IA los proponga.

Guarde el plan.

---

## 4. Generar el plan con IA

En la barra superior del plan, pulse **“Generar con IA”**. Se abre un asistente:

![Asistente Generar con IA](img/04-wizard-generar.png)

1. **Secciones a generar:** marque las partes que quiere que la IA escriba (vienen casi todas
   preseleccionadas): Competencias, Indicadores de Logro, Actividades de Inicio/Desarrollo/Cierre,
   Recursos, Evaluación, etc.
2. **Instrucciones adicionales** (opcional): indicaciones específicas para *esta* generación
   (ej. *“adaptar para estudiantes con dislexia”* o *“enfocar en el respeto a los símbolos patrios”*).
3. **Sobrescribir contenido existente:** si lo deja marcado, vuelve a generar todo; si lo desmarca,
   solo completa las secciones que estén vacías.
4. Pulse **Generar**.

En unos segundos, el plan pasa al estado **Generado** y se llenan las secciones.

---

## 5. Revisar el contenido generado

Abra la pestaña **“Secciones del plan”** para ver lo que generó la IA. Cada sección tiene su
contenido; puede **editarlo a mano** si quiere ajustar algo.

![Secciones generadas](img/03-secciones.png)

La columna **“Incluir en el reporte”** controla qué secciones saldrán en el PDF.

> La IA es un asistente: **siempre revise y ajuste** el contenido antes de usarlo en el aula.

---

## 6. (Opcional) Distribuir en sesiones

Si su plan abarca varias clases, en la pestaña **Calendario** indique la **fecha de inicio**, la
**cantidad de semanas** y marque los **días de la semana**. El sistema calcula la *Cantidad de
clases*. Luego pulse **“Distribuir en sesiones”** para que la IA arme cada clase individual
(con sus momentos de inicio, desarrollo y cierre).

---

## 7. Imprimir el PDF

Cuando el plan esté listo, pulse **“Imprimir PDF”**. Se genera el documento con el formato oficial
(encabezado con el centro y distrito, tema, competencias, actividades y, si hay, las sesiones).

![Reporte PDF del plan](img/06-reporte-pdf.png)

Si distribuyó el plan en varias clases, el botón **“Imprimir planes de clase”** genera el PDF de
cada sesión por separado.

---

## 8. Lista de planes y estados

En **Planes de Clase → Planes** ve todos sus planes. La columna de estado indica en qué punto está:

![Lista de planes](img/01-planes-lista.png)

| Estado | Significado |
|---|---|
| **Borrador** | Recién creado, aún sin generar. |
| **Generado** | La IA ya redactó el contenido. |
| **Validado** | Revisado y aprobado por el docente (use el botón **Validar**). |

> Por defecto la lista muestra **“Mis planes”**. Para ver los de todos, quite ese filtro en la barra de búsqueda.

---

## 9. Plan tipo Unidad / Proyecto (ABP)

Si elige **Unidad / Proyecto (ABP)**, el plan trabaja por **fases** (exploración, diseño,
desarrollo, presentación). Aparecen pestañas adicionales (*Elementos de la Unidad*, *Fases del ABP*)
donde define el producto final y la pregunta desafiante. El botón **“Generar Unidad con IA”** crea
el contenido de cada fase (actividades, integración STEAM, roles del docente y del estudiante,
recursos y evaluación).

---

## 10. Catálogos (administración)

En **Configuración** puede ajustar los catálogos que usan los planes:

- **Materias** y **Niveles** — las asignaturas y niveles educativos.
- **Secciones** — las partes que la IA puede generar (y la instrucción que recibe para cada una).
- **Modalidades** y **Menciones** — Académica, Artes, Técnico-Profesional y sus especialidades.
- **Metodologías** — Clase tradicional, ABP, Indagación, STEAM, etc.

> Estos catálogos ya vienen cargados con el currículo MINERD; normalmente no hace falta cambiarlos.

---

*Fin del Manual de Usuario — Planes de Clase con IA.*
