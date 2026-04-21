from odoo import fields, models


class LessonPlanTemplate(models.Model):
    _name = "lesson.plan.template"
    _description = "Plantilla de plan de clase"
    _order = "name"

    name = fields.Char(required=True)
    subject_id = fields.Many2one("lesson.plan.subject", string="Materia")
    level_id = fields.Many2one("lesson.plan.level", string="Nivel")
    grade = fields.Char(string="Grado")
    duration = fields.Integer(string="Duración (min)", default=45)
    section_ids = fields.Many2many(
        "lesson.plan.section",
        string="Secciones incluidas",
        help="Secciones que aparecerán preseleccionadas al usar esta plantilla.",
    )
    prompt_extra = fields.Text(
        string="Instrucciones adicionales",
        help="Indicaciones pedagógicas o contextuales que se añadirán al prompt de la IA cada vez que se use esta plantilla.",
    )
    active = fields.Boolean(default=True)
    user_id = fields.Many2one(
        "res.users",
        string="Propietario",
        default=lambda self: self.env.user,
    )
    shared = fields.Boolean(
        string="Compartida",
        help="Si está marcada, otros profesores pueden usar esta plantilla.",
    )
