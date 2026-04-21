from odoo import fields, models


class LessonPlanSection(models.Model):
    _name = "lesson.plan.section"
    _description = "Sección de plan de clase"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    description = fields.Text(
        help="Descripción que verá el profesor al seleccionar la sección.",
    )
    prompt_hint = fields.Text(
        string="Instrucción para la IA",
        required=True,
        help="Indicaciones específicas que se le darán a Claude para generar esta sección.",
    )
    default_included = fields.Boolean(
        string="Incluida por defecto",
        default=True,
        help="Si está marcada, la sección aparece preseleccionada en el wizard.",
    )
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint(
        "unique(code)", "El código de la sección debe ser único."
    )
