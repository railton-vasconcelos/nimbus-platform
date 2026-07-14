# Nimbus — Build Android APK com Capacitor

Este diretório contém a configuração do Capacitor para empacotar o Nimbus (PWA Django) como um app Android nativo.

## Pré-requisitos

- **Node.js** 18+ (https://nodejs.org/)
- **Android Studio** (https://developer.android.com/studio)
- **Java 17+** (JDK incluído no Android Studio ou instalado separadamente)
- Android SDK com API level 34+ configurado no Android Studio

## Setup inicial

```bash
cd capacitor
npm install
npx cap add android
```

Isso irá:
1. Instalar as dependências do Capacitor
2. Gerar o projeto Android nativo em `capacitor/android/`

## Configurar URL do servidor

Edite `capacitor.config.ts` e altere a URL do servidor para apontar para sua instância do Nimbus:

```typescript
server: {
  url: 'https://SEU-DOMINIO.com',
  cleartext: false,
},
```

> **Nota:** Para desenvolvimento local, use `http://10.0.2.2:8000` (IP do host no emulador Android) e defina `cleartext: true`.

## Sincronizar web assets

Sempre que o frontend for atualizado, sincronize com o projeto Android:

```bash
npx cap sync android
```

## Abrir no Android Studio

```bash
npx cap open android
```

Isso abrirá o projeto Android diretamente no Android Studio.

## Build do APK

1. No Android Studio, vá em **Build > Generate Signed Bundle / APK...**
2. Selecione **APK**
3. Crie ou selecione uma keystore para assinatura
4. Escolha a build variant (release)
5. O APK assinado será gerado em `android/app/build/outputs/apk/release/`

### Build via linha de comando (alternativa)

```bash
cd android
./gradlew assembleRelease
```

O APK estará em `android/app/build/outputs/apk/release/app-release-unsigned.apk`.

## Ícones e Splash Screen

Substitua os arquivos em `resources/`:
- `icon.png` — 1024x1024 PNG
- `splash.png` — 2732x2732 PNG

Depois gere as variações:

```bash
npx capacitor-assets generate
```

## Push Notifications

O plugin `@capacitor/push-notifications` já está configurado. Para funcionar:
1. Crie um projeto no Firebase Console
2. Baixe `google-services.json` e coloque em `android/app/`
3. O backend Django já envia pushes via Web Push — configure o FCM como provedor adicional se necessário

## Estrutura

```
capacitor/
├── package.json            # Dependências do Capacitor
├── capacitor.config.ts     # Configuração principal
├── resources/              # Ícones e splash (fonte)
│   ├── icon.png
│   ├── splash.png
│   └── README.md
├── android/                # (gerado pelo npx cap add android)
└── README.md               # Este arquivo
```
