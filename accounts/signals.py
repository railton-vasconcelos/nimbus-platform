from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Perfil


@receiver(post_save, sender=User)
def create_perfil(sender, instance, created, **kwargs):
    """Cria automaticamente um Perfil vazio quando um User é criado."""
    if created:
        Perfil.objects.get_or_create(user=instance)
