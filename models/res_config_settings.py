from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    lesson_plan_ai_provider = fields.Selection(
        [
            ("anthropic", "Claude (Anthropic)"),
            ("google", "Gemini (Google)"),
            ("openai", "GPT (OpenAI)"),
        ],
        string="Proveedor de IA",
        config_parameter="lesson_plan_ai.provider",
        default="anthropic",
    )

    lesson_plan_anthropic_api_key = fields.Char(
        string="Anthropic API Key",
        config_parameter="lesson_plan_ai.anthropic_api_key",
    )
    lesson_plan_anthropic_model = fields.Char(
        string="Modelo Claude",
        config_parameter="lesson_plan_ai.anthropic_model",
        default="claude-sonnet-4-6",
    )

    lesson_plan_google_api_key = fields.Char(
        string="Google AI API Key",
        config_parameter="lesson_plan_ai.google_api_key",
    )
    lesson_plan_google_model = fields.Char(
        string="Modelo Gemini",
        config_parameter="lesson_plan_ai.google_model",
        default="gemini-2.5-flash",
    )

    lesson_plan_openai_api_key = fields.Char(
        string="OpenAI API Key",
        config_parameter="lesson_plan_ai.openai_api_key",
    )
    lesson_plan_openai_model = fields.Char(
        string="Modelo GPT",
        config_parameter="lesson_plan_ai.openai_model",
        default="gpt-4o-mini",
    )

    lesson_plan_max_tokens = fields.Integer(
        string="Máx. tokens por generación",
        config_parameter="lesson_plan_ai.max_tokens",
        default=16384,
    )
    lesson_plan_institution_name = fields.Char(
        string="Nombre de la institución",
        config_parameter="lesson_plan_ai.institution_name",
    )
    lesson_plan_district_name = fields.Char(
        string="Distrito Educativo",
        config_parameter="lesson_plan_ai.district_name",
        help="Identificador del distrito (ej. 'Distrito Educativo 15.05'). Aparece en el encabezado del PDF.",
    )
    lesson_plan_global_instructions = fields.Char(
        string="Instrucciones globales",
        config_parameter="lesson_plan_ai.global_instructions",
        help="Contexto pedagógico que se añadirá a todas las generaciones.",
    )
