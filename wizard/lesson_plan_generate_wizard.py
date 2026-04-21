from datetime import datetime

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class LessonPlanGenerateWizard(models.TransientModel):
    _name = "lesson.plan.generate.wizard"
    _description = "Asistente para generar un plan con IA"

    plan_id = fields.Many2one(
        "lesson.plan",
        string="Plan",
        required=True,
    )
    template_id = fields.Many2one(
        "lesson.plan.template",
        string="Plantilla",
        help="Si se elige, las secciones marcadas y las instrucciones adicionales se precargan.",
    )
    section_ids = fields.Many2many(
        "lesson.plan.section",
        string="Secciones a generar",
        required=True,
        domain="[('active', '=', True)]",
    )
    extra_instructions = fields.Text(
        string="Instrucciones adicionales",
        help="Indicaciones específicas para esta generación (ej: enfatizar cierto valor, adaptar a un estudiante...).",
    )
    overwrite_existing = fields.Boolean(
        string="Sobrescribir contenido existente",
        default=True,
        help="Si está desmarcado, solo se generarán las secciones que aún no tengan contenido.",
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        plan = self.env["lesson.plan"].browse(res.get("plan_id") or self._context.get("default_plan_id"))
        if plan and plan.template_id and plan.template_id.section_ids:
            res["section_ids"] = [(6, 0, plan.template_id.section_ids.ids)]
            res["template_id"] = plan.template_id.id
            if plan.template_id.prompt_extra:
                res["extra_instructions"] = plan.template_id.prompt_extra
        else:
            defaults = self.env["lesson.plan.section"].search(
                [("active", "=", True), ("default_included", "=", True)]
            )
            res["section_ids"] = [(6, 0, defaults.ids)]
        return res

    @api.onchange("template_id")
    def _onchange_template_id(self):
        if self.template_id:
            if self.template_id.section_ids:
                self.section_ids = [(6, 0, self.template_id.section_ids.ids)]
            if self.template_id.prompt_extra and not self.extra_instructions:
                self.extra_instructions = self.template_id.prompt_extra

    def action_generate(self):
        self.ensure_one()
        plan = self.plan_id
        if not plan:
            raise UserError(_("No hay plan seleccionado."))
        if not plan.subject_id or not plan.level_id:
            raise UserError(_("El plan debe tener materia y nivel antes de generar."))

        sections = self.section_ids.sorted("sequence")
        service = self.env["lesson.plan.ai.service"]
        results, usage_info = service.generate_sections(
            plan, sections, extra_instructions=self.extra_instructions or None
        )

        results_by_code = {r["code"]: r["content_html"] for r in results}
        now = fields.Datetime.now()
        existing_by_section = {
            line.section_id.id: line for line in plan.section_line_ids
        }

        created, updated = 0, 0
        for section in sections:
            content = results_by_code.get(section.code)
            if not content:
                continue
            line = existing_by_section.get(section.id)
            if line:
                if not self.overwrite_existing and line.content_html:
                    continue
                line.write(
                    {
                        "content_html": content,
                        "is_included": True,
                        "generated_at": now,
                    }
                )
                updated += 1
            else:
                self.env["lesson.plan.section.line"].create(
                    {
                        "plan_id": plan.id,
                        "section_id": section.id,
                        "content_html": content,
                        "is_included": True,
                        "generated_at": now,
                    }
                )
                created += 1

        missing = [s.name for s in sections if s.code not in results_by_code]
        log_line = (
            f"[{datetime.now().isoformat(timespec='seconds')}] "
            f"secciones pedidas={len(sections)} creadas={created} actualizadas={updated} "
            f"faltantes={len(missing)} {usage_info}"
        )
        if missing:
            log_line += " | missing_codes=" + ",".join(missing)

        plan.write(
            {
                "state": "generated",
                "generation_log": (plan.generation_log or "") + log_line + "\n",
            }
        )
        plan.message_post(
            body=_("Plan generado con IA. Secciones: %d creadas, %d actualizadas.")
            % (created, updated)
        )

        return {
            "type": "ir.actions.act_window",
            "res_model": "lesson.plan",
            "res_id": plan.id,
            "view_mode": "form",
            "target": "current",
        }
