from django import template
from ..section_access import SECTIONS

register = template.Library()


@register.simple_tag(takes_context=True)
def edit_sections(context):
    user = getattr(context.get("request"), "user", None)
    if user is not None and user.is_active and user.is_staff:
        return [section for section in SECTIONS if section.allowed(user)]
    return SECTIONS
