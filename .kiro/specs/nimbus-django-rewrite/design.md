# Design Document: Nimbus Django Rewrite

## Visão Geral

O Nimbus é um sistema de reserva de assentos de ônibus universitário que atende ~60 alunos semanalmente. Esta reescrita substitui a stack Flutter/Supabase por um monolito Django com server-side rendering (SSR), HTMX para interatividade, Tailwind CSS para estilização, SQLite como banco de dados e Caddy como reverse proxy com HTTPS automático.

A arquitetura prioriza simplicidade operacional: um único processo Django serve toda a aplicação, eliminando sincronização cliente-servidor, APIs REST complexas e state management no frontend. O deploy ocorre via Docker Compose em VPS único, com volumes persistidos para banco e uploads.

Decisões técnicas fundamentais:
- **SQLite** — escala adequada para 60 usuários, zero configuração, backup = copiar arquivo
- **Django Auth nativo** — sessões server-side com cookie httpOnly, sem JWT/DRF
- **HTMX** — interatividade via polling e partial renders, sem SPA/framework JS
- **Tailwind CSS via CDN** — simplicidade no dev, sem build step para CSS
- **Roles no modelo Perfil** — campo CharField com choices, sem Django Groups
- **Fuso horário fixo** — America/Fortaleza em TIME_ZONE do settings.py

## Arquitetura

```mermaid
graph TD
    subgraph "Cliente"
        BROWSER[Navegador / WebView Capacitor]
    end

    subgraph "VPS (Docker Compose)"
        CADDY[Caddy - Reverse Proxy + HTTPS]
        DJANGO[Django + Gunicorn - workers=3]
        SQLITE[(SQLite - ./data/db.sqlite3)]
        UPLOADS[(Uploads - ./data/uploads/)]
        STATIC[(Static Files - collectstatic)]
    end

    BROWSER -->|HTTPS| CADDY
    CADDY -->|proxy_pass :8000| DJANGO
    CADDY -->|serve direto| STATIC
    DJANGO -->|read/write| SQLITE
    DJANGO -->|read/write| UPLOADS
```

### Fluxo de Request

```mermaid
sequenceDiagram
    participant B as Browser/HTMX
    participant C as Caddy
    participant M as Middleware Stack
    participant V as View
    participant DB as SQLite

    B->>C: GET/POST (HTTPS)
    C->>M: proxy_pass
    M->>M: SessionMiddleware
    M->>M: AuthenticationMiddleware
    M->>M: ProfileCompletionMiddleware
    M->>M: RoleAccessMiddleware
    M->>V: Request autorizado
    V->>DB: Query/ORM
    DB-->>V: Dados
    V-->>B: HTML completo ou fragmento HTMX
```

## Estrutura de Django Apps

O projeto é organizado em 5 apps Django com responsabilidades bem definidas:

| App | Responsabilidade |
|-----|-----------------|
| `accounts` | Autenticação, registro, recuperação de senha, perfil, onboarding |
| `core` | Inscrição, janela de tempo, fila, passageiros, status em tempo real |
| `attendance` | Chamada, registro de presença, faltas, punições |
| `admin_panel` | Painel administrativo, configurações, gestão de roles, rotas, reset semestral |
| `informes` | Publicação e leitura de informes, controle de leitura |

### Projeto Django

```
nimbus/                          # Diretório raiz do projeto
├── manage.py
├── requirements.txt
├── Makefile
├── Dockerfile
├── docker-compose.yml
├── Caddyfile
├── .env.example
├── README.md
├── nimbus/                      # Package de configuração Django
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/
│   ├── __init__.py
│   ├── models.py               # Perfil
│   ├── views.py                # Login, registro, perfil, onboarding
│   ├── forms.py                # RegisterForm, ProfileForm, LoginForm
│   ├── middleware.py           # ProfileCompletionMiddleware, RoleAccessMiddleware
│   ├── urls.py
│   ├── admin.py
│   ├── decorators.py           # role_required, approved_required
│   ├── validators.py           # CPF validator, file validators
│   └── templates/accounts/
│       ├── login.html
│       ├── register.html
│       ├── password_reset.html
│       ├── profile.html
│       ├── onboarding.html
│       └── awaiting_review.html
├── core/
│   ├── __init__.py
│   ├── models.py               # ConfiguracaoOnibus, PontoEmbarque, Inscricao
│   ├── views.py                # Dashboard, inscrição, lista passageiros
│   ├── forms.py                # InscricaoForm
│   ├── services.py             # TimeWindowEngine, QueueService
│   ├── urls.py
│   ├── admin.py
│   └── templates/core/
│       ├── dashboard.html
│       ├── partials/
│       │   ├── status_panel.html
│       │   ├── countdown.html
│       │   └── passenger_list.html
│       ├── inscricao_form.html
│       └── passageiros.html
├── attendance/
│   ├── __init__.py
│   ├── models.py               # Chamada, Falta, Punicao
│   ├── views.py                # Tela de chamada, consolidação
│   ├── services.py             # PunishmentEngine
│   ├── urls.py
│   ├── admin.py
│   └── templates/attendance/
│       ├── chamada.html
│       └── partials/
│           ├── passenger_row.html
│           └── counters.html
├── admin_panel/
│   ├── __init__.py
│   ├── models.py               # AuditLog
│   ├── views.py                # Config, roles, rotas, reset semestral, cadastros
│   ├── forms.py                # ConfigForm, PontoEmbarqueForm
│   ├── urls.py
│   ├── admin.py
│   └── templates/admin_panel/
│       ├── dashboard.html
│       ├── config.html
│       ├── cadastros.html
│       ├── roles.html
│       ├── rotas.html
│       └── reset_semestre.html
├── informes/
│   ├── __init__.py
│   ├── models.py               # Informe, InformeRead
│   ├── views.py
│   ├── forms.py
│   ├── urls.py
│   └── templates/informes/
│       ├── list.html
│       └── partials/
│           └── informe_card.html
├── templates/
│   ├── base.html               # Layout base com Tailwind, HTMX, nav
│   ├── components/
│   │   ├── navbar_bottom.html
│   │   ├── toast.html
│   │   └── modal.html
│   └── 403.html
├── static/
│   ├── js/
│   │   ├── htmx.min.js
│   │   └── sw.js              # Service Worker
│   ├── css/
│   │   └── custom.css         # Overrides mínimos
│   └── manifest.json          # PWA manifest
└── data/                       # Volume persistido (não versionado)
    ├── db.sqlite3
    └── uploads/
```

## Data Models

### App: accounts

```python
from django.db import models
from django.contrib.auth.models import User
import uuid


class Perfil(models.Model):
    """Perfil estendido do usuário com dados acadêmicos e controle de acesso."""

    class Role(models.TextChoices):
        ESTUDANTE = 'estudante', 'Estudante'
        CHAMADA = 'chamada', 'Chamada'
        ADMIN = 'admin', 'Administrador'

    class StatusAnalise(models.TextChoices):
        INCOMPLETO = 'incompleto', 'Incompleto'
        PENDENTE = 'pendente', 'Pendente'
        APROVADO = 'aprovado', 'Aprovado'
        REPROVADO = 'reprovado', 'Reprovado'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.ESTUDANTE)
    status_analise = models.CharField(
        max_length=11, choices=StatusAnalise.choices, default=StatusAnalise.INCOMPLETO
    )

    # Dados pessoais
    nome_completo = models.CharField(max_length=150, blank=True)
    cpf = models.CharField(max_length=11, unique=True, blank=True, null=True)

    # Dados acadêmicos
    instituicao = models.CharField(max_length=200, blank=True)
    curso = models.CharField(max_length=200, blank=True)
    ano_ingresso = models.PositiveIntegerField(null=True, blank=True)
    ano_formatura = models.PositiveIntegerField(null=True, blank=True)

    # Documentos (caminhos relativos em ./data/uploads/)
    rg_url = models.CharField(max_length=500, blank=True)
    matricula_url = models.CharField(max_length=500, blank=True)

    # Rejeição
    motivo_rejeicao = models.TextField(blank=True)

    # Push notifications
    push_subscription = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Perfil'
        verbose_name_plural = 'Perfis'

    def __str__(self):
        return self.nome_completo or self.user.email

    @property
    def is_complete(self):
        """Verifica se todos os campos obrigatórios estão preenchidos."""
        return all([
            self.nome_completo,
            self.cpf,
            self.instituicao,
            self.curso,
            self.ano_ingresso,
            self.ano_formatura,
            self.rg_url,
            self.matricula_url,
        ])

    @property
    def cpf_mascarado(self):
        """Retorna CPF no formato ***.XXX.XXX-** (6 dígitos centrais visíveis)."""
        if not self.cpf or len(self.cpf) != 11:
            return ''
        return f'***.{self.cpf[3:6]}.{self.cpf[6:9]}-**'
```

