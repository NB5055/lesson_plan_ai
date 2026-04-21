from odoo import api, fields, models

from .lesson_plan import _apply_mojibake_fix, _fix_mojibake


class LessonPlanSectionLine(models.Model):
    _name = "lesson.plan.section.line"
    _description = "Contenido de sección del plan"
    _order = "sequence, id"

    plan_id = fields.Many2one(
        "lesson.plan",
        required=True,
        ondelete="cascade",
    )
    section_id = fields.Many2one(
        "lesson.plan.section",
        string="Sección",
        required=True,
    )
    sequence = fields.Integer(related="section_id.sequence", store=True)
    content_html = fields.Html(string="Contenido")
    is_included = fields.Boolean(
        string="Incluir en el reporte",
        default=True,
    )
    generated_at = fields.Datetime(
        string="Última generación",
        readonly=True,
    )

    _plan_section_unique = models.Constraint(
        "unique(plan_id, section_id)",
        "Cada sección solo puede existir una vez por plan.",
    )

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
