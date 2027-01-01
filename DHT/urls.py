from django.urls import path
from django.contrib.auth import views as auth_views
from . import api, views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('api/dashboard/', views.dashboard, name='api_dashboard'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('latest/', views.latest_json, name='latest_json'),
    path('api/latest/', views.latest_json, name='api_latest'),
    path('api/status/', views.status_json, name='api_status'),
    path('api/', api.Dlist, name='api_list'),
    path('api/get', api.Dlist, name='json_get'),
    path('api/post', api.Dhtviews.as_view(), name='json_post'),
    path('incidents/', views.incidents, name='incidents'),
    path('incidents/<int:pk>/', views.incident_detail, name='incident_detail'),
    path('incidents/<int:pk>/ack/', views.acquitter, name='ack'),
    path('incidents/<int:pk>/close/', views.cloturer_manuellement, name='close_incident'),
    path('incident/archive/', views.archive, name='archive'),
    path('export/mesures.csv', views.exporter_mesures_csv, name='mesures_csv'),
    path('export/incidents.csv', views.exporter_incidents_csv, name='incidents_csv'),
    path('api/led/', views.commander_led, name='api_led'),
]
