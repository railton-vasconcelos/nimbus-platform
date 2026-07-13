from django.contrib import admin
from .models import Perfil


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ['nome_completo', 'user', 'role', 'status_analise', 'instituicao', 'created_at']
    list_filter = ['role', 'status_analise', 'instituicao']
    search_fields = ['nome_completo', 'user__email', 'cpf']
    readonly_fields = ['created_at', 'updated_at']
