from odoo import fields, models


class LessonPlanModality(models.Model):
    _name = "lesson.plan.modality"
    _description = "Modalidad educativa"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    mention_ids = fields.One2many("lesson.plan.mention", "modality_id", string="Menciones")
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint(
        "unique(code)", "El código de la modalidad debe ser único."
    )


class LessonPlanMention(models.Model):
    _name = "lesson.plan.mention"
    _description = "Mención dentro de una modalidad"
    _order = "modality_id, sequence, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    modality_id = fields.Many2one(
        "lesson.plan.modality",
        string="Modalidad",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint(
        "unique(code)", "El código de la mención debe ser único."
    )


class LessonPlanMethodology(models.Model):
    _name = "lesson.plan.methodology"
    _description = "Metodología didáctica"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    is_project_based = fields.Boolean(
        string="Basada en proyectos (ABP)",
        help="Si está marcada, el plan genera automáticamente las 4 fases típicas del ABP.",
    )
    description = fields.Text()
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint(
        "unique(code)", "El código de la metodología debe ser único."
    )
