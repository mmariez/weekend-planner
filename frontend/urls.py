from django.urls import path
from .views import home, shared_collection_page

urlpatterns = [
    path("shared/<uuid:token>/", shared_collection_page, name="shared-collection-page"),
    path("", home, name="home"),
]
