from django.urls import path

from .views import (
    CategoryListView,
    MachineDetailView,
    MachineListView,
    ManufacturerListView,
)


urlpatterns = [
    path("machines/", MachineListView.as_view(), name="machine-list"),
    path("machines/<int:pk>/", MachineDetailView.as_view(), name="machine-detail"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("manufacturers/", ManufacturerListView.as_view(), name="manufacturer-list"),
]
