from django.urls import path

from . import views

app_name = "customers"

urlpatterns = [
    path("checkin/", views.checkin_view, name="checkin"),
    path("checkin/thank-you/", views.checkin_success_view, name="thank_you"),
    path("qr.png", views.qr_png_view, name="qr_png"),
    path("qr.svg", views.qr_svg_view, name="qr_svg"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("dashboard/records/", views.records_view, name="records"),
    path("dashboard/records/<int:pk>/edit/", views.record_edit_view, name="record_edit"),
    path("dashboard/records/<int:pk>/delete/", views.record_delete_view, name="record_delete"),
    path("dashboard/export/", views.dashboard_export_csv, name="export_csv"),
    path("dashboard/qr-poster/", views.qr_poster_view, name="qr_poster"),
]
