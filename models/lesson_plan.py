from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


def _fix_mojibake(value):
    """Repara texto UTF-8 interpretado como Latin-1 (ej. 'bÃ¡sico' → 'básico').

    Detecta heurísticamente la presencia de secuencias típicas de mojibake y, si
    puede re-codificar sin perder información, devuelve el texto corregido.
    """
    if not isinstance(value, str) or "Ã" not in value:
        return value
    try:
        candidate = value.encode("latin-1", errors="strict").decode("utf-8", errors="strict")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value
    # Solo reemplazamos si la corrección reduce las secuencias típicas.
    if candidate.count("Ã") < value.count("Ã"):
        return candidate
    return value


MOJIBAKE_FIELDS = {
    "lesson.plan": [
        "name", "topic", "grade", "notes", "cycle", "section_letter",
        "content_conceptual", "content_procedural", "content_attitudinal",
        "final_product", "rae", "competence_elements",
        "problem_to_solve", "challenge_question",
    ],
    "lesson.plan.phase": [
        "name", "duration_text", "specific_competencies",
        "activities_html", "steam_integration_html",
        "teacher_role_html", "student_role_html",
        "resources_html", "evaluation_methods_html",
    ],
    "lesson.plan.session": [
        "title", "objective", "strategy",
        "fundamental_competences", "specific_competence", "pedagogical_intent",
        "inicio_teacher_html", "inicio_student_html",
        "desarrollo_teacher_html", "desarrollo_student_html",
        "cierre_teacher_html", "cierre_student_html",
        "indicators_html", "resources_html", "evaluation_html",
    ],
    "lesson.plan.section.line": ["content_html"],
}


def _apply_mojibake_fix(vals, model_name):
    fields_to_check = MOJIBAKE_FIELDS.get(model_name, [])
    for f in fields_to_check:
        if f in vals and vals[f]:
            vals[f] = _fix_mojibake(vals[f])
    return vals


