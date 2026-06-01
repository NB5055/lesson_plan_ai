from odoo import api, fields, models

from .lesson_plan import _apply_mojibake_fix, _fix_mojibake


class LessonPlanSession(models.Model):
    _name = "lesson.plan.session"
    _description = "Sesión individual del plan de clase"
    _order = "plan_id, sequence, date"

    plan_id = fields.Many2one(
        "lesson.plan",
        required=True,
        ondelete="cascade",
    )
    phase_id = fields.Many2one(
        "lesson.plan.phase",
        string="Fase",
        ondelete="set null",
        help="Fase ABP a la que pertenece esta sesión (solo aplica en planes tipo Unidad).",
    )
    sequence = fields.Integer(string="N°", default=1)
    date = fields.Date(string="Fecha", required=True)
    title = fields.Char(string="Título de la sesión")
    objective = fields.Text(string="Objetivo específico")
    week_number = fields.Integer(
        string="Semana N°",
        compute="_compute_week_number",
        store=True,
        help="Calculada a partir de la fecha de inicio del plan.",
    )
    fundamental_competences = fields.Text(string="Competencias fundamentales")
    specific_competence = fields.Text(string="Competencia específica")
    pedagogical_intent = fields.Text(string="Intención pedagógica")
    strategy = fields.Char(string="Estrategia de enseñanza y aprendizaje")
    inicio_teacher_html = fields.Html(string="Inicio — Actividades del docente")
    inicio_student_html = fields.Html(string="Inicio — Actividades del estudiante")
    desarrollo_teacher_html = fields.Html(string="Desarrollo — Actividades del docente")
    desarrollo_student_html = fields.Html(string="Desarrollo — Actividades del estudiante")
    cierre_teacher_html = fields.Html(string="Cierre — Actividades del docente")
    cierre_student_html = fields.Html(string="Cierre — Actividades del estudiante")
    indicators_html = fields.Html(string="Indicadores de logros")
    resources_html = fields.Html(string="Recursos didácticos y tecnológicos")
    evaluation_html = fields.Html(string="Instrumento de evaluación")
    generated_at = fields.Datetime(string="Última generación", readonly=True)

    @api.depends("date", "plan_id.date")
    def _compute_week_number(self):
        for rec in self:
            if rec.date and rec.plan_id and rec.plan_id.date:
                delta = (rec.date - rec.plan_id.date).days
                rec.week_number = max(1, delta // 7 + 1)
            else:
                rec.week_number = 0

    @api.model_create_multi
    def create(self, vals_list):
        for v in vals_list:
            _apply_mojibake_fix(v, self._name)
        return super().create(vals_list)

    def write(self, vals):
        _apply_mojibake_fix(vals, self._name)
        return super().write(vals)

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