### App: core

```python
from django.db import models


class ConfiguracaoOnibus(models.Model):
    """Singleton — configurações globais do ônibus e janela de inscrição."""

    capacidade = models.PositiveIntegerField(default=40)
    horario_ida = models.TimeField(help_text="Horário de partida IDA")
    horario_volta = models.TimeField(help_text="Horário de partida VOLTA")

    # Janela de inscrição (recorrência semanal)
    dia_abertura = models.PositiveSmallIntegerField(
        help_text="1=segunda ... 7=domingo"
    )
    hora_abertura = models.TimeField()
    dia_fechamento = models.PositiveSmallIntegerField(
        help_text="1=segunda ... 7=domingo"
    )
    hora_fechamento = models.TimeField()

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuração do Ônibus'
        verbose_name_plural = 'Configurações do Ônibus'

    def save(self, *args, **kwargs):
        # Garante singleton: sempre usa pk=1
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        """Carrega singleton ou retorna None se não configurado."""
        return cls.objects.filter(pk=1).first()


class PontoEmbarque(models.Model):
    """Ponto de embarque/desembarque gerenciado pelo admin."""

    class Trecho(models.TextChoices):
        IDA = 'ida', 'IDA'
        VOLTA = 'volta', 'VOLTA'
        AMBOS = 'ambos', 'Ambos'

    nome = models.CharField(max_length=100)
    trecho = models.CharField(max_length=5, choices=Trecho.choices)
    ordem = models.PositiveIntegerField(default=0)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ['ordem', 'nome']
        unique_together = [('nome', 'trecho')]
        verbose_name = 'Ponto de Embarque'
        verbose_name_plural = 'Pontos de Embarque'

    def __str__(self):
        return f'{self.nome} ({self.get_trecho_display()})'

    @classmethod
    def ativos_ida(cls):
        return cls.objects.filter(
            ativo=True, trecho__in=[cls.Trecho.IDA, cls.Trecho.AMBOS]
        )

    @classmethod
    def ativos_volta(cls):
        return cls.objects.filter(
            ativo=True, trecho__in=[cls.Trecho.VOLTA, cls.Trecho.AMBOS]
        )


class Inscricao(models.Model):
    """Inscrição semanal do aluno no ônibus."""

    class Status(models.TextChoices):
        CONFIRMADO = 'confirmado', 'Confirmado'
        LISTA_ESPERA = 'lista_espera', 'Lista de Espera'

    perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.CASCADE, related_name='inscricoes'
    )

    # Pontos selecionados (null = não vai nesse trecho)
    ponto_ida = models.ForeignKey(
        PontoEmbarque, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='inscricoes_ida'
    )
    ponto_volta = models.ForeignKey(
        PontoEmbarque, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='inscricoes_volta'
    )

    # Status por trecho
    status_ida = models.CharField(
        max_length=12, choices=Status.choices, blank=True
    )
    status_volta = models.CharField(
        max_length=12, choices=Status.choices, blank=True
    )

    # Timestamps de ordem de chegada por trecho
    ordem_chegada_ida = models.DateTimeField(null=True, blank=True)
    ordem_chegada_volta = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Inscrição'
        verbose_name_plural = 'Inscrições'
        # Cada perfil só tem uma inscrição por rodada
        constraints = [
            models.UniqueConstraint(
                fields=['perfil'], name='unique_inscricao_por_perfil'
            )
        ]

    def __str__(self):
        return f'{self.perfil} - IDA:{self.status_ida} VOLTA:{self.status_volta}'
```

### App: attendance

```python
from django.db import models
from django.utils import timezone
from datetime import timedelta


class Chamada(models.Model):
    """Registro individual de presença no embarque."""

    class Trecho(models.TextChoices):
        IDA = 'ida', 'IDA'
        VOLTA = 'volta', 'VOLTA'

    perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.CASCADE, related_name='chamadas'
    )
    trecho = models.CharField(max_length=5, choices=Trecho.choices)
    presente = models.BooleanField(default=False)
    registrado_por = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, related_name='chamadas_registradas'
    )
    timestamp = models.DateTimeField(auto_now=True)

    # Controle de consolidação
    consolidada = models.BooleanField(default=False)
    consolidada_em = models.DateTimeField(null=True, blank=True)
    consolidada_por = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='consolidacoes'
    )

    class Meta:
        verbose_name = 'Chamada'
        verbose_name_plural = 'Chamadas'
        unique_together = [('perfil', 'trecho')]

    def __str__(self):
        status = '✓' if self.presente else '✗'
        return f'{self.perfil} [{self.trecho}] {status}'


class Falta(models.Model):
    """Registro de ausência do aluno após consolidação da chamada."""

    perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.CASCADE, related_name='faltas'
    )
    trecho = models.CharField(max_length=5, choices=Chamada.Trecho.choices)
    data_falta = models.DateField()
    data_expiracao = models.DateField(
        help_text="data_falta + 30 dias"
    )
    consumida_por_punicao = models.BooleanField(
        default=False,
        help_text="True se esta falta já foi contabilizada em uma punição"
    )

    # Auditoria de remoção manual
    removida = models.BooleanField(default=False)
    removida_por = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='faltas_removidas'
    )
    motivo_remocao = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Falta'
        verbose_name_plural = 'Faltas'

    def save(self, *args, **kwargs):
        if not self.data_expiracao:
            self.data_expiracao = self.data_falta + timedelta(days=30)
        super().save(*args, **kwargs)

    @property
    def is_ativa(self):
        """Falta é ativa se não expirou, não foi consumida e não foi removida."""
        today = timezone.localdate()
        return (
            today <= self.data_expiracao
            and not self.consumida_por_punicao
            and not self.removida
        )


class Punicao(models.Model):
    """Bloqueio temporário de 7 dias por acúmulo de 3 faltas."""

    perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.CASCADE, related_name='punicoes'
    )
    data_inicio = models.DateField()
    data_fim = models.DateField(help_text="data_inicio + 7 dias")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Punição'
        verbose_name_plural = 'Punições'

    def save(self, *args, **kwargs):
        if not self.data_fim:
            self.data_fim = self.data_inicio + timedelta(days=7)
        super().save(*args, **kwargs)

    @property
    def is_ativa(self):
        return timezone.localdate() <= self.data_fim
```

### App: admin_panel

```python
from django.db import models


class AuditLog(models.Model):
    """Log de auditoria para ações administrativas."""

    class Acao(models.TextChoices):
        CONFIG_ALTERADA = 'config_alterada', 'Configuração Alterada'
        ROLE_ALTERADO = 'role_alterado', 'Role Alterado'
        CADASTRO_APROVADO = 'cadastro_aprovado', 'Cadastro Aprovado'
        CADASTRO_REPROVADO = 'cadastro_reprovado', 'Cadastro Reprovado'
        RESET_SEMESTRAL = 'reset_semestral', 'Reset Semestral'
        FALTA_REMOVIDA = 'falta_removida', 'Falta Removida'
        PONTO_CRIADO = 'ponto_criado', 'Ponto Criado'
        PONTO_EDITADO = 'ponto_editado', 'Ponto Editado'
        PONTO_DESATIVADO = 'ponto_desativado', 'Ponto Desativado'

    executor = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, related_name='audit_logs'
    )
    acao = models.CharField(max_length=20, choices=Acao.choices)
    descricao = models.TextField(help_text="Detalhes: valor anterior → novo")
    alvo_perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='audit_logs_alvo'
    )
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Log de Auditoria'
        verbose_name_plural = 'Logs de Auditoria'
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.executor} → {self.acao} ({self.timestamp:%d/%m %H:%M})'
```

