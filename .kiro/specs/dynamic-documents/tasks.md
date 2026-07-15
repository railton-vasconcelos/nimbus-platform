# Implementation Tasks — Documentos Dinâmicos

## Conceito

O admin pode criar "tipos de documento" obrigatórios (ex: Comprovante de Endereço, Declaração de Renda).
Cada tipo tem configurações de:
- Nome e descrição
- Formatos aceitos (imagem, pdf, ou ambos)
- Política de exigência: "todos" (trava aprovados até enviar), "novos" (só novos cadastros), "próximo reset" (exigido no próximo reset semestral)

## Task 1: Modelo TipoDocumento
- [x] 1.1 Criar modelo `TipoDocumento` em `core/models.py`
- [x] 1.2 Criar modelo `DocumentoAluno` em `accounts/models.py`
- [x] 1.3 Criar e rodar migrations

## Task 2: Admin — CRUD de Tipos de Documento
- [x] 2.1 Criar view `TiposDocumentoView` (GET: lista tipos ativos/inativos, POST: cria novo tipo)
- [x] 2.2 Criar view `EditarTipoDocumentoView` (GET: form edição, POST: salva)
- [x] 2.3 Criar view `DesativarTipoDocumentoView` (POST: toggle ativo/inativo)
- [ ] 2.4 Criar view `ReordenarTiposDocumentoView` (POST: recebe JSON com nova ordem)
- [x] 2.5 Criar template `admin_panel/tipos_documento.html`
- [x] 2.6 Criar template `admin_panel/editar_tipo_documento.html`
- [x] 2.7 Adicionar URLs no `admin_panel/urls.py`
- [x] 2.8 Adicionar card "Documentos" no dashboard admin
- [x] 2.9 Registrar AuditLog nas ações

## Task 3: Integrar no Onboarding (Completar Perfil)
- [x] 3.1 Alterar `OnboardingView` GET para carregar todos os `TipoDocumento` ativos e obrigatórios
- [x] 3.2 Alterar template `onboarding.html` para renderizar campos de upload dinamicamente baseado nos tipos
- [x] 3.3 Alterar `OnboardingView` POST para processar uploads dinâmicos
- [x] 3.4 Validar formato aceito usando `validate_upload_dynamic` adaptado
- [x] 3.5 No reenvio (reprovado), não exigir re-upload se `DocumentoAluno` já existe

## Task 4: Lógica de Política de Exigência
- [x] 4.1 Alterar `Perfil.is_complete` para verificar documentos dinâmicos com políticas
- [x] 4.2 Adicionar campo `ultimo_reset_at` no `Perfil`
- [x] 4.3 Alterar o `ResetSemestreView` para setar `ultimo_reset_at = now()`
- [x] 4.4 `ProfileCompletionMiddleware` já redireciona quando `is_complete` retorna False

## Task 5: Visualização pelo Admin
- [x] 5.1 Alterar `CadastroDetailView` para listar documentos dinâmicos
- [x] 5.2 Alterar `ServeDocumentView` para servir documentos do modelo `DocumentoAluno`
- [x] 5.3 Na listagem de cadastros pendentes, indicar docs faltando

## Task 6: Migração dos Campos Legados (RG e Matrícula)
- [x] 6.1 Data migration: criou TipoDocumento "Identidade (RG)" e "Comprovante de Matrícula"
- [x] 6.2 Data migration: populou DocumentoAluno a partir dos campos legados
- [x] 6.3 Campos legados mantidos por compatibilidade
- [x] 6.4 OnboardingView atualiza campos legados quando doc correspondente é enviado