class LessonPlan(models.Model):
    _name = "lesson.plan"
    _description = "Plan de clase"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date desc, id desc"

    name = fields.Char(
        string="Título",
        required=True,
        tracking=True,
    )
    plan_type = fields.Selection(
        [
            ("session", "Por sesión"),
            ("unit", "Unidad / Proyecto (ABP)"),
        ],
        string="Tipo de plan",
        default="session",
        required=True,
        tracking=True,
    )
    subject_id = fields.Many2one(
        "lesson.plan.subject",
        string="Materia",
        tracking=True,
    )
    subject_ids = fields.Many2many(
        "lesson.plan.subject",
        string="Asignatura(s)",
        help="En modo Unidad puede haber múltiples asignaturas.",
    )
    modality_id = fields.Many2one(
        "lesson.plan.modality",
        string="Modalidad",
        tracking=True,
    )
    mention_id = fields.Many2one(
        "lesson.plan.mention",
        string="Mención",
        domain="[('modality_id', '=', modality_id)]",
        tracking=True,
    )
    methodology_id = fields.Many2one(
        "lesson.plan.methodology",
        string="Metodología",
        tracking=True,
    )
    level_id = fields.Many2one(
        "lesson.plan.level",
        string="Nivel",
        required=True,
        tracking=True,
    )
    grade = fields.Char(string="Grado", tracking=True)
    cycle = fields.Char(string="Ciclo", help="Ciclo del nivel (ej. 'Primer Ciclo', 'Segundo Ciclo').")
    section_letter = fields.Char(
        string="Sección",
        help="Sección del grado (ej. 'A', 'B', 'C').",
    )
    duration = fields.Integer(
        string="Duración (min)",
        default=45,
        tracking=True,
    )
    topic = fields.Text(
        string="Tema / Contenido",
        help="Descripción breve del tema a enseñar. Este texto guía la generación de la IA.",
    )
    content_conceptual = fields.Text(
        string="Contenidos conceptuales",
        help="Saberes teóricos: conceptos, hechos, principios, datos. La IA los usará como base del plan.",
    )
    content_procedural = fields.Text(
        string="Contenidos procedimentales",
        help="Saber hacer: técnicas, habilidades, procedimientos, estrategias.",
    )
    content_attitudinal = fields.Text(
        string="Contenidos actitudinales",
        help="Saber ser: valores, actitudes, normas que se promoverán.",
    )
    date = fields.Date(
        string="Fecha de inicio",
        default=fields.Date.context_today,
        tracking=True,
    )
    date_end = fields.Date(
        string="Fecha de cierre",
        compute="_compute_date_end",
        store=True,
        tracking=True,
        help="Calculada automáticamente a partir de la fecha de inicio y la cantidad de semanas.",
    )
    weekday_mon = fields.Boolean(string="Lun")
    weekday_tue = fields.Boolean(string="Mar")
    weekday_wed = fields.Boolean(string="Mié")
    weekday_thu = fields.Boolean(string="Jue")
    weekday_fri = fields.Boolean(string="Vie")
    weekday_sat = fields.Boolean(string="Sáb")
    weekday_sun = fields.Boolean(string="Dom")
    session_count = fields.Integer(
        string="Cantidad de clases",
        compute="_compute_session_count",
        store=True,
        help="Número total de sesiones según el rango de fechas y los días marcados.",
    )
    teacher_id = fields.Many2one(
        "res.users",
        string="Profesor",
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
    )
    teacher_ids = fields.Many2many(
        "res.users",
        "lesson_plan_teacher_rel",
        "plan_id",
        "user_id",
        string="Docentes (unidad)",
        help="En modo Unidad puede haber múltiples docentes.",
    )
    duration_weeks = fields.Integer(
        string="Duración (semanas)",
        help="Cantidad de semanas que abarca el plan. Junto con los días marcados determina la cantidad de clases.",
    )
    final_product = fields.Text(
        string="Producto final / Evidencia",
        help="Aplicable al modo Unidad ABP. Ej: 'Museo de las etnias', 'Cortometraje documental'...",
    )
    rae = fields.Text(
        string="Resultados de Aprendizaje Esperados (RAE)",
    )
    competence_elements = fields.Text(
        string="Elementos de competencia",
        help="Elementos de competencia específicos por área, típicos de Modalidad en Artes o Técnico-Profesional.",
    )
    problem_to_solve = fields.Text(
        string="Problema a resolver",
    )
    challenge_question = fields.Char(
        string="Pregunta desafiante",
    )
    phase_ids = fields.One2many(
        "lesson.plan.phase",
        "plan_id",
        string="Fases del ABP",
        copy=True,
    )
    template_id = fields.Many2one(
        "lesson.plan.template",
        string="Plantilla",
    )
    state = fields.Selection(
        [
            ("draft", "Borrador"),
            ("generated", "Generado"),
            ("validated", "Validado"),
        ],
        default="draft",
        tracking=True,
        required=True,
    )
    section_line_ids = fields.One2many(
        "lesson.plan.section.line",
        "plan_id",
        string="Secciones",
        copy=True,
    )
    session_ids = fields.One2many(
        "lesson.plan.session",
        "plan_id",
        string="Sesiones",
        copy=True,
    )
    notes = fields.Html(string="Notas del profesor")
    generation_log = fields.Text(
        string="Bitácora de generación",
        readonly=True,
        help="Registro de las llamadas a la IA y posibles errores.",
    )

    def action_open_generate_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Generar plan con IA"),
            "res_model": "lesson.plan.generate.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_plan_id": self.id},
        }

    def action_validate(self):
        for record in self:
            record.state = "validated"

    def action_reset_to_draft(self):
        for record in self:
            record.state = "draft"

    def action_save_as_template(self):
        self.ensure_one()
        template = self.env["lesson.plan.template"].create(
            {
                "name": _("Plantilla de %s") % self.name,
                "subject_id": self.subject_id.id,
                "level_id": self.level_id.id,
                "grade": self.grade,
                "duration": self.duration,
                "section_ids": [
                    (6, 0, self.section_line_ids.filtered("is_included").section_id.ids)
                ],
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Plantilla creada"),
            "res_model": "lesson.plan.template",
            "res_id": template.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_print_report(self):
        self.ensure_one()
        if self.plan_type == "unit":
            return self.env.ref("lesson_plan_ai.action_report_lesson_plan_unit").report_action(self)
        return self.env.ref("lesson_plan_ai.action_report_lesson_plan").report_action(self)

    def action_print_sessions(self):
        self.ensure_one()
        if not self.session_ids:
            raise UserError(_("No hay sesiones generadas aún. Pulsa 'Distribuir en sesiones' primero."))
        return self.env.ref("lesson_plan_ai.action_report_lesson_plan_sessions").report_action(self)

    def action_generate_unit_phases(self):
        self.ensure_one()
        if self.plan_type != "unit":
            raise UserError(_("Esta acción aplica solo a planes de tipo Unidad."))
        if not self.phase_ids:
            self.phase_ids = self._default_abp_phase_commands()
        service = self.env["lesson.plan.ai.service"]
        results, usage_info = service.generate_unit_phases(self)
        now = fields.Datetime.now()
        by_seq = {r["sequence"]: r for r in results}
        for phase in self.phase_ids:
            data = by_seq.get(phase.sequence)
            if not data:
                continue
            phase.write({
                "name": data.get("name") or phase.name,
                "duration_text": data.get("duration_text") or phase.duration_text,
                "specific_competencies": data.get("specific_competencies") or "",
                "activities_html": data.get("activities_html") or "",
                "steam_integration_html": data.get("steam_integration_html") or "",
                "teacher_role_html": data.get("teacher_role_html") or "",
                "student_role_html": data.get("student_role_html") or "",
                "resources_html": data.get("resources_html") or "",
                "evaluation_methods_html": data.get("evaluation_methods_html") or "",
                "generated_at": now,
            })
        log_line = (
            f"[{fields.Datetime.now()}] fases={len(self.phase_ids)} "
            f"generadas={sum(1 for p in self.phase_ids if p.generated_at == now)} "
            f"{usage_info}\n"
        )
        self.write({
            "state": "generated",
            "generation_log": (self.generation_log or "") + log_line,
        })
        self.message_post(body=_("Unidad generada con IA (%d fases).") % len(self.phase_ids))
        return True

    def _parse_phase_weeks(self, duration_text):
        import re
        if not duration_text:
            return 1
        m = re.search(r"(\d+)", duration_text)
        return int(m.group(1)) if m else 1

    def _distribute_sessions_to_phases(self, dates):
        """Devuelve lista de (fecha, phase_id) distribuyendo proporcionalmente."""
        phases = self.phase_ids.sorted("sequence")
        if not phases or self.plan_type != "unit":
            return [(d, False) for d in dates]
        weeks = [self._parse_phase_weeks(p.duration_text) for p in phases]
        total_weeks = sum(weeks) or 1
        total_sessions = len(dates)
        per_phase = [max(1, round(total_sessions * w / total_weeks)) for w in weeks]
        diff = total_sessions - sum(per_phase)
        if diff > 0:
            per_phase[-1] += diff
        elif diff < 0:
            for _ in range(-diff):
                idx = per_phase.index(max(per_phase))
                per_phase[idx] -= 1
        assignments = []
        idx = 0
        for phase, count in zip(phases, per_phase):
            for _ in range(count):
                if idx < len(dates):
                    assignments.append((dates[idx], phase.id))
                    idx += 1
        while idx < len(dates):
            assignments.append((dates[idx], phases[-1].id))
            idx += 1
        return assignments

    def _compute_session_dates(self):
        self.ensure_one()
        if not self.date:
            return []
        selected_days = {
            i for i, flag in enumerate([
                self.weekday_mon, self.weekday_tue, self.weekday_wed,
                self.weekday_thu, self.weekday_fri, self.weekday_sat, self.weekday_sun,
            ]) if flag
        }
        if not selected_days:
            return [self.date]
        if not self.duration_weeks:
            return []
        target = len(selected_days) * self.duration_weeks
        dates = []
        day = self.date
        # Bucle acotado: como máximo iteramos duration_weeks*7 días.
        max_days = self.duration_weeks * 7 + 14
        steps = 0
        while len(dates) < target and steps < max_days:
            if day.weekday() in selected_days:
                dates.append(day)
            day += timedelta(days=1)
            steps += 1
        return dates

    def action_distribute_sessions(self):
        self.ensure_one()
        dates = self._compute_session_dates()
        if not dates:
            raise UserError(_(
                "Define la fecha de inicio, la fecha de cierre y al menos un día de la semana "
                "antes de distribuir en sesiones."
            ))
        has_generated = any(
            line.content_html and line.is_included for line in self.section_line_ids
        )
        if not self.topic and not has_generated:
            raise UserError(_(
                "Escribe el tema/contenido del plan o genera al menos una sección "
                "con IA antes de distribuir en sesiones."
            ))

        assignments = self._distribute_sessions_to_phases(dates)

        self.session_ids.unlink()
        sessions = []
        for idx, (d, phase_id) in enumerate(assignments, start=1):
            vals = {"sequence": idx, "date": d}
            if phase_id:
                vals["phase_id"] = phase_id
            sessions.append((0, 0, vals))
        self.write({"session_ids": sessions})

        service = self.env["lesson.plan.ai.service"]
        results, usage_info = service.generate_session_breakdown(self)

        now = fields.Datetime.now()
        by_seq = {r["sequence"]: r for r in results}
        for session in self.session_ids:
            data = by_seq.get(session.sequence)
            if not data:
                continue
            session.write({
                "title": data.get("title") or "",
                "objective": data.get("objective") or "",
                "fundamental_competences": data.get("fundamental_competences") or "",
                "specific_competence": data.get("specific_competence") or "",
                "pedagogical_intent": data.get("pedagogical_intent") or "",
                "strategy": data.get("strategy") or "",
                "inicio_teacher_html": data.get("inicio_teacher_html") or "",
                "inicio_student_html": data.get("inicio_student_html") or "",
                "desarrollo_teacher_html": data.get("desarrollo_teacher_html") or "",
                "desarrollo_student_html": data.get("desarrollo_student_html") or "",
                "cierre_teacher_html": data.get("cierre_teacher_html") or "",
                "cierre_student_html": data.get("cierre_student_html") or "",
                "indicators_html": data.get("indicators_html") or "",
                "resources_html": data.get("resources_html") or "",
                "evaluation_html": data.get("evaluation_html") or "",
                "generated_at": now,
            })

        log_line = (
            f"[{fields.Datetime.now()}] sesiones={len(self.session_ids)} "
            f"generadas={sum(1 for s in self.session_ids if s.generated_at == now)} "
            f"{usage_info}\n"
        )
        self.write({"generation_log": (self.generation_log or "") + log_line})
        self.message_post(body=_("Distribuidas %d sesiones con contenido didáctico.") % len(self.session_ids))
        return True

    @api.depends(
        "date", "duration_weeks",
        "weekday_mon", "weekday_tue", "weekday_wed", "weekday_thu",
        "weekday_fri", "weekday_sat", "weekday_sun",
    )
    def _compute_session_count(self):
        for rec in self:
            selected_count = sum(1 for f in [
                rec.weekday_mon, rec.weekday_tue, rec.weekday_wed,
                rec.weekday_thu, rec.weekday_fri, rec.weekday_sat, rec.weekday_sun,
            ] if f)
            if rec.duration_weeks and selected_count:
                rec.session_count = selected_count * rec.duration_weeks
            elif rec.date and not selected_count:
                rec.session_count = 1
            else:
                rec.session_count = 0

    @api.depends("date", "duration_weeks")
    def _compute_date_end(self):
        for rec in self:
            if rec.date and rec.duration_weeks:
                rec.date_end = rec.date + timedelta(weeks=rec.duration_weeks) - timedelta(days=1)
            else:
                rec.date_end = False

    @api.constrains("plan_type", "subject_id", "subject_ids")
    def _check_subjects(self):
        for rec in self:
            if rec.plan_type == "session" and not rec.subject_id:
                raise UserError(_("En modo 'Por sesión' debes indicar una materia."))
            if rec.plan_type == "unit" and not (rec.subject_ids or rec.subject_id):
                raise UserError(_("En modo 'Unidad' debes indicar al menos una asignatura."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            _apply_mojibake_fix(vals, self._name)
        records = super().create(vals_list)
        for rec in records:
            rec._ensure_default_phases()
        return records

    def write(self, vals):
        _apply_mojibake_fix(vals, self._name)
        return super().write(vals)

    def action_fix_encoding(self):
        """Recorre los campos de texto del plan y sus relacionados y repara mojibake."""
        for rec in self:
            for model_name, field_list in MOJIBAKE_FIELDS.items():
                if model_name == "lesson.plan":
                    rec._fix_record_fields(field_list)
                elif model_name == "lesson.plan.phase":
                    for ph in rec.phase_ids:
                        ph._fix_record_fields(field_list)
                elif model_name == "lesson.plan.session":
                    for s in rec.session_ids:
                        s._fix_record_fields(field_list)
                elif model_name == "lesson.plan.section.line":
                    for line in rec.section_line_ids:
                        line._fix_record_fields(field_list)
        return True

    def _fix_record_fields(self, field_list):
        self.ensure_one()
        updates = {}
        for f in field_list:
            if f not in self._fields:
                continue
            current = self[f]
            if isinstance(current, str):
                fixed = _fix_mojibake(current)
                if fixed != current:
                    updates[f] = fixed
        if updates:
            super().write(updates)

    @api.onchange("plan_type", "methodology_id")
    def _onchange_plan_type_methodology(self):
        if (
            self.plan_type == "unit"
            and self.methodology_id
            and self.methodology_id.is_project_based
            and not self.phase_ids
        ):
            self.phase_ids = self._default_abp_phase_commands()

    def _default_abp_phase_commands(self):
        defaults = [
            (10, "1. Exploración e Investigación", "1 semana"),
            (20, "2. Diseño y Planificación", "1 semana"),
            (30, "3. Desarrollo y Construcción", "2 semanas"),
            (40, "4. Presentación y Evaluación", "1 semana"),
        ]
        return [
            (0, 0, {"sequence": seq, "name": name, "duration_text": dur})
            for seq, name, dur in defaults
        ]

    def _ensure_default_phases(self):
        self.ensure_one()
        if (
            self.plan_type == "unit"
            and self.methodology_id
            and self.methodology_id.is_project_based
            and not self.phase_ids
        ):
            for cmd in self._default_abp_phase_commands():
                self.env["lesson.plan.phase"].create({
                    "plan_id": self.id,
                    **cmd[2],
                })

    @api.onchange("modality_id")
    def _onchange_modality_id(self):
        if self.mention_id and self.mention_id.modality_id != self.modality_id:
            self.mention_id = False

    @api.onchange("template_id")
    def _onchange_template_id(self):
        if self.template_id:
            tpl = self.template_id
            if tpl.subject_id and not self.subject_id:
                self.subject_id = tpl.subject_id
            if tpl.level_id and not self.level_id:
                self.level_id = tpl.level_id
            if tpl.grade and not self.grade:
                self.grade = tpl.grade
            if tpl.duration and not self.duration:
                self.duration = tpl.duration
