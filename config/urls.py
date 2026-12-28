from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from showcase import views

admin.site.site_header = "Shesh Jha · Portfolio"
admin.site.site_title = "Portfolio admin"
admin.site.index_title = "Content and enquiries"
urlpatterns = [
    path("", views.home, name="home"),
    path("admin/", admin.site.urls),
    path("api/projects/", views.project_api, name="project_api"),
    path("resume/", views.resume, name="resume"),
    path("contact/", views.contact, name="contact"),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
