"""API compatible avec les routes du professeur : /api, /api/get, /api/post."""
from django.conf import settings
from django.db import transaction
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .models import Dht11
from .serializers import DHT11serialize
from .services import traiter_mesure


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def Dlist(request):
    all_data = Dht11.objects.all()[:1000]
    data = DHT11serialize(all_data, many=True).data
    return Response({'data': data})


class Dhtviews(generics.CreateAPIView):
    queryset = Dht11.objects.all()
    serializer_class = DHT11serialize
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        if settings.SENSOR_API_KEY:
            cle = self.request.headers.get('X-Sensor-Key', '')
            if cle != settings.SENSOR_API_KEY:
                raise PermissionDenied('Cle du capteur manquante ou incorrecte.')
        with transaction.atomic():
            mesure = serializer.save(source='http')
            traiter_mesure(mesure)
