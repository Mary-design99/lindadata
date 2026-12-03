from django.urls import path
from . import views

urlpatterns = [
    path("visitors/", views.visitor_logs),
    path("visitors/<uuid:pk>/legal-hold/", views.toggle_legal_hold),
    path("erase/", views.erase_citizen_data),
    path("investigate/unmask/", views.investigation_unmask),
    path("audit-logs/", views.list_audit_logs),
    path("mpesa/subscribe/", views.initiate_mpesa_subscription),
    path("mpesa/callback/", views.mpesa_callback),
    path("mpesa/status/<str:checkout_id>/", views.mpesa_status),
]
