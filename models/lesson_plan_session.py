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
    inicio_teacher_html = fields.Html(string="Inicio — Actividades del docente")
    inicio_student_html = fields.Html(string="Inicio — Actividades del estudiante")
    desarrollo_teacher_html = fields.Html(string="Desarrollo — Actividades del docente")
    desarrollo_student_html = fields.Html(string="Desarrollo — Actividades del estudiante")
    cierre_teacher_html = fields.Html(string="Cierre — Actividades del docente")
    cierre_student_html = fields.Html(string="Cierre — Actividades del estudiante")
    generated_at = fields.Datetime(string="Última generación", readonly=True)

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
