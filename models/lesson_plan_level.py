from odoo import fields, models


class LessonPlanLevel(models.Model):
    _name = "lesson.plan.level"
    _description = "Nivel educativo"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    grade_options = fields.Char(
        help="Grados sugeridos separados por coma (ej: 1ro, 2do, 3ro)."
    )
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint(
        "unique(code)", "El código del nivel debe ser único."
    )
