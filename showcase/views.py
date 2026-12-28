from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .forms import ContactForm
from .models import Article, Certificate, Project, Resume
from .notifications import notify_owner


def project_data(project):
    return {"title": project.title, "technologies": project.technologies, "summary": project.summary}


def public_context():
    return {
        "projects": list(Project.objects.filter(published=True)),
        "articles": list(Article.objects.filter(published=True)),
        "certificates": list(Certificate.objects.filter(published=True)),
        "has_resume": Resume.objects.filter(published=True).exists(),
    }


def page(request, form=None, status=200):
    return render(request, "showcase/index.html", {
        **public_context(), "form": form if form is not None else ContactForm(),
        "received": request.session.pop("contact_received", False),
    }, status=status)


@require_GET
def home(request):
    return page(request)


@require_GET
def project_api(request):
    query = request.GET.get("q", "").strip()
    if len(query) > 80:
        return JsonResponse({"error": "Search with 80 characters or fewer."}, status=400)
    rows = []
    for project in Project.objects.filter(published=True):
        row = project_data(project)
        fields = [row["title"], row["summary"], *row["technologies"]]
        if any(query.casefold() in field.casefold() for field in fields):
            rows.append(row)
    return JsonResponse({"count": len(rows), "results": rows}, json_dumps_params={"ensure_ascii": False})


@require_GET
def resume(request):
    item = Resume.objects.filter(published=True).first()
    if item is None:
        raise Http404
    response = HttpResponse(bytes(item.pdf), content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="Shesh_Kumar_Jha_Resume.pdf"'
    response["Cache-Control"] = "no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@require_POST
def contact(request):
    form = ContactForm(request.POST)
    if not form.is_valid():
        return page(request, form, 400)
    key = "portfolio:contact:" + str(request.META.get("REMOTE_ADDR", "unknown"))
    cache.add(key, 0, timeout=600)
    try:
        used = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=600)
        used = 1
    if used > 5:
        form.add_error(None, "Too many messages. Please wait ten minutes or email me directly.")
        return page(request, form, 429)
    entry = form.save()
    notify_owner(entry)
    request.session["contact_received"] = True
    return redirect(reverse("home") + "#contact")

@require_GET
def resume(request):
    item = Resume.objects.filter(published=True).first()

    if item is None:
        raise Http404

    response = HttpResponse(
        bytes(item.pdf),
        content_type="application/pdf"
    )

    mode = (
        "inline"
        if request.GET.get("view") == "1"
        else "attachment"
    )

    response["Content-Disposition"] = (
        f'{mode}; filename="Shesh_Kumar_Jha_Resume.pdf"'
    )

    response["Cache-Control"] = "no-store"
    response["X-Content-Type-Options"] = "nosniff"

    return response