### App: informes

```python
from django.db import models


class Informe(models.Model):
    """Comunicado publicado pelo administrador."""

    titulo = models.CharField(max_length=200)
    conteudo = models.TextField()
    publicado_em = models.DateTimeField(auto_now_add=True)
    ativo = models.BooleanField(default=True)  # soft-delete
    autor = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, related_name='informes_criados'
    )

    class Meta:
        verbose_name = 'Informe'
        verbose_name_plural = 'Informes'
        ordering = ['-publicado_em']

    def __str__(self):
        return self.titulo


class InformeRead(models.Model):
    """Controle de leitura de informes por aluno."""

    perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.CASCADE, related_name='informes_lidos'
    )
    informe = models.ForeignKey(
        Informe, on_delete=models.CASCADE, related_name='leituras'
    )
    lido_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('perfil', 'informe')]
        verbose_name = 'Leitura de Informe'
```

## Estrutura de URLs

### urls.py principal (nimbus/urls.py)

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    # Django admin técnico (apenas superuser)
    path('django-admin/', admin.site.urls),

    # Apps
    path('', include('core.urls')),
    path('conta/', include('accounts.urls')),
    path('chamada/', include('attendance.urls')),
    path('admin-painel/', include('admin_panel.urls')),
    path('informes/', include('informes.urls')),
]
```

### accounts/urls.py

```python
urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('registro/', RegisterView.as_view(), name='register'),
    path('completar-perfil/', OnboardingView.as_view(), name='onboarding'),
    path('aguardando-analise/', AwaitingReviewView.as_view(), name='awaiting_review'),
    path('reprovado/', RejectedView.as_view(), name='rejected'),
    path('perfil/', ProfileView.as_view(), name='profile'),
    path('perfil/editar/', ProfileEditView.as_view(), name='profile_edit'),

    # Recuperação de senha (Django built-in com templates customizados)
    path('senha/', include('django.contrib.auth.urls')),

    # Documento protegido
    path('documento/<str:filename>/', ServeDocumentView.as_view(), name='serve_document'),
]
```

### core/urls.py

```python
urlpatterns = [
    # Dashboard principal (tela inicial do aluno)
    path('', DashboardView.as_view(), name='dashboard'),

    # Inscrição
    path('inscricao/', InscricaoView.as_view(), name='inscricao'),
    path('inscricao/cancelar/<str:trecho>/', CancelTrechoView.as_view(), name='cancel_trecho'),

    # Lista de passageiros
    path('passageiros/', PassageirosView.as_view(), name='passageiros'),

    # Endpoints HTMX (fragmentos parciais)
    path('htmx/status-panel/', StatusPanelFragment.as_view(), name='htmx_status_panel'),
    path('htmx/passageiros-list/', PassageirosListFragment.as_view(), name='htmx_passageiros'),
    path('htmx/countdown/', CountdownFragment.as_view(), name='htmx_countdown'),
]
```

### attendance/urls.py

```python
urlpatterns = [
    path('', ChamadaView.as_view(), name='chamada'),
    path('marcar/<int:perfil_id>/<str:trecho>/', MarcarPresencaView.as_view(), name='marcar_presenca'),
    path('consolidar/<str:trecho>/', ConsolidarChamadaView.as_view(), name='consolidar'),

    # HTMX fragments
    path('htmx/lista/<str:trecho>/', ChamadaListFragment.as_view(), name='htmx_chamada_list'),
    path('htmx/counters/<str:trecho>/', ChamadaCountersFragment.as_view(), name='htmx_chamada_counters'),
]
```

### admin_panel/urls.py

```python
urlpatterns = [
    path('', AdminDashboardView.as_view(), name='admin_dashboard'),

    # Configurações do ônibus
    path('config/', ConfigView.as_view(), name='admin_config'),

    # Gestão de cadastros
    path('cadastros/', CadastrosListView.as_view(), name='admin_cadastros'),
    path('cadastros/<int:perfil_id>/', CadastroDetailView.as_view(), name='admin_cadastro_detail'),
    path('cadastros/<int:perfil_id>/aprovar/', AprovarCadastroView.as_view(), name='admin_aprovar'),
    path('cadastros/<int:perfil_id>/rejeitar/', RejeitarCadastroView.as_view(), name='admin_rejeitar'),

    # Gestão de roles
    path('roles/', RolesView.as_view(), name='admin_roles'),
    path('roles/<int:perfil_id>/alterar/', AlterarRoleView.as_view(), name='admin_alterar_role'),

    # Gestão de rotas/pontos
    path('rotas/', RotasView.as_view(), name='admin_rotas'),
    path('rotas/adicionar/', AdicionarPontoView.as_view(), name='admin_add_ponto'),
    path('rotas/<int:ponto_id>/editar/', EditarPontoView.as_view(), name='admin_edit_ponto'),
    path('rotas/<int:ponto_id>/desativar/', DesativarPontoView.as_view(), name='admin_desativar_ponto'),
    path('rotas/reordenar/', ReordenarPontosView.as_view(), name='admin_reordenar'),

    # Reset semestral
    path('reset-semestre/', ResetSemestreView.as_view(), name='admin_reset_semestre'),

    # Faltas e punições
    path('faltas/<int:perfil_id>/', FaltasHistoricoView.as_view(), name='admin_faltas'),
    path('faltas/<int:falta_id>/remover/', RemoverFaltaView.as_view(), name='admin_remover_falta'),

    # HTMX fragments
    path('htmx/cadastros/', CadastrosSearchFragment.as_view(), name='htmx_cadastros_search'),
    path('htmx/roles/', RolesSearchFragment.as_view(), name='htmx_roles_search'),
]
```

### informes/urls.py

```python
urlpatterns = [
    path('', InformesListView.as_view(), name='informes_list'),
    path('criar/', InformeCriarView.as_view(), name='informe_criar'),
    path('<int:pk>/excluir/', InformeExcluirView.as_view(), name='informe_excluir'),

    # HTMX
    path('htmx/badge/', InformeBadgeFragment.as_view(), name='htmx_informe_badge'),
]
```

## Views & Templates

### Hierarquia de Templates

Todas as páginas estendem `base.html` que contém:
- Meta tags para PWA (`<meta name="theme-color">`, link para manifest.json)
- Tailwind CSS via CDN (`<script src="https://cdn.tailwindcss.com">`)
- HTMX (`<script src="/static/js/htmx.min.js">`)
- CSRF token meta tag para HTMX: `<meta name="csrf-token" content="{{ csrf_token }}">`
- Navbar inferior (mobile) ou lateral (desktop)
- Container para toasts/notificações

### Views Principais

| View | Método | Responsabilidade |
|------|--------|-----------------|
| `DashboardView` | GET | Renderiza painel com status, contagem regressiva ou formulário de inscrição |
| `InscricaoView` | GET/POST | Formulário de seleção de pontos IDA/VOLTA com lógica de fila |
| `PassageirosView` | GET | Lista de passageiros confirmados com abas IDA/VOLTA |
| `ChamadaView` | GET | Lista de chamada com checkboxes e filtros |
| `MarcarPresencaView` | POST | Toggle de presença via HTMX (retorna checkbox atualizado) |
| `ConsolidarChamadaView` | POST | Finaliza chamada, atribui faltas, verifica punição |
| `OnboardingView` | GET/POST | Formulário multi-campo com upload de documentos |
| `ConfigView` | GET/POST | Formulário de configuração do ônibus (admin) |
| `CadastrosListView` | GET | Lista paginada de cadastros com filtros por status |

### Fragmentos HTMX

Endpoints que retornam HTML parcial (sem `base.html`):

```python
class StatusPanelFragment(LoginRequiredMixin, View):
    """Fragmento leve atualizado a cada 3s via polling."""

    def get(self, request):
        config = ConfiguracaoOnibus.load()
        inscricao = Inscricao.objects.filter(perfil=request.user.perfil).first()
        context = {
            'config': config,
            'inscricao': inscricao,
            'confirmados_ida': Inscricao.objects.filter(status_ida='confirmado').count(),
            'confirmados_volta': Inscricao.objects.filter(status_volta='confirmado').count(),
            'espera_ida': Inscricao.objects.filter(status_ida='lista_espera').count(),
            'espera_volta': Inscricao.objects.filter(status_volta='lista_espera').count(),
            'janela_aberta': TimeWindowEngine.is_open(),
        }
        return render(request, 'core/partials/status_panel.html', context)
