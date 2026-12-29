# JARVIS Android — primeira versão

## Objetivo

O aplicativo Android é uma interface para o JARVIS Core, não uma segunda implementação do cérebro. O Core continua responsável por conversa, provedor de IA, memória pessoal e histórico persistente. O app cuida da experiência móvel.

## O que esta versão faz

- Interface nativa Android em tema escuro.
- Envio e recebimento de mensagens pela API local do Core.
- Retomada da última conversa usada.
- Listagem e abertura do histórico persistido pelo Core.
- Criação de uma nova conversa.
- Verificação da conexão e indicação do provedor ativo.
- Configuração do endereço local da API.

O aplicativo não incorpora Python, não contém um modelo de IA local e não substitui o processo do Core no Termux.

## Requisitos no A30

- Android 8.0 ou superior (o Galaxy A30 com Android 11 é compatível).
- JARVIS Core instalado no Termux.
- O servidor do Core deve permanecer em execução enquanto o app estiver sendo usado.

No Termux, execute:

```bash
cd ~/jarvis-core
source .venv/bin/activate
jarvis serve
```

O servidor usa por padrão `http://127.0.0.1:8000`. Abra o app JARVIS no mesmo celular. O app não faz chamadas a servidores externos nesta versão: o endereço configurável é validado para aceitar apenas localhost.

## Modo de IA

O Core continua usando `mock` por padrão. Nesse modo, as respostas são simuladas e servem para testar a integração entre app e servidor. Para respostas de um modelo real, será necessário configurar no Core um provedor compatível, credenciais próprias e observar os termos, a idade mínima, a privacidade e os custos do serviço com um responsável. O app não pede nem armazena chaves de provedores de IA.

## Gerar e instalar o APK sem computador

O workflow **Android APK** compila o projeto no GitHub Actions e publica o arquivo `jarvis-debug-apk` como artefato da execução.

1. Abra a aba **Actions** do repositório.
2. Entre na execução mais recente de **Android APK** que terminou com sucesso.
3. Na seção **Artifacts**, toque em `jarvis-debug-apk` para baixar o arquivo.
4. Extraia o ZIP e abra `app-debug.apk no Android para instalar.

O APK de depuração é destinado a testes e instalação manual. Uma versão de distribuição assinada será configurada separadamente, sem colocar chaves privadas no repositório.

## Limitações conhecidas

- O servidor WSGI do Core é simples e deve continuar restrito a localhost.
- O Android pode suspender o Termux em segundo plano conforme as configurações de bateria do aparelho.
- O app não mantém um serviço permanente, não possui palavra de ativação, voz ou notificações nesta etapa.
- A API local sem chave é adequada apenas para este uso em loopback; não exponha o servidor à rede.
- O histórico e a memória continuam em bancos SQLite em texto simples gerenciados pelo Core.

## Próximas evoluções possíveis

Aprimorar estados vazios e erros, tela de memória, exclusão controlada de conversas, exportação, acessibilidade, testes em aparelho real e um mecanismo de inicialização mais confiável do Core. Voz, notificações e execução em segundo plano devem entrar somente após testes específicos de bateria, privacidade e estabilidade.
