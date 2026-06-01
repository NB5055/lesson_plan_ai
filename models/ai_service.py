import json
import logging

from odoo import _, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """Eres un asistente pedagógico experto en el diseño curricular del \
Ministerio de Educación de la República Dominicana (MINERD). Tu tarea es elaborar \
planes de clase completos, coherentes con el enfoque por competencias del currículo \
dominicano vigente.

Principios que debes seguir:
- Alineación con las Competencias Fundamentales del MINERD: Ética y Ciudadana, \
Comunicativa, Pensamiento Lógico-Creativo-Crítico, Resolución de Problemas, \
Científica y Tecnológica, Ambiental y de la Salud, Desarrollo Personal y Espiritual.
- Estructura de clase en tres momentos: Inicio, Desarrollo y Cierre.
- Redacción clara, profesional y lista para ser usada en un aula real.
- Uso de verbos en infinitivo para objetivos y en tercera persona para indicadores \
de logro.
- Contextualización al entorno dominicano cuando sea pertinente.
- Adecuación al nivel y grado indicados por el profesor.

Formato de salida OBLIGATORIO:
Devuelve ÚNICAMENTE un objeto JSON válido, sin texto adicional, sin markdown, sin \
comentarios. La estructura debe ser:

{
  "sections": [
    {"code": "<código de sección>", "content_html": "<contenido en HTML simple: \
<p>, <ul>, <li>, <strong>, <em>, <h4>>"}
  ]
}

Reglas del HTML:
- Usa únicamente las etiquetas listadas arriba.
- PROHIBIDO incluir atributos HTML (nada de class, style, href, id, etc.).
- PROHIBIDO el carácter " (comilla doble) dentro del contenido. Si necesitas \
comillas, usa comillas angulares españolas «...» o apóstrofes 'texto'.
- Estructura listas con <ul><li>...</li></ul>.
- Usa <h4> solo para subtítulos internos cuando aporte claridad.
- No repitas el nombre de la sección dentro del contenido.
- Escapa correctamente cualquier carácter especial para producir un JSON válido.
"""