```

## Middleware

### ProfileCompletionMiddleware

```python
from django.shortcuts import redirect
from django.urls import reverse


class ProfileCompletionMiddleware:
    """
    Redireciona usuários autenticados para o fluxo correto baseado no
    status do perfil. Avalia em cada request (exceto URLs permitidas).
    """

    ALLOWED_URLS = [
        '/conta/logout/',
        '/conta/completar-perfil/',
        '/conta/aguardando-analise/',
        '/conta/reprovado/',
        '/conta/documento/',
        '/static/',
        '/django-admin/',
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            return self.get_response(request)

        # Pula URLs permitidas
        if any(request.path.startswith(url) for url in self.ALLOWED_URLS):
            return self.get_response(request)

        perfil = getattr(request.user, 'perfil', None)
        if not perfil:
            return redirect('onboarding')

        if not perfil.is_complete:
            return redirect('onboarding')

        if perfil.status_analise == 'pendente':
            return redirect('awaiting_review')

        if perfil.status_analise == 'reprovado':
            return redirect('rejected')

        if perfil.status_analise == 'incompleto':
            return redirect('onboarding')

        return self.get_response(request)
```

### RoleAccessMiddleware

```python
from django.http import HttpResponseForbidden


class RoleAccessMiddleware:
    """
    Controle de acesso por role baseado no prefixo da URL.
    - /admin-painel/* → requer role='admin'
    - /chamada/* → requer role='admin' ou role='chamada'
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            return self.get_response(request)

        perfil = getattr(request.user, 'perfil', None)
        if not perfil:
            return self.get_response(request)

        path = request.path

        if path.startswith('/admin-painel/'):
            if perfil.role != 'admin':
                return HttpResponseForbidden(
                    render_to_string('403.html', request=request)
                )

        if path.startswith('/chamada/'):
            if perfil.role not in ('admin', 'chamada'):
                return HttpResponseForbidden(
                    render_to_string('403.html', request=request)
                )

        return self.get_response(request)
```

### RateLimitMiddleware

```python
from django.core.cache import cache
from django.http import HttpResponse


class RateLimitMiddleware:
    """
    Rate limiting simples baseado em IP usando cache framework do Django.
    - Login: 5 tentativas / 15 min
    - Password reset: 3 tentativas / 15 min
    """

    LIMITS = {
        '/conta/login/': {'max': 5, 'window': 900},
        '/conta/senha/reset/': {'max': 3, 'window': 900},
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method != 'POST':
            return self.get_response(request)

        for path_prefix, config in self.LIMITS.items():
            if request.path.startswith(path_prefix):
                ip = self._get_client_ip(request)
                cache_key = f'ratelimit:{path_prefix}:{ip}'
                attempts = cache.get(cache_key, 0)

                if attempts >= config['max']:
                    return HttpResponse(
                        'Muitas tentativas. Tente novamente mais tarde.',
                        status=429
                    )

                cache.set(cache_key, attempts + 1, config['window'])
                break

        return self.get_response(request)

    def _get_client_ip(self, request):
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded:
            return x_forwarded.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')
```

## Lógica de Negócio

### TimeWindowEngine (core/services.py)

Motor de avaliação da janela de inscrição — toda lógica de tempo é server-authoritative.

```python
from django.utils import timezone
from datetime import timedelta
from .models import ConfiguracaoOnibus


class TimeWindowEngine:
    """
    Avalia se a janela de inscrição está aberta com base na configuração
    singleton e no horário atual do servidor (America/Fortaleza).
    """

    @classmethod
    def is_open(cls) -> bool:
        """Retorna True se a janela de inscrição está aberta agora."""
        config = ConfiguracaoOnibus.load()
        if not config:
            return False

        now = timezone.localtime()  # America/Fortaleza
        current_weekday = now.isoweekday()  # 1=seg ... 7=dom
        current_time = now.time()

        open_day = config.dia_abertura
        open_time = config.hora_abertura
        close_day = config.dia_fechamento
        close_time = config.hora_fechamento

        # Caso normal: abertura e fechamento na mesma semana (ex: seg 8h → sex 18h)
        if (open_day, open_time) < (close_day, close_time):
            after_open = (
                (current_weekday > open_day)
                or (current_weekday == open_day and current_time >= open_time)
            )
            before_close = (
                (current_weekday < close_day)
                or (current_weekday == close_day and current_time < close_time)
            )
            return after_open and before_close

        # Caso wrap-around: fechamento na semana seguinte (ex: dom 18h → seg 12h)
        else:
            after_open = (
                (current_weekday > open_day)
                or (current_weekday == open_day and current_time >= open_time)
            )
            before_close = (
                (current_weekday < close_day)
                or (current_weekday == close_day and current_time < close_time)
            )
            return after_open or before_close

    @classmethod
    def next_opening(cls):
        """Calcula datetime da próxima abertura para contagem regressiva."""
        config = ConfiguracaoOnibus.load()
        if not config:
            return None

        now = timezone.localtime()
        current_weekday = now.isoweekday()
        days_until_open = (config.dia_abertura - current_weekday) % 7

        if days_until_open == 0 and now.time() >= config.hora_abertura:
            days_until_open = 7  # Próxima semana

        next_open = now.replace(
            hour=config.hora_abertura.hour,
            minute=config.hora_abertura.minute,
            second=0, microsecond=0
        ) + timedelta(days=days_until_open)

        return next_open
```

### QueueService (core/services.py)

Gerencia fila de espera e promoção automática de vagas.

```python
from django.db import transaction
from django.db.models import F
from .models import Inscricao, ConfiguracaoOnibus


class QueueService:
    """
    Serviço de fila: determina status (confirmado/lista_espera) e
    promove automaticamente quando vagas são liberadas.
    """

    @classmethod
    def get_confirmed_count(cls, trecho: str) -> int:
        """Conta inscrições confirmadas em um trecho."""
        field = f'status_{trecho}'
        return Inscricao.objects.filter(**{field: 'confirmado'}).count()

    @classmethod
    def get_wait_position(cls, inscricao, trecho: str) -> int:
        """Retorna posição na fila de espera (1-indexed)."""
        field_status = f'status_{trecho}'
        field_ordem = f'ordem_chegada_{trecho}'
        ordem = getattr(inscricao, field_ordem)

        if not ordem:
            return 0

        return Inscricao.objects.filter(
            **{field_status: 'lista_espera', f'{field_ordem}__lt': ordem}
        ).count() + 1

    @classmethod
    @transaction.atomic
    def assign_status(cls, inscricao, trecho: str):
        """
        Atribui status para um trecho baseado na capacidade.
        Deve ser chamado dentro de transação com select_for_update.
        """
        config = ConfiguracaoOnibus.load()
        if not config:
            return

        confirmed = cls.get_confirmed_count(trecho)
        field_status = f'status_{trecho}'

        if confirmed < config.capacidade:
            setattr(inscricao, field_status, 'confirmado')
        else:
            setattr(inscricao, field_status, 'lista_espera')

        inscricao.save(update_fields=[field_status])

    @classmethod
    @transaction.atomic
    def promote_next(cls, trecho: str):
        """
        Promove o primeiro da fila de espera para confirmado.
        Chamado quando alguém cancela ou capacidade aumenta.
        """
        config = ConfiguracaoOnibus.load()
        if not config:
            return

        confirmed = cls.get_confirmed_count(trecho)
        if confirmed >= config.capacidade:
            return

        field_status = f'status_{trecho}'
        field_ordem = f'ordem_chegada_{trecho}'

        # Primeiro da fila (menor timestamp)
        next_in_line = (
            Inscricao.objects
            .select_for_update()
            .filter(**{field_status: 'lista_espera'})
            .order_by(field_ordem, 'id')
            .first()
        )

        if next_in_line:
            setattr(next_in_line, field_status, 'confirmado')
            next_in_line.save(update_fields=[field_status])

    @classmethod
    @transaction.atomic
    def demote_excess(cls, trecho: str):
        """
        Rebaixa excedentes quando capacidade é reduzida.
        Últimos por ordem_chegada são movidos para lista_espera.
        """
        config = ConfiguracaoOnibus.load()
        if not config:
            return

        field_status = f'status_{trecho}'
        field_ordem = f'ordem_chegada_{trecho}'

        confirmed = (
            Inscricao.objects
            .select_for_update()
            .filter(**{field_status: 'confirmado'})
            .order_by(field_ordem, 'id')
        )

        excess_count = confirmed.count() - config.capacidade
        if excess_count <= 0:
            return

        # Últimos confirmados (maior timestamp = menor prioridade)
        to_demote = confirmed.order_by(f'-{field_ordem}', '-id')[:excess_count]
        for inscricao in to_demote:
            setattr(inscricao, field_status, 'lista_espera')
            inscricao.save(update_fields=[field_status])
```

### PunishmentEngine (attendance/services.py)

Sistema de faltas e punições automáticas.

```python
from django.utils import timezone
from django.db import transaction
from datetime import timedelta
from .models import Falta, Punicao


class PunishmentEngine:
    """
    Motor de punição: verifica faltas ativas e aplica bloqueio de 7 dias
    quando acumula 3 faltas em janela de 30 dias.
    """

    FALTAS_PARA_PUNICAO = 3
    DIAS_PUNICAO = 7
    DIAS_EXPIRACAO_FALTA = 30

    @classmethod
    def get_faltas_ativas(cls, perfil):
        """Retorna queryset de faltas ativas (não expiradas, não consumidas, não removidas)."""
        today = timezone.localdate()
        return Falta.objects.filter(
            perfil=perfil,
            data_expiracao__gte=today,
            consumida_por_punicao=False,
            removida=False,
        )

    @classmethod
    def get_punicao_ativa(cls, perfil):
        """Retorna punição ativa ou None."""
        today = timezone.localdate()
        return Punicao.objects.filter(
            perfil=perfil,
            data_fim__gte=today,
        ).first()

    @classmethod
    def is_punido(cls, perfil) -> bool:
        """Verifica se aluno está atualmente punido."""
        return cls.get_punicao_ativa(perfil) is not None

    @classmethod
    @transaction.atomic
    def registrar_falta(cls, perfil, trecho: str):
        """
        Registra uma falta e verifica se atingiu threshold para punição.
        Chamado pela consolidação da chamada.
        """
        today = timezone.localdate()

        falta = Falta.objects.create(
            perfil=perfil,
            trecho=trecho,
            data_falta=today,
            data_expiracao=today + timedelta(days=cls.DIAS_EXPIRACAO_FALTA),
        )

        # Verifica se atingiu 3 faltas ativas
        faltas_ativas = cls.get_faltas_ativas(perfil)
        if faltas_ativas.count() >= cls.FALTAS_PARA_PUNICAO:
            cls._aplicar_punicao(perfil, faltas_ativas)

        return falta

    @classmethod
    def _aplicar_punicao(cls, perfil, faltas_ativas):
        """Aplica punição de 7 dias e consome as 3 faltas."""
        today = timezone.localdate()

        # Cria punição
        Punicao.objects.create(
            perfil=perfil,
            data_inicio=today,
            data_fim=today + timedelta(days=cls.DIAS_PUNICAO),
        )

        # Consome as faltas (zera contador)
        faltas_ativas.update(consumida_por_punicao=True)
```

## Integração HTMX

### Configuração Global

O CSRF token é disponibilizado para todos os requests HTMX via configuração no `base.html`:

```html
<!-- base.html -->
<head>
    <meta name="htmx-config" content='{"defaultSwapStyle":"innerHTML"}'>
</head>
<body hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>
    <!-- conteúdo -->
</body>
```

### Padrões de Uso

#### 1. Polling — Painel de Status (a cada 3s)

```html
<!-- core/partials/status_panel.html é o fragmento retornado -->
<div id="status-panel"
     hx-get="{% url 'htmx_status_panel' %}"
     hx-trigger="every 3s"
     hx-swap="innerHTML">
    <!-- Conteúdo renderizado server-side -->
    <div class="flex justify-between">
        <span class="text-emerald-400">IDA: {{ confirmados_ida }}/{{ capacidade }}</span>
        <span class="text-emerald-400">VOLTA: {{ confirmados_volta }}/{{ capacidade }}</span>
    </div>
    {% if inscricao %}
        <div class="mt-2">
            {% if inscricao.status_ida == 'confirmado' %}
                <span class="badge bg-emerald-600">✓ Confirmado IDA</span>
            {% elif inscricao.status_ida == 'lista_espera' %}
                <span class="badge bg-yellow-600">⏳ Fila IDA #{{ posicao_ida }}</span>
            {% endif %}
        </div>
    {% endif %}
</div>
```

#### 2. Abas sem recarregar — Lista de Passageiros

```html
<div class="flex gap-2 mb-4">
    <button hx-get="{% url 'htmx_passageiros' %}?trecho=ida"
            hx-target="#passageiros-content"
            hx-trigger="click"
            class="tab-btn active">
        IDA ({{ total_ida }})
    </button>
    <button hx-get="{% url 'htmx_passageiros' %}?trecho=volta"
            hx-target="#passageiros-content"
            hx-trigger="click"
            class="tab-btn">
        VOLTA ({{ total_volta }})
    </button>
</div>
<div id="passageiros-content">
    {% include 'core/partials/passenger_list.html' %}
</div>
```

#### 3. Busca com debounce — Filtro de passageiros

```html
<input type="text"
       name="q"
       placeholder="Buscar por nome..."
       hx-get="{% url 'htmx_passageiros' %}"
       hx-target="#passageiros-content"
       hx-trigger="keyup changed delay:300ms"
       hx-include="[name='trecho']"
       class="w-full bg-zinc-700 rounded px-3 py-2 text-zinc-100">
```

#### 4. Toggle imediato — Checkbox de presença na chamada

```html
<div id="row-{{ passageiro.id }}" class="flex items-center justify-between py-2">
    <span>{{ passageiro.nome_completo }}</span>
    <input type="checkbox"
           {% if passageiro.presente %}checked{% endif %}
           hx-post="{% url 'marcar_presenca' passageiro.id trecho %}"
           hx-target="#row-{{ passageiro.id }}"
           hx-swap="outerHTML"
           class="w-5 h-5 accent-emerald-500">
</div>
```

#### 5. Formulário inline — Adicionar ponto de embarque (admin)

```html
<form hx-post="{% url 'admin_add_ponto' %}"
      hx-target="#pontos-list"
      hx-swap="beforeend"
      hx-on::after-request="this.reset()">
    {% csrf_token %}
    <input name="nome" placeholder="Nome do ponto" required
           class="bg-zinc-700 rounded px-3 py-2">
    <select name="trecho" class="bg-zinc-700 rounded px-3 py-2">
        <option value="ida">IDA</option>
        <option value="volta">VOLTA</option>
        <option value="ambos">Ambos</option>
    </select>
    <button type="submit" class="bg-emerald-600 px-4 py-2 rounded">Adicionar</button>
</form>
```

#### 6. Contagem regressiva (server-side calculated)

```html
<!-- Atualizado a cada 30s; countdown em JS a partir de valor server-side -->
<div id="countdown"
     hx-get="{% url 'htmx_countdown' %}"
     hx-trigger="every 30s"
     hx-swap="innerHTML">
    {% if next_opening %}
        <p class="text-zinc-400 text-sm">Inscrições abrem em:</p>
        <p class="text-2xl font-mono text-emerald-400"
           data-countdown="{{ next_opening|date:'c' }}">
            <!-- JS preenche HH:MM:SS baseado no datetime ISO -->
        </p>
    {% else %}
        <p class="text-zinc-500">Período de inscrição não configurado.</p>
    {% endif %}
</div>
```

## Segurança

### CSRF com HTMX

O token CSRF é incluído automaticamente em todos os requests HTMX via atributo `hx-headers` no `<body>`:

```html
<body hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>
```

Isto garante que requests POST, PUT, DELETE feitos via HTMX incluam o header `X-CSRFToken` automaticamente, sem necessidade de `{% csrf_token %}` em cada fragmento parcial (apenas em formulários `<form>` completos).

### Proteção de Arquivos (Documentos)

Documentos (RG, matrícula) são armazenados fora do `MEDIA_URL` público e servidos via view protegida:

```python
import os
from django.conf import settings
from django.http import FileResponse, Http404, HttpResponseForbidden
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View


class ServeDocumentView(LoginRequiredMixin, View):
    """Serve documentos protegidos com verificação de ownership."""

    def get(self, request, filename):
        perfil = request.user.perfil

        # Verifica se o arquivo pertence ao usuário ou se é admin
        is_owner = (
            perfil.rg_url == filename or perfil.matricula_url == filename
        )
        is_admin = perfil.role == 'admin'

        if not is_owner and not is_admin:
            return HttpResponseForbidden()

        filepath = os.path.join(settings.UPLOAD_DIR, filename)
        if not os.path.exists(filepath):
            raise Http404

        return FileResponse(open(filepath, 'rb'))
```

Configuração em `settings.py`:

```python
# Documentos protegidos (NÃO servidos pelo Caddy)
UPLOAD_DIR = BASE_DIR / 'data' / 'uploads'
```

### Rate Limiting

Implementado via middleware com Django cache framework (LocMemCache em dev, pode ser Redis em produção se necessário):

- Login: 5 tentativas por IP em 15 minutos
- Password reset: 3 tentativas por e-mail em 15 minutos
- Resposta 429 com mensagem amigável

### Headers de Segurança (Caddy)

```
# Caddyfile
nimbus.example.com {
    header {
        Strict-Transport-Security "max-age=63072000; includeSubDomains; preload"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
        Referrer-Policy "strict-origin-when-cross-origin"
    }

    handle /static/* {
        root * /srv/static
        file_server
        header Cache-Control "public, max-age=31536000, immutable"
    }

    handle {
        reverse_proxy web:8000
    }
}
```

### Validação de Uploads

```python
import magic

ALLOWED_MIMES = {'image/jpeg', 'image/png', 'application/pdf'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def validate_upload(file):
    """Valida upload: content-type via magic bytes, tamanho."""
    if file.size > MAX_FILE_SIZE:
        raise ValidationError('Arquivo excede 10MB.')

    # Lê primeiros bytes para verificar magic number
    mime = magic.from_buffer(file.read(2048), mime=True)
    file.seek(0)

    if mime not in ALLOWED_MIMES:
        raise ValidationError(f'Formato não permitido: {mime}')
```

### Configurações de Sessão (Produção)

```python
# settings.py (produção)
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_AGE = 7 * 24 * 60 * 60  # 7 dias
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST = True  # Renova expiração a cada request

CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
```

## PWA & Capacitor

### manifest.json

```json
{
    "name": "Nimbus - Transporte Universitário",
    "short_name": "Nimbus",
    "description": "Sistema de reserva de ônibus universitário",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#18181b",
    "theme_color": "#10b981",
    "icons": [
        {
            "src": "/static/icons/icon-192.png",
            "sizes": "192x192",
            "type": "image/png"
        },
        {
            "src": "/static/icons/icon-512.png",
            "sizes": "512x512",
            "type": "image/png"
        }
    ]
}
```

### Service Worker (static/js/sw.js)

```javascript
const CACHE_NAME = 'nimbus-v1';
const STATIC_ASSETS = [
    '/static/js/htmx.min.js',
    '/static/css/custom.css',
    '/static/manifest.json',
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
    );
});

self.addEventListener('fetch', (event) => {
    // Network-first para HTML (sempre fresco), cache-first para assets
    if (event.request.destination === 'document') {
        event.respondWith(
            fetch(event.request).catch(() => caches.match('/offline.html'))
        );
    } else {
        event.respondWith(
            caches.match(event.request).then((cached) => cached || fetch(event.request))
        );
    }
});
```

### Registro do Service Worker (base.html)

```html
<script>
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/static/js/sw.js');
    }
</script>
```

### Capacitor — Configuração para APK Android

Estrutura do projeto Capacitor (diretório separado ou na raiz):

```
capacitor/
├── capacitor.config.ts
├── package.json
├── android/                    # Gerado por `npx cap add android`
│   ├── app/
│   │   └── src/main/
│   │       ├── AndroidManifest.xml
│   │       └── res/
│   │           ├── mipmap-*/   # Ícones
│   │           └── values/
│   └── build.gradle
└── resources/
    ├── icon.png                # 1024x1024
    └── splash.png              # 2732x2732
```

```typescript
// capacitor.config.ts
import { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
    appId: 'com.nimbus.transporte',
    appName: 'Nimbus',
    webDir: 'www',  // Não usado (WebView aponta para URL)
    server: {
        url: 'https://nimbus.example.com',
        cleartext: false,
    },
    plugins: {
        PushNotifications: {
            presentationOptions: ['badge', 'sound', 'alert'],
        },
    },
    android: {
        allowMixedContent: false,
    },
};

export default config;
```

### Build do APK

```bash
# Dentro do diretório capacitor/
npx cap sync android
cd android
./gradlew assembleRelease

# APK gerado em: android/app/build/outputs/apk/release/app-release.apk
```

### Push Notifications (Web Push API)

O Django envia notificações push usando a biblioteca `pywebpush`:

```python
from pywebpush import webpush, WebPushException
from django.conf import settings


def send_push_notification(subscription_info: dict, title: str, body: str):
    """Envia Web Push notification para um subscriber."""
    try:
        webpush(
            subscription_info=subscription_info,
            data=json.dumps({'title': title, 'body': body}),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={'sub': f'mailto:{settings.VAPID_EMAIL}'},
        )
    except WebPushException:
        # Subscription inválida — limpar do banco
        pass
```

## Ambiente de Desenvolvimento

### Setup Local (Windows)

```bash
# 1. Criar e ativar virtual environment
python -m venv .venv
.venv\Scripts\activate

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Rodar migrations
python manage.py migrate

# 4. Criar dados de teste
python manage.py seed

# 5. Rodar servidor
python manage.py runserver
```

### requirements.txt

```
Django==5.1
gunicorn==23.0.0
python-magic-bin==0.4.14    # Windows-compatible (magic bytes)
pywebpush==2.0.0
Pillow==10.4.0              # Manipulação de imagens (thumbnails)
```

### settings.py — Configurações Relevantes

```python
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Carrega .env se existir
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-insecure-key-change-in-production')
DEBUG = os.environ.get('DEBUG', 'True') == 'True'
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Apps do projeto
    'accounts',
    'core',
    'attendance',
    'admin_panel',
    'informes',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    # Custom
    'accounts.middleware.RateLimitMiddleware',
    'accounts.middleware.ProfileCompletionMiddleware',
    'accounts.middleware.RoleAccessMiddleware',
]

# Banco de dados
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'data' / 'db.sqlite3',
    }
}

# Fuso horário
TIME_ZONE = 'America/Fortaleza'
USE_TZ = True

# Sessão
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = 7 * 24 * 60 * 60  # 7 dias
SESSION_SAVE_EVERY_REQUEST = True

# E-mail
if DEBUG:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.environ.get('EMAIL_HOST')
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')
    EMAIL_USE_TLS = True

# Arquivos estáticos
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Uploads protegidos
UPLOAD_DIR = BASE_DIR / 'data' / 'uploads'

# Login
LOGIN_URL = '/conta/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/conta/login/'

# VAPID (Web Push)
VAPID_PRIVATE_KEY = os.environ.get('VAPID_PRIVATE_KEY', '')
VAPID_PUBLIC_KEY = os.environ.get('VAPID_PUBLIC_KEY', '')
VAPID_EMAIL = os.environ.get('VAPID_EMAIL', 'admin@nimbus.example.com')
```

### Management Command: seed

```python
# accounts/management/commands/seed.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import Perfil
from core.models import ConfiguracaoOnibus, PontoEmbarque, Inscricao
from datetime import time


class Command(BaseCommand):
    help = 'Cria dados de teste para desenvolvimento local'

    def handle(self, *args, **options):
        self.stdout.write('Criando dados de seed...')

        # Admin
        admin_user, _ = User.objects.get_or_create(
            username='admin@nimbus.com',
            defaults={'email': 'admin@nimbus.com', 'is_staff': True}
        )
        admin_user.set_password('admin123')
        admin_user.save()
        Perfil.objects.get_or_create(user=admin_user, defaults={
            'role': 'admin',
            'status_analise': 'aprovado',
            'nome_completo': 'Admin do Sistema',
            'cpf': '00000000000',
            'instituicao': 'UFC',
            'curso': 'Administração',
            'ano_ingresso': 2020,
            'ano_formatura': 2025,
            'rg_url': 'placeholder.pdf',
            'matricula_url': 'placeholder.pdf',
        })

        # Alunos em estados variados
        estados = [
            ('aprovado1@test.com', 'aprovado', 'Maria Silva', '11111111111'),
            ('aprovado2@test.com', 'aprovado', 'João Santos', '22222222222'),
            ('pendente@test.com', 'pendente', 'Ana Oliveira', '33333333333'),
            ('reprovado@test.com', 'reprovado', 'Carlos Lima', '44444444444'),
            ('incompleto@test.com', 'incompleto', '', None),
        ]

        for email, status, nome, cpf in estados:
            user, _ = User.objects.get_or_create(
                username=email, defaults={'email': email}
            )
            user.set_password('teste123')
            user.save()
            Perfil.objects.get_or_create(user=user, defaults={
                'role': 'estudante',
                'status_analise': status,
                'nome_completo': nome,
                'cpf': cpf,
                'instituicao': 'UFC' if nome else '',
                'curso': 'Computação' if nome else '',
                'ano_ingresso': 2022 if nome else None,
                'ano_formatura': 2026 if nome else None,
                'rg_url': 'placeholder.pdf' if nome else '',
                'matricula_url': 'placeholder.pdf' if nome else '',
            })

        # Configuração do ônibus
        ConfiguracaoOnibus.objects.update_or_create(pk=1, defaults={
            'capacidade': 40,
            'horario_ida': time(6, 30),
            'horario_volta': time(17, 30),
            'dia_abertura': 7,     # Domingo
            'hora_abertura': time(18, 0),
            'dia_fechamento': 1,   # Segunda
            'hora_fechamento': time(12, 0),
        })

        # Pontos de embarque
        pontos = [
            ('Pici', 'ambos', 1),
            ('Benfica', 'ambos', 2),
            ('Centro', 'ida', 3),
            ('Messejana', 'volta', 4),
        ]
        for nome, trecho, ordem in pontos:
            PontoEmbarque.objects.get_or_create(
                nome=nome, trecho=trecho,
                defaults={'ordem': ordem, 'ativo': True}
            )

        self.stdout.write(self.style.SUCCESS('Seed concluído!'))
```

## Deploy (Produção)

### Dockerfile

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Dependências de sistema para python-magic
RUN apt-get update && apt-get install -y libmagic1 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "nimbus.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
```

### docker-compose.yml

```yaml
version: '3.8'

services:
  web:
    build: .
    restart: always
    env_file: .env
    volumes:
      - ./data:/app/data
    expose:
      - "8000"
    command: >
      sh -c "python manage.py migrate &&
             gunicorn nimbus.wsgi:application --bind 0.0.0.0:8000 --workers 3"

  caddy:
    image: caddy:2-alpine
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - ./staticfiles:/srv/static
      - caddy_data:/data
      - caddy_config:/config
    depends_on:
      - web

volumes:
  caddy_data:
  caddy_config:
```

### Caddyfile

```
{$DOMAIN:nimbus.example.com} {
    header {
        Strict-Transport-Security "max-age=63072000; includeSubDomains; preload"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
        Referrer-Policy "strict-origin-when-cross-origin"
    }

    handle /static/* {
        root * /srv
        file_server
        header Cache-Control "public, max-age=31536000, immutable"
    }

    handle {
        reverse_proxy web:8000
    }
}
```

### .env.example

```bash
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=nimbus.example.com
DOMAIN=nimbus.example.com

EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=nimbus@example.com
EMAIL_HOST_PASSWORD=your-email-password

VAPID_PRIVATE_KEY=your-vapid-private-key
VAPID_PUBLIC_KEY=your-vapid-public-key
VAPID_EMAIL=admin@nimbus.example.com
```

### Makefile

```makefile
.PHONY: build deploy migrate seed logs restart

build:
	docker compose build

deploy: build
	docker compose up -d
	docker compose exec web python manage.py migrate
	docker compose exec web python manage.py collectstatic --noinput

migrate:
	docker compose exec web python manage.py migrate

seed:
	docker compose exec web python manage.py seed

logs:
	docker compose logs -f web

restart:
	docker compose restart web

createsuperuser:
	docker compose exec web python manage.py createsuperuser

backup:
	cp ./data/db.sqlite3 ./backups/db-$(shell date +%Y%m%d-%H%M%S).sqlite3
```

## Diagrama de Modelos (Relacionamentos)

```mermaid
erDiagram
    User ||--|| Perfil : has
    Perfil ||--o{ Inscricao : creates
    Perfil ||--o{ Chamada : receives
    Perfil ||--o{ Falta : receives
    Perfil ||--o{ Punicao : receives
    Perfil ||--o{ InformeRead : reads
    Perfil ||--o{ AuditLog : executes

    PontoEmbarque ||--o{ Inscricao : selected_in
    Informe ||--o{ InformeRead : tracked_by

    ConfiguracaoOnibus ||--|| ConfiguracaoOnibus : singleton

    User {
        int id PK
        string email
        string password_hash
    }

    Perfil {
        int id PK
        int user_id FK
        string role
        string status_analise
        string nome_completo
        string cpf
        string instituicao
        string curso
        int ano_ingresso
        int ano_formatura
        string rg_url
        string matricula_url
        string motivo_rejeicao
        json push_subscription
    }

    ConfiguracaoOnibus {
        int id PK
        int capacidade
        time horario_ida
        time horario_volta
        int dia_abertura
        time hora_abertura
        int dia_fechamento
        time hora_fechamento
    }

    PontoEmbarque {
        int id PK
        string nome
        string trecho
        int ordem
        bool ativo
    }

    Inscricao {
        int id PK
        int perfil_id FK
        int ponto_ida_id FK
        int ponto_volta_id FK
        string status_ida
        string status_volta
        datetime ordem_chegada_ida
        datetime ordem_chegada_volta
    }

    Chamada {
        int id PK
        int perfil_id FK
        string trecho
        bool presente
        int registrado_por_id FK
        bool consolidada
    }

    Falta {
        int id PK
        int perfil_id FK
        string trecho
        date data_falta
        date data_expiracao
        bool consumida_por_punicao
        bool removida
    }

    Punicao {
        int id PK
        int perfil_id FK
        date data_inicio
        date data_fim
    }

    Informe {
        int id PK
        string titulo
        text conteudo
        datetime publicado_em
        bool ativo
        int autor_id FK
    }

    InformeRead {
        int id PK
        int perfil_id FK
        int informe_id FK
        datetime lido_em
    }

    AuditLog {
        int id PK
        int executor_id FK
        string acao
        text descricao
        int alvo_perfil_id FK
        datetime timestamp
    }
```

## Fluxos de Negócio Principais

### Fluxo de Inscrição

```mermaid
sequenceDiagram
    participant A as Aluno (Browser)
    participant V as InscricaoView
    participant TW as TimeWindowEngine
    participant QS as QueueService
    participant DB as SQLite

    A->>V: POST /inscricao/ {ponto_ida, ponto_volta}
    V->>TW: is_open()
    alt Janela fechada
        TW-->>V: False
        V-->>A: 403 "Inscrições fechadas"
    end
    TW-->>V: True
    V->>DB: select_for_update() perfil inscricao
    V->>QS: assign_status(inscricao, 'ida')
    QS->>DB: COUNT confirmados_ida
    alt confirmados < capacidade
        QS->>DB: SET status_ida='confirmado'
    else confirmados >= capacidade
        QS->>DB: SET status_ida='lista_espera'
    end
    V->>QS: assign_status(inscricao, 'volta')
    V-->>A: Redirect dashboard com status
```

### Fluxo de Consolidação da Chamada

```mermaid
sequenceDiagram
    participant U as Admin/Chamada
    participant V as ConsolidarChamadaView
    participant PE as PunishmentEngine
    participant DB as SQLite

    U->>V: POST /chamada/consolidar/ida/
    V->>DB: SELECT passageiros confirmados IDA sem presença
    loop Para cada ausente
        V->>PE: registrar_falta(perfil, 'ida')
        PE->>DB: INSERT Falta
        PE->>DB: COUNT faltas ativas do perfil
        alt faltas >= 3
            PE->>DB: INSERT Punicao (7 dias)
            PE->>DB: UPDATE faltas SET consumida=True
        end
    end
    V->>DB: UPDATE chamada SET consolidada=True
    V-->>U: Badge "Consolidada" + contagem de faltas
```

### Fluxo de Promoção na Fila

```mermaid
sequenceDiagram
    participant A as Aluno Confirmado
    participant V as CancelTrechoView
    participant QS as QueueService
    participant DB as SQLite
    participant B as Aluno na Fila

    A->>V: POST /inscricao/cancelar/ida/
    V->>DB: SET ponto_ida=NULL, status_ida=''
    V->>QS: promote_next('ida')
    QS->>DB: SELECT primeiro da fila (menor timestamp)
    QS->>DB: UPDATE status_ida='confirmado'
    Note over B: Próximo polling (3s) mostra "Confirmado"
```

## Correctness Properties

Propriedades que devem ser verdadeiras em todo estado válido do sistema:

### Invariantes de Fila

1. **Capacidade nunca excedida**: Para qualquer trecho T, `COUNT(inscricoes WHERE status_T = 'confirmado') <= ConfiguracaoOnibus.capacidade`
2. **Ordem preservada**: Se inscricao A tem `ordem_chegada_T < ordem_chegada_B` e ambos estão em lista_espera, então A tem posição menor que B na fila
3. **Promoção correta**: Se existe vaga disponível (confirmados < capacidade) e existe alguém em lista_espera, o próximo a ser promovido é sempre o de menor `ordem_chegada`
4. **Unicidade**: Cada perfil possui no máximo 1 inscrição ativa por rodada

### Invariantes de Punição

5. **Threshold**: Punição é aplicada se e somente se `COUNT(faltas ativas) >= 3`
6. **Reset**: Após punição aplicada, `COUNT(faltas ativas AND não consumidas) == 0` para aquele perfil
7. **Bloqueio efetivo**: Se `punicao.data_fim >= hoje`, o aluno não pode criar/modificar inscrições
8. **Expiração automática**: Faltas com `data_expiracao < hoje` não contam no acumulador

### Invariantes de Janela de Tempo

9. **Server-authoritative**: Nenhuma inscrição pode ser criada/modificada quando `TimeWindowEngine.is_open() == False`
10. **Limpeza**: Quando a janela fecha, todas as inscrições da rodada anterior são deletadas antes da próxima abertura

### Invariantes de Acesso

11. **Isolamento de documentos**: Um aluno só pode acessar seus próprios documentos; admin pode acessar qualquer documento
12. **Role enforcement**: Requests para `/admin-painel/*` com role != 'admin' sempre retornam 403
13. **Perfil completo**: Alunos com `is_complete == False` nunca acessam funcionalidades do sistema (sempre redirecionados)

## Tratamento de Erros

### Cenários e Respostas

| Cenário | Resposta | Recuperação |
|---------|----------|-------------|
| Inscrição com janela fechada | HTTP 403 + mensagem + countdown | Aluno espera próxima abertura |
| Upload > 10MB | Rejeição inline, formulário preservado | Aluno reenvia arquivo menor |
| CPF duplicado | Erro no campo CPF | Aluno corrige ou contacta admin |
| Rate limit excedido | HTTP 429 + tempo de espera | Aguarda expiração da janela (15min) |
| Token de reset expirado | Mensagem + link para nova solicitação | Aluno solicita novamente |
| Inscrição com punição ativa | Formulário bloqueado + data de liberação | Aluno aguarda fim da punição |
| Documento não encontrado | HTTP 404 | — |
| Acesso não autorizado a documento | HTTP 403 | — |
| Configuração singleton ausente | Janela considerada fechada + mensagem | Admin configura via painel |

### Transações Atômicas

Operações que requerem `transaction.atomic()`:
- Registro de conta + criação de perfil (rollback se perfil falhar)
- Inscrição + atribuição de status (select_for_update para evitar race condition)
- Cancelamento + promoção do próximo da fila
- Consolidação da chamada + registro de faltas + verificação de punição
- Alteração de capacidade + rebaixamento/promoção em lote
- Reset semestral (atualização de múltiplos perfis)

## Estratégia de Testes

### Testes Unitários

- `TimeWindowEngine`: Casos limítrofes (exatamente no horário de abertura/fechamento, wrap-around)
- `QueueService`: Promoção, rebaixamento, empate de timestamps
- `PunishmentEngine`: Contagem de faltas, expiração, aplicação de punição, reset
- Validators: CPF, upload MIME/tamanho, formato de horários
- Middleware: Redirecionamentos por status, role enforcement

### Testes de Integração

- Fluxo completo de registro → onboarding → aprovação → inscrição
- Cancelamento + promoção automática (race condition com select_for_update)
- Consolidação → faltas → punição automática
- Reset semestral (múltiplas instituições)

### Testes de Acesso

- Verificar que cada URL respeita as permissões de role
- Verificar que documentos são isolados por proprietário
- Verificar rate limiting por IP

## Considerações de Performance

- **SQLite WAL mode**: Ativado para melhor concorrência de leitura (`PRAGMA journal_mode=WAL`)
- **Polling HTMX leve**: Endpoints de fragmento fazem queries mínimas (COUNT, sem JOINs pesados)
- **Sem N+1**: Usar `select_related` e `prefetch_related` em listas de passageiros/cadastros
- **Cache**: LocMemCache para rate limiting; ConfiguracaoOnibus pode ser cached em memória com TTL curto
- **Escala**: 60 usuários × polling 3s = ~20 req/s pico — trivial para Gunicorn com 3 workers

## Dependências

| Pacote | Versão | Propósito |
|--------|--------|-----------|
| Django | 5.1 | Framework web |
| gunicorn | 23.0 | WSGI server (produção) |
| python-magic-bin | 0.4.14 | Validação de magic bytes (Windows-compatible) |
| pywebpush | 2.0 | Web Push notifications |
| Pillow | 10.4 | Processamento de imagens |

Dependências de infraestrutura (não-Python):
- **Caddy 2** — reverse proxy com HTTPS automático
- **Docker + Docker Compose** — containerização para produção
- **Capacitor CLI** — empacotamento APK Android
- **Node.js** — apenas para build do Capacitor (não usado em runtime)
