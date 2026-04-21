from odoo import fields, models


class LessonPlanSubject(models.Model):
    _name = "lesson.plan.subject"
    _description = "Materia"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char()
    sequence = fields.Integer(default=10)
    level_ids = fields.Many2many(
        "lesson.plan.level",
        string="Niveles",
        help="Niveles educativos donde aplica esta materia.",
    )
    description = fields.Text()
    active = fields.Boolean(default=True)
