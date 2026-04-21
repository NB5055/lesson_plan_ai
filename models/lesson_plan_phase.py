from odoo import api, fields, models

from .lesson_plan import _apply_mojibake_fix, _fix_mojibake


class LessonPlanPhase(models.Model):
    _name = "lesson.plan.phase"
    _description = "Fase de una Unidad / Proyecto ABP"
    _order = "plan_id, sequence, id"

    plan_id = fields.Many2one(
        "lesson.plan",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True)
    duration_text = fields.Char(
        string="Tiempo aproximado",
        help="Texto libre: '1 semana', '2 semanas', etc.",
    )
    specific_competencies = fields.Text(
        string="Competencias específicas (Laborales/Profesionales)",
    )
    activities_html = fields.Html(string="Actividades (por clase)")
    steam_integration_html = fields.Html(string="Integración STEAM")
    teacher_role_html = fields.Html(string="Rol del docente")
    student_role_html = fields.Html(string="Rol del estudiante")
    resources_html = fields.Html(string="Recursos")
    evaluation_methods_html = fields.Html(string="Técnicas e instrumentos de evaluación")
    session_ids = fields.One2many(
        "lesson.plan.session",
        "phase_id",
        string="Sesiones de esta fase",
    )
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
