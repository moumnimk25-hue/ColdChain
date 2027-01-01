from rest_framework import serializers
from .models import Dht11


class DHT11serialize(serializers.ModelSerializer):
    class Meta:
        model = Dht11
        fields = ['id', 'temp', 'hum', 'dt', 'source']
        read_only_fields = ['id', 'dt', 'source']

    def validate_temp(self, value):
        if not -40 <= value <= 80:
            raise serializers.ValidationError('Temperature hors plage plausible (-40 a 80 °C).')
        return value

    def validate_hum(self, value):
        if not 0 <= value <= 100:
            raise serializers.ValidationError('Humidite entre 0 et 100 % uniquement.')
        return value
