from django.contrib import admin
from django.urls import include, path

from DHT import alertes

urlpatterns = [
    path('alertes/', alertes.alertes, name='alertes'),
    path('bienvenue/', alertes.bienvenue, name='bienvenue'),
    path('admin/', admin.site.urls),
    path('', include('DHT.urls')),
    path('dht/', include(('DHT.urls', 'dht'), namespace='compatibilite')),
]
