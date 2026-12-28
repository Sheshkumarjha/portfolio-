from django import template
from django.db.models import Prefetch, prefetch_related_objects
from django.urls import reverse
from ..models import Profile, Experience, Education, Skill, Cover, ExtraSection

register = template.Library()


@register.simple_tag(takes_context=True)
def owner_content(context):
    images = Cover.objects.all()
    if not context.get("offline"):
        images = images.defer("picture")
    for key in ("projects", "articles", "certificates"):
        records = list(context.get(key, []))
        if records:
            prefetch_related_objects(records, Prefetch("portfolio_photo", queryset=images))
    return {"person": Profile.objects.first() or Profile(),
            "jobs": Experience.objects.filter(published=True),
            "schools": Education.objects.filter(published=True),
            "extras": ExtraSection.objects.filter(published=True),
            "groups": Skill.objects.filter(published=True)}


@register.simple_tag(takes_context=True)
def cover_url(context, photo):
    if context.get("offline"):
        return photo.uri
    return reverse("portfolio_photo", args=[photo.pk])
