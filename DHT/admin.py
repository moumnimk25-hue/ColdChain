from django.contrib import admin
from .models import CommandeLed, Dht11, Incident, Operateur, ParametresFroid


@admin.register(Dht11)
class Dht11Admin(admin.ModelAdmin):
    list_display = ('id', 'temp', 'hum', 'dt', 'source')
    list_filter = ('source', 'dt')
    ordering = ('-dt',)


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ('id', 'debut', 'fin', 'en_cours', 'temperature_min', 'temperature_max', 'compteur_anomalies', 'ack1', 'ack2', 'ack3')
    list_filter = ('en_cours', 'debut')
    readonly_fields = ('duree', 'compteur_anomalies', 'ack1', 'ack2', 'ack3',
                       'message1', 'message2', 'message3', 'ack1_date', 'ack2_date', 'ack3_date')


@admin.register(Operateur)
class OperateurAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'telephone')
    list_filter = ('role',)


@admin.register(CommandeLed)
class CommandeLedAdmin(admin.ModelAdmin):
    list_display = ('etat', 'date', 'auteur', 'publiee')
    readonly_fields = ('etat', 'date', 'auteur', 'publiee')


@admin.register(ParametresFroid)
class ParametresFroidAdmin(admin.ModelAdmin):
    list_display = ('nom_refrigerateur', 'temperature_min', 'temperature_max', 'interval_minutes')

    def has_add_permission(self, request):
        return not ParametresFroid.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False
