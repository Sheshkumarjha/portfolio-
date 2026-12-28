from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import path
from django.views.decorators.http import require_safe

from config.urls import urlpatterns as original
from showcase.views import resume
from .models import Cover


def serve_resume(request):
    response = resume(request)
    if response.status_code == 200:
        disposition = "inline" if request.GET.get("view") == "1" else "attachment"
        filename = response.get("Content-Disposition", "").partition(";")[2]
        response["Content-Disposition"] = disposition + (";" + filename if filename else "")
    return response


@require_safe
def photo(request, pk):
    image = get_object_or_404(
        Cover.objects.filter(Q(project__published=True) | Q(article__published=True) |
                             Q(certificate__published=True)), pk=pk)
    response = HttpResponse(bytes(image.picture), content_type="image/jpeg")
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "no-cache, must-revalidate"
    return response


urlpatterns = [
    path("resume/", serve_resume),
    path("portfolio/photos/<int:pk>/", photo, name="portfolio_photo"),
    *original,
]


# Edit drawer
from .section_access import SectionLogin, DashboardLogin

urlpatterns = [
    path("edit/administration/", DashboardLogin.as_view(), name="editor-dashboard"),
    path("edit/<slug:key>/", SectionLogin.as_view(), name="editor-login"),
    *urlpatterns,
]
