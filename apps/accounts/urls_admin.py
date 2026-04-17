from django.urls import path
from .views import PendingOrganizationsView, OrganizationVerifyView, OrganizationRejectView, OrganizationSuspendView

urlpatterns = [
    path('pending/', PendingOrganizationsView.as_view(), name='admin_org_pending'),
    path('<int:id>/verify/', OrganizationVerifyView.as_view(), name='admin_org_verify'),
    path('<int:id>/reject/', OrganizationRejectView.as_view(), name='admin_org_reject'),
    path('<int:id>/suspend/', OrganizationSuspendView.as_view(), name='admin_org_suspend'),
]