class AIService(models.AbstractModel):
    _name = "lesson.plan.ai.service"
    _description = "Servicio multi-proveedor de generación con IA"

    def _icp(self):
        return self.env["ir.config_parameter"].sudo()

    def _get_provider(self):
        return self._icp().get_param("lesson_plan_ai.provider") or "anthropic"

    def _get_max_tokens(self):
        try:
            return int(self._icp().get_param("lesson_plan_ai.max_tokens") or 16384)
        except (TypeError, ValueError):
            return 16384

    def _get_credentials(self, provider):
        icp = self._icp()
        if provider == "anthropic":
            return (
                icp.get_param("lesson_plan_ai.anthropic_api_key"),
                icp.get_param("lesson_plan_ai.anthropic_model") or "claude-sonnet-4-6",
            )
        if provider == "google":
            return (
                icp.get_param("lesson_plan_ai.google_api_key"),
                icp.get_param("lesson_plan_ai.google_model") or "gemini-2.5-flash",
            )
        if provider == "openai":
            return (
                icp.get_param("lesson_plan_ai.openai_api_key"),
                icp.get_param("lesson_plan_ai.openai_model") or "gpt-4o-mini",
            )
        raise UserError(_("Proveedor de IA no soportado: %s") % provider)

    def _build_user_message(self, plan, sections, extra_instructions=None):
        icp = self._icp()
        institution = icp.get_param("lesson_plan_ai.institution_name") or ""
        global_instructions = icp.get_param("lesson_plan_ai.global_instructions") or ""

        lines = []
        if institution:
            lines.append(f"Institución: {institution}")
        lines.extend([
            f"Título del plan: {plan.name}",
            f"Materia: {plan.subject_id.name}",
            f"Nivel: {plan.level_id.name}",
        ])
        if plan.grade:
            lines.append(f"Grado: {plan.grade}")
        lines.append(f"Duración total: {plan.duration} minutos")
        if plan.topic:
            lines.append(f"Tema / contenido a desarrollar:\n{plan.topic}")
        content_block = self._format_curricular_contents(plan)
        if content_block:
            lines.append(content_block)
        if global_instructions:
            lines.append(f"\nLineamientos institucionales:\n{global_instructions}")
        if extra_instructions:
            lines.append(f"\nInstrucciones adicionales del profesor:\n{extra_instructions}")

        lines.append("\nGenera ÚNICAMENTE las siguientes secciones, en este orden:")
        for section in sections:
            lines.append(f"- [{section.code}] {section.name}: {section.prompt_hint}")
        lines.append(
            "\nRecuerda: responde con un único objeto JSON según el formato indicado."
        )
        return "\n".join(lines)

    def generate_sections(self, plan, sections, extra_instructions=None):
        if not sections:
            raise UserError(_("Debes seleccionar al menos una sección a generar."))

        provider = self._get_provider()
        api_key, model = self._get_credentials(provider)
        if not api_key:
            raise UserError(
                _("Configura la API Key del proveedor '%s' en Ajustes → Planes de Clase con IA.")
                % provider
            )
        user_message = self._build_user_message(plan, sections, extra_instructions)
        max_tokens = self._get_max_tokens()

        if provider == "anthropic":
            raw, usage_info = self._call_anthropic(api_key, model, user_message, max_tokens)
        elif provider == "google":
            raw, usage_info = self._call_google(api_key, model, user_message, max_tokens)
        elif provider == "openai":
            raw, usage_info = self._call_openai(api_key, model, user_message, max_tokens)
        else:
            raise UserError(_("Proveedor no soportado: %s") % provider)

        try:
            data = self._parse_json(raw)
        except UserError:
            _logger.warning("Respuesta cruda de la IA:\n%s", raw)
            raise
        if not isinstance(data, dict) or "sections" not in data:
            raise UserError(
                _("La IA devolvió una respuesta con formato inesperado:\n%s") % raw[:500]
            )

        valid_codes = {s.code for s in sections}
        result = []
        for item in data["sections"]:
            if not isinstance(item, dict):
                continue
            code = item.get("code")
            content = item.get("content_html") or ""
            if code in valid_codes and content:
                result.append({"code": code, "content_html": content})

        return result, f"provider={provider} model={model} {usage_info}"

    def _call_anthropic(self, api_key, model, user_message, max_tokens):
        try:
            import anthropic
        except ImportError as exc:
            raise UserError(
                _("Falta el paquete 'anthropic'. Instálalo con: pip install anthropic")
            ) from exc
        client = anthropic.Anthropic(api_key=api_key)
        try:
            response = client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=[
                    {
                        "type": "text",
                        "text": SYSTEM_PROMPT,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[{"role": "user", "content": user_message}],
            )
        except Exception as exc:
            _logger.exception("Claude error")
            raise UserError(_("Error al contactar Claude: %s") % exc) from exc

        raw = "".join(
            b.text for b in response.content if getattr(b, "type", None) == "text"
        ).strip()
        if getattr(response, "stop_reason", None) == "max_tokens":
            raise UserError(self._truncation_message("Claude"))
        u = getattr(response, "usage", None)
        usage = (
            f"input={getattr(u, 'input_tokens', '?')} "
            f"output={getattr(u, 'output_tokens', '?')}"
        ) if u else ""
        return raw, usage

    def _call_google(self, api_key, model, user_message, max_tokens):
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise UserError(
                _("Falta el paquete 'google-genai'. Instálalo con: pip install google-genai")
            ) from exc
        client = genai.Client(api_key=api_key)
        try:
            response = client.models.generate_content(
                model=model,
                contents=user_message,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    max_output_tokens=max_tokens,
                    response_mime_type="application/json",
                ),
            )
        except Exception as exc:
            _logger.exception("Gemini error")
            raise UserError(_("Error al contactar Gemini: %s") % exc) from exc

        raw = (response.text or "").strip()
        candidates = getattr(response, "candidates", None) or []
        if candidates:
            finish = getattr(candidates[0], "finish_reason", None)
            finish_name = getattr(finish, "name", str(finish) if finish else "")
            if finish_name == "MAX_TOKENS":
                raise UserError(self._truncation_message("Gemini"))
        u = getattr(response, "usage_metadata", None)
        usage = (
            f"input={getattr(u, 'prompt_token_count', '?')} "
            f"output={getattr(u, 'candidates_token_count', '?')}"
        ) if u else ""
        return raw, usage

    def _call_openai(self, api_key, model, user_message, max_tokens):
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise UserError(
                _("Falta el paquete 'openai'. Instálalo con: pip install openai")
            ) from exc
        client = OpenAI(api_key=api_key)
        try:
            response = client.chat.completions.create(
                model=model,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                response_format={"type": "json_object"},
            )
        except Exception as exc:
            _logger.exception("OpenAI error")
            raise UserError(_("Error al contactar OpenAI: %s") % exc) from exc

        choice = response.choices[0]
        raw = (choice.message.content or "").strip()
        if getattr(choice, "finish_reason", None) == "length":
            raise UserError(self._truncation_message("OpenAI"))
        u = getattr(response, "usage", None)
        usage = (
            f"input={getattr(u, 'prompt_tokens', '?')} "
            f"output={getattr(u, 'completion_tokens', '?')}"
        ) if u else ""
        return raw, usage

    # ---------- distribución por sesiones ----------

    def _build_session_system_prompt(self):
        return (
            "Eres un asistente pedagógico experto en el currículo del MINERD "
            "(República Dominicana). Tu tarea es distribuir un tema en N sesiones "
            "de clase, siguiendo el formato oficial del Esquema de Planificación "
            "Diaria/Semanal del MINERD. Cada sesión tiene:\n"
            "- Tres momentos: Inicio, Desarrollo, Cierre (con actividades de docente "
            "y estudiante en paralelo).\n"
            "- Competencias fundamentales y específica trabajadas.\n"
            "- Intención pedagógica clara.\n"
            "- Estrategia de enseñanza y aprendizaje.\n"
            "- Indicadores de logros a evaluar de la Secuencia Didáctica.\n"
            "- Recursos didácticos y tecnológicos.\n"
            "- Instrumento de evaluación (rúbrica, lista de cotejo, escala, etc.).\n\n"
            "Reglas pedagógicas:\n"
            "- Cada sesión debe construir sobre la anterior (progresión lógica).\n"
            "- Respeta la duración indicada por sesión.\n"
            "- Inicio: motivación, exploración de saberes previos, conexión con la "
            "sesión anterior.\n"
            "- Desarrollo: construcción del aprendizaje; el docente media y el "
            "estudiante es protagonista activo.\n"
            "- Cierre: síntesis, evaluación y conexión con la próxima sesión.\n"
            "- Verbos en tercera persona, complementarios entre docente y estudiante.\n"
            "- Indicadores: redactados como conducta observable (3ra persona: "
            "'Identifica...', 'Explica...', 'Aplica...').\n"
            "- Recursos: lista breve, concreta y disponible (textos, materiales, "
            "TIC, manipulativos).\n"
            "- Instrumento de evaluación: nombra el tipo (lista de cotejo, rúbrica, "
            "escala estimativa, registro anecdótico) y los criterios principales.\n"
            "- Estrategia: nombre breve (ej. 'Aprendizaje cooperativo', "
            "'Indagación guiada', 'Resolución de problemas').\n"
            "- Contextualiza al entorno dominicano cuando sea pertinente.\n\n"
            "Formato de salida OBLIGATORIO (JSON, sin markdown, sin texto adicional):\n"
            "{\n"
            '  "sessions": [\n'
            '    {\n'
            '      "sequence": 1,\n'
            '      "title": "...",\n'
            '      "objective": "...",\n'
            '      "fundamental_competences": "...",\n'
            '      "specific_competence": "...",\n'
            '      "pedagogical_intent": "...",\n'
            '      "strategy": "...",\n'
            '      "inicio_teacher_html": "...",\n'
            '      "inicio_student_html": "...",\n'
            '      "desarrollo_teacher_html": "...",\n'
            '      "desarrollo_student_html": "...",\n'
            '      "cierre_teacher_html": "...",\n'
            '      "cierre_student_html": "...",\n'
            '      "indicators_html": "...",\n'
            '      "resources_html": "...",\n'
            '      "evaluation_html": "..."\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            "Notas sobre los campos:\n"
            "- fundamental_competences, specific_competence, pedagogical_intent: "
            "texto plano (no HTML), corto (1-3 líneas).\n"
            "- strategy: una sola línea con el nombre de la estrategia.\n"
            "- indicators_html, resources_html, evaluation_html: HTML simple con "
            "<ul><li>...</li></ul> de 2-4 ítems máximo.\n\n"
            "Reglas del HTML en los campos *_html:\n"
            "- Usa únicamente <p>, <ul>, <li>, <strong>, <em>.\n"
            "- PROHIBIDO usar atributos HTML (nada de class, style, href, id).\n"
            "- PROHIBIDO el carácter \" dentro del contenido; usa «...» o '...'.\n"
            "- Sin repetir el nombre del momento ni del rol dentro del HTML.\n"
        )

    def _build_session_user_message(self, plan):
        icp = self._icp()
        institution = icp.get_param("lesson_plan_ai.institution_name") or ""
        global_instructions = icp.get_param("lesson_plan_ai.global_instructions") or ""

        sorted_sessions = plan.session_ids.sorted("sequence")
        is_unit = plan.plan_type == "unit" and bool(plan.phase_ids)

        lines = []
        if institution:
            lines.append(f"Institución: {institution}")
        lines.append(f"Título del plan: {plan.name}")
        if plan.subject_id:
            lines.append(f"Materia: {plan.subject_id.name}")
        elif plan.subject_ids:
            lines.append(f"Asignatura(s): {', '.join(plan.subject_ids.mapped('name'))}")
        if plan.level_id:
            lines.append(f"Nivel: {plan.level_id.name}")
        if plan.grade:
            lines.append(f"Grado: {plan.grade}")
        lines.append(f"Duración por sesión: {plan.duration} minutos")
        if plan.topic:
            lines.append(f"Tema a desarrollar:\n{plan.topic}")
        content_block = self._format_curricular_contents(plan)
        if content_block:
            lines.append(content_block)
        if global_instructions:
            lines.append(f"\nLineamientos institucionales:\n{global_instructions}")

        if is_unit:
            lines.append(
                "\n== CONTEXTO POR FASE ABP ==\n"
                "Las sesiones están agrupadas por fase. El contenido didáctico de cada "
                "sesión DEBE derivarse de las actividades planificadas en su fase."
            )
            for ph in plan.phase_ids.sorted("sequence"):
                phase_sessions = sorted_sessions.filtered(lambda s, _ph=ph: s.phase_id == _ph)
                lines.append(f"\n--- FASE {ph.sequence}: {ph.name} ({ph.duration_text or ''}) ---")
                if ph.activities_html:
                    lines.append(f"Actividades de la fase:\n{ph.activities_html}")
                if ph.teacher_role_html:
                    lines.append(f"Rol del docente (fase):\n{ph.teacher_role_html}")
                if ph.student_role_html:
                    lines.append(f"Rol del estudiante (fase):\n{ph.student_role_html}")
                if ph.resources_html:
                    lines.append(f"Recursos: {ph.resources_html}")
                if ph.evaluation_methods_html:
                    lines.append(f"Evaluación: {ph.evaluation_methods_html}")
                if phase_sessions:
                    assigned = ", ".join(
                        f"seq={s.sequence} ({s.date.isoformat()})" for s in phase_sessions
                    )
                    lines.append(f"Sesiones asignadas a esta fase: {assigned}")
            lines.append(
                "\nInstrucción clave: distribuye las actividades de cada fase entre las "
                "sesiones asignadas a ella, respetando el orden. Cada sesión individual "
                "debe producir su propio Inicio, Desarrollo y Cierre coherente con su "
                "posición en la fase (principio = exploración/motivación, medio = "
                "construcción, final = síntesis/transición a la próxima fase)."
            )
        else:
            general_context = []
            for line in plan.section_line_ids.sorted("sequence").filtered("is_included"):
                if line.content_html:
                    general_context.append(f"[{line.section_id.name}]\n{line.content_html}")
            if general_context:
                lines.append(
                    "\nContexto del plan general (úsalo como referencia):\n"
                    + "\n\n".join(general_context)
                )

        lines.append(
            f"\nGenera el contenido de las siguientes {len(sorted_sessions)} sesiones "
            f"(respeta el `sequence` indicado):"
        )
        for s in sorted_sessions:
            entry = f"  Sesión {s.sequence}: {s.date.isoformat()}"
            if is_unit and s.phase_id:
                entry += f"  [Fase {s.phase_id.sequence}: {s.phase_id.name}]"
            lines.append(entry)

        lines.append(
            "\nRecuerda: devuelve un único JSON con una lista 'sessions' de exactamente "
            f"{len(sorted_sessions)} elementos. Cada sesión debe incluir TODOS los campos: "
            "sequence, title, objective, fundamental_competences, specific_competence, "
            "pedagogical_intent, strategy, inicio_teacher_html, inicio_student_html, "
            "desarrollo_teacher_html, desarrollo_student_html, cierre_teacher_html, "
            "cierre_student_html, indicators_html, resources_html, evaluation_html."
        )
        return "\n".join(lines)

    def generate_session_breakdown(self, plan):
        if not plan.session_ids:
            raise UserError(_("El plan no tiene sesiones. Define el calendario primero."))

        provider = self._get_provider()
        api_key, model = self._get_credentials(provider)
        if not api_key:
            raise UserError(
                _("Configura la API Key del proveedor '%s' en Ajustes → Planes de Clase con IA.")
                % provider
            )
        system_prompt = self._build_session_system_prompt()
        user_message = self._build_session_user_message(plan)
        max_tokens = max(self._get_max_tokens(), 16384)

        if provider == "anthropic":
            raw, usage_info = self._call_anthropic_raw(api_key, model, system_prompt, user_message, max_tokens)
        elif provider == "google":
            raw, usage_info = self._call_google_raw(api_key, model, system_prompt, user_message, max_tokens)
        elif provider == "openai":
            raw, usage_info = self._call_openai_raw(api_key, model, system_prompt, user_message, max_tokens)
        else:
            raise UserError(_("Proveedor no soportado: %s") % provider)

        try:
            data = self._parse_json(raw)
        except UserError:
            _logger.warning("Respuesta cruda de la IA (sesiones):\n%s", raw)
            raise

        if not isinstance(data, dict) or "sessions" not in data:
            raise UserError(_("La IA devolvió un formato inesperado:\n%s") % raw[:500])

        result = []
        for item in data["sessions"]:
            if not isinstance(item, dict):
                continue
            try:
                seq = int(item.get("sequence"))
            except (TypeError, ValueError):
                continue
            result.append({
                "sequence": seq,
                "title": item.get("title") or "",
                "objective": item.get("objective") or "",
                "fundamental_competences": item.get("fundamental_competences") or "",
                "specific_competence": item.get("specific_competence") or "",
                "pedagogical_intent": item.get("pedagogical_intent") or "",
                "strategy": item.get("strategy") or "",
                "inicio_teacher_html": item.get("inicio_teacher_html") or "",
                "inicio_student_html": item.get("inicio_student_html") or "",
                "desarrollo_teacher_html": item.get("desarrollo_teacher_html") or "",
                "desarrollo_student_html": item.get("desarrollo_student_html") or "",
                "cierre_teacher_html": item.get("cierre_teacher_html") or "",
                "cierre_student_html": item.get("cierre_student_html") or "",
                "indicators_html": item.get("indicators_html") or "",
                "resources_html": item.get("resources_html") or "",
                "evaluation_html": item.get("evaluation_html") or "",
            })
        return result, f"provider={provider} model={model} {usage_info} sessions={len(result)}"

    def _call_anthropic_raw(self, api_key, model, system_prompt, user_message, max_tokens):
        try:
            import anthropic
        except ImportError as exc:
            raise UserError(_("Falta el paquete 'anthropic'.")) from exc
        client = anthropic.Anthropic(api_key=api_key)
        try:
            response = client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=[{"type": "text", "text": system_prompt}],
                messages=[{"role": "user", "content": user_message}],
            )
        except Exception as exc:
            raise UserError(_("Error al contactar Claude: %s") % exc) from exc
        raw = "".join(b.text for b in response.content if getattr(b, "type", None) == "text").strip()
        if getattr(response, "stop_reason", None) == "max_tokens":
            raise UserError(self._truncation_message("Claude"))
        u = getattr(response, "usage", None)
        usage = f"input={getattr(u, 'input_tokens', '?')} output={getattr(u, 'output_tokens', '?')}" if u else ""
        return raw, usage

    def _call_google_raw(self, api_key, model, system_prompt, user_message, max_tokens):
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise UserError(_("Falta el paquete 'google-genai'.")) from exc
        client = genai.Client(api_key=api_key)
        try:
            response = client.models.generate_content(
                model=model,
                contents=user_message,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    max_output_tokens=max_tokens,
                    response_mime_type="application/json",
                ),
            )
        except Exception as exc:
            raise UserError(_("Error al contactar Gemini: %s") % exc) from exc
        raw = (response.text or "").strip()
        candidates = getattr(response, "candidates", None) or []
        if candidates:
            finish = getattr(candidates[0], "finish_reason", None)
            finish_name = getattr(finish, "name", str(finish) if finish else "")
            if finish_name == "MAX_TOKENS":
                raise UserError(self._truncation_message("Gemini"))
        u = getattr(response, "usage_metadata", None)
        usage = f"input={getattr(u, 'prompt_token_count', '?')} output={getattr(u, 'candidates_token_count', '?')}" if u else ""
        return raw, usage

    def _call_openai_raw(self, api_key, model, system_prompt, user_message, max_tokens):
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise UserError(_("Falta el paquete 'openai'.")) from exc
        client = OpenAI(api_key=api_key)
        try:
            response = client.chat.completions.create(
                model=model,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                response_format={"type": "json_object"},
            )
        except Exception as exc:
            raise UserError(_("Error al contactar OpenAI: %s") % exc) from exc
        choice = response.choices[0]
        raw = (choice.message.content or "").strip()
        if getattr(choice, "finish_reason", None) == "length":
            raise UserError(self._truncation_message("OpenAI"))
        u = getattr(response, "usage", None)
        usage = f"input={getattr(u, 'prompt_tokens', '?')} output={getattr(u, 'completion_tokens', '?')}" if u else ""
        return raw, usage

    def _truncation_message(self, provider):
        return _(
            "La respuesta de %s se truncó por alcanzar el límite de tokens. "
            "Aumenta 'Máx. tokens por generación' en Ajustes → Planes de Clase con IA "
            "(prueba 16384 o más), o genera menos secciones por vez."
        ) % provider

    # ---------- Unidad ABP ----------

    def _build_unit_system_prompt(self):
        return (
            "Eres un asistente pedagógico experto en el diseño curricular del MINERD "
            "(República Dominicana), con especialización en Modalidad en Artes y "
            "Técnico-Profesional, bajo el enfoque de Aprendizaje Basado en Proyectos "
            "(ABP/ABPr).\n\n"
            "Tu tarea es completar las fases de una Unidad siguiendo el esquema oficial "
            "de planificación MINERD (tabla de fases del ABP).\n\n"
            "Reglas pedagógicas:\n"
            "- Las 4 fases estándar del ABP son: 1) Exploración e Investigación, "
            "2) Diseño y Planificación, 3) Desarrollo y Construcción, 4) Presentación "
            "y Evaluación. Cada fase debe tener coherencia interna y conectar con la "
            "siguiente.\n"
            "- Las actividades deben organizarse por Clase (Clase 1, Clase 2...) dentro "
            "de cada fase, con Actividad 1, Actividad 2, etc.\n"
            "- El Rol del docente y el Rol del estudiante se describen a nivel de fase "
            "(no por clase) con verbos en tercera persona y complementarios entre sí.\n"
            "- La Integración STEAM describe cómo Ciencia, Tecnología, Ingeniería, "
            "Artes y Matemática se cruzan en cada fase (no todas las fases requieren "
            "todas las áreas).\n"
            "- Las técnicas e instrumentos de evaluación por fase deben corresponder al "
            "tipo de producto de esa fase (lista de cotejo, rúbrica, escala estimativa, "
            "portafolio, cuestionario diagnóstico...).\n"
            "- Contextualiza al entorno dominicano cuando sea pertinente.\n\n"
            "Formato de salida OBLIGATORIO (JSON, sin markdown, sin texto adicional):\n"
            "{\n"
            '  "phases": [\n'
            "    {\n"
            '      "sequence": 10,\n'
            '      "name": "1. Exploración e Investigación",\n'
            '      "duration_text": "1 semana",\n'
            '      "specific_competencies": "...",\n'
            '      "activities_html": "...",\n'
            '      "steam_integration_html": "...",\n'
            '      "teacher_role_html": "...",\n'
            '      "student_role_html": "...",\n'
            '      "resources_html": "...",\n'
            '      "evaluation_methods_html": "..."\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            "Reglas CRÍTICAS de densidad (el PDF es A4 horizontal con 9 columnas; "
            "cada celda tiene ~30mm de ancho):\n"
            "- Sé TELEGRÁFICO. El estilo debe ser el de una tabla burocrática breve, "
            "no un ensayo.\n"
            "- Límite ESTRICTO por celda: máximo 60 palabras (excepto activities_html "
            "que admite hasta 120 porque resume varias clases).\n"
            "- Frases cortas, en presente. Nada de introducciones, conectores largos, "
            "adjetivos decorativos ni justificaciones pedagógicas.\n"
            "- Escribe HECHOS concretos: qué se hace, quién lo hace, con qué.\n"
            "- Usa únicamente <p>, <ul>, <li>, <strong>, <em>.\n"
            "- PROHIBIDO atributos HTML (class, style, href, id).\n"
            "- PROHIBIDO el carácter \" dentro del contenido; usa «...» o '...'.\n"
            "- PROHIBIDO listas <ul> excepto en activities_html (ver más abajo). "
            "En el resto de campos usa 1-2 párrafos cortos.\n\n"
            "Formato específico por campo:\n"
            "- activities_html: UNA línea por clase con <p><strong>Clase N.</strong> "
            "Actividad 1: … Actividad 2: …</p>. Nunca más de 3 actividades por clase. "
            "Nunca <ul>/<li> aquí.\n"
            "- steam_integration_html: 1 párrafo de 2-3 oraciones nombrando las áreas "
            "STEAM involucradas y el cruce concreto (ej: «Integra Tecnología al usar "
            "software de edición; Artes y Matemática en la proporción de maquetas»).\n"
            "- teacher_role_html: 1 párrafo de 2-3 oraciones. Verbos en tercera persona. "
            "Sin listas. Ej: «El docente facilita el diálogo, modela el proceso y "
            "retroalimenta por equipos.»\n"
            "- student_role_html: 1 párrafo de 2-3 oraciones, igual formato.\n"
            "- resources_html: enumeración separada por comas en un <p>: «Pizarra, "
            "marcadores, hojas, computadora.» Sin listas.\n"
            "- evaluation_methods_html: 1-2 frases nombrando técnica + instrumento: "
            "«Observación con lista de cotejo; rúbrica de desempeño.»\n"
            "- specific_competencies: 1-2 competencias breves separadas por punto y coma.\n"
        )

    def _build_unit_user_message(self, plan):
        icp = self._icp()
        institution = icp.get_param("lesson_plan_ai.institution_name") or ""
        global_instructions = icp.get_param("lesson_plan_ai.global_instructions") or ""

        lines = []
        if institution:
            lines.append(f"Institución: {institution}")
        lines.append(f"Título de la unidad: {plan.name}")
        if plan.modality_id:
            modality = plan.modality_id.name
            if plan.mention_id:
                modality += f" — Mención {plan.mention_id.name}"
            lines.append(f"Modalidad: {modality}")
        if plan.methodology_id:
            lines.append(f"Metodología: {plan.methodology_id.name}")
        subjects = plan.subject_ids or plan.subject_id
        if subjects:
            lines.append(f"Asignatura(s): {', '.join(subjects.mapped('name'))}")
        if plan.level_id:
            lines.append(f"Nivel: {plan.level_id.name}")
        if plan.grade:
            lines.append(f"Grado: {plan.grade}")
        if plan.duration_weeks:
            lines.append(f"Duración total: {plan.duration_weeks} semanas")
        if plan.duration:
            lines.append(f"Duración por clase: {plan.duration} minutos")
        if plan.final_product:
            lines.append(f"Producto final / Evidencia: {plan.final_product}")
        if plan.problem_to_solve:
            lines.append(f"Problema a resolver: {plan.problem_to_solve}")
        if plan.challenge_question:
            lines.append(f"Pregunta desafiante: {plan.challenge_question}")
        if plan.rae:
            lines.append(f"RAE (Resultados de Aprendizaje Esperados):\n{plan.rae}")
        if plan.competence_elements:
            lines.append(f"Elementos de competencia:\n{plan.competence_elements}")
        if plan.topic:
            lines.append(f"Tema general:\n{plan.topic}")

        content_block = self._format_curricular_contents(plan)
        if content_block:
            lines.append(content_block)

        if global_instructions:
            lines.append(f"\nLineamientos institucionales:\n{global_instructions}")

        phases = plan.phase_ids.sorted("sequence")
        lines.append(f"\nCompleta las siguientes {len(phases)} fases (respeta sus sequence y name):")
        for ph in phases:
            line = f"- sequence={ph.sequence} name={ph.name}"
            if ph.duration_text:
                line += f" duración={ph.duration_text}"
            lines.append(line)
        lines.append(
            "\nRecuerda: devuelve un único JSON con una lista 'phases' de exactamente "
            f"{len(phases)} elementos con todos los campos solicitados."
        )
        return "\n".join(lines)

    def _clean_html(self, html):
        """Normaliza el HTML generado por la IA para el PDF:
        - Elimina <em>/<i> (causan overlaps en wkhtmltopdf en columnas estrechas).
        - Garantiza espacios alrededor de <strong>.
        - Reemplaza caracteres invisibles/no separables.
        - Colapsa espacios múltiples.
        """
        import re
        if not html:
            return html
        # Elimina tags problemáticos, sustituyéndolos por un espacio para no fusionar palabras.
        html = re.sub(r"</?(em|i|u)>", " ", html, flags=re.IGNORECASE)
        # Normaliza espacios no separables y similares
        html = (html
                .replace("\u00a0", " ")   # NBSP
                .replace("\u200b", "")    # zero-width space
                .replace("\u2009", " ")   # thin space
                .replace("\ufeff", ""))   # BOM
        # Reemplaza comillas curvas y tipográficas raras por equivalentes estándar
        html = (html
                .replace("\u201c", "«").replace("\u201d", "»")
                .replace("\u2018", "'").replace("\u2019", "'"))
        # Garantiza espacios alrededor de <strong> si faltan
        alpha = r"A-Za-zÁÉÍÓÚÜáéíóúüÑñ0-9"
        html = re.sub(rf"([{alpha},.;:!?])(<strong>)", r"\1 \2", html)
        html = re.sub(rf"(</strong>)([{alpha}])", r"\1 \2", html)
        # Colapsa espacios y tabs múltiples
        html = re.sub(r"[ \t]{2,}", " ", html)
        return html

    def generate_unit_phases(self, plan):
        if not plan.phase_ids:
            raise UserError(_("La unidad no tiene fases definidas."))

        provider = self._get_provider()
        api_key, model = self._get_credentials(provider)
        if not api_key:
            raise UserError(
                _("Configura la API Key del proveedor '%s' en Ajustes.") % provider
            )
        system_prompt = self._build_unit_system_prompt()
        user_message = self._build_unit_user_message(plan)
        max_tokens = max(self._get_max_tokens(), 16384)

        if provider == "anthropic":
            raw, usage_info = self._call_anthropic_raw(api_key, model, system_prompt, user_message, max_tokens)
        elif provider == "google":
            raw, usage_info = self._call_google_raw(api_key, model, system_prompt, user_message, max_tokens)
        elif provider == "openai":
            raw, usage_info = self._call_openai_raw(api_key, model, system_prompt, user_message, max_tokens)
        else:
            raise UserError(_("Proveedor no soportado: %s") % provider)

        try:
            data = self._parse_json(raw)
        except UserError:
            _logger.warning("Respuesta cruda de la IA (unidad):\n%s", raw)
            raise

        if not isinstance(data, dict) or "phases" not in data:
            raise UserError(_("La IA devolvió un formato inesperado:\n%s") % raw[:500])

        result = []
        for item in data["phases"]:
            if not isinstance(item, dict):
                continue
            try:
                seq = int(item.get("sequence"))
            except (TypeError, ValueError):
                continue
            result.append({
                "sequence": seq,
                "name": item.get("name") or "",
                "duration_text": item.get("duration_text") or "",
                "specific_competencies": item.get("specific_competencies") or "",
                "activities_html": self._clean_html(item.get("activities_html") or ""),
                "steam_integration_html": self._clean_html(item.get("steam_integration_html") or ""),
                "teacher_role_html": self._clean_html(item.get("teacher_role_html") or ""),
                "student_role_html": self._clean_html(item.get("student_role_html") or ""),
                "resources_html": self._clean_html(item.get("resources_html") or ""),
                "evaluation_methods_html": self._clean_html(item.get("evaluation_methods_html") or ""),
            })
        return result, f"provider={provider} model={model} {usage_info} phases={len(result)}"

    def _format_curricular_contents(self, plan):
        parts = []
        if plan.content_conceptual:
            parts.append(
                "Contenidos CONCEPTUALES proporcionados por el docente "
                "(úsalos como base; no los reformules ni los reemplaces):\n"
                + plan.content_conceptual
            )
        if plan.content_procedural:
            parts.append(
                "Contenidos PROCEDIMENTALES proporcionados por el docente "
                "(úsalos como base; no los reformules ni los reemplaces):\n"
                + plan.content_procedural
            )
        if plan.content_attitudinal:
            parts.append(
                "Contenidos ACTITUDINALES proporcionados por el docente "
                "(úsalos como base; no los reformules ni los reemplaces):\n"
                + plan.content_attitudinal
            )
        if not parts:
            return ""
        return (
            "\n\n== Contenidos curriculares base ==\n"
            "Todo el plan debe desarrollarse a partir de estos contenidos. "
            "En las secciones de contenidos (conceptuales/procedimentales/actitudinales) "
            "puedes organizarlos y complementarlos, pero respeta siempre el aporte del docente.\n\n"
            + "\n\n".join(parts)
        )

    def _parse_json(self, raw):
        cleaned = self._strip_code_fences(raw).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = cleaned[start : end + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass
            try:
                return json.loads(self._repair_html_quotes(candidate))
            except json.JSONDecodeError as exc:
                raise UserError(
                    _("No se pudo interpretar la respuesta de la IA como JSON: %s") % exc
                )
        raise UserError(_("La respuesta de la IA no contenía JSON válido."))

    def _strip_code_fences(self, raw):
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            return "\n".join(lines)
        return raw

    def _repair_html_quotes(self, text):
        """Best-effort: escape unescaped double quotes inside content_html values.

        Handles the common case where the model emits raw " inside HTML attributes
        instead of escaping them. Only touches content_html string values.
        """
        import re

        def fix(match):
            key, opening, body, closing = match.group(1), match.group(2), match.group(3), match.group(4)
            fixed = body.replace("\\\"", "\x00").replace("\"", "\\\"").replace("\x00", "\\\"")
            return f'{key}{opening}{fixed}{closing}'

        pattern = re.compile(
            r'("content_html"\s*:\s*)(")((?:[^"\\]|\\.)*?)(")(?=\s*[,}])',
            re.DOTALL,
        )
        return pattern.sub(fix, text)
