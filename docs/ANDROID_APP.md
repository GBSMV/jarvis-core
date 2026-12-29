# JARVIS Android — cliente móvel

## Arquitetura

O aplicativo Android é somente a interface. O Galaxy A30 mantém o modelo Qwen, o servidor llama.cpp, o JARVIS Core, a memória pessoal e o histórico SQLite. O Galaxy M54 é apenas cliente e não executa inferência.

## Recursos do aplicativo

- Chat nativo em tema escuro.
- Envio e recebimento de mensagens pelo Core.
- Retomada da última conversa.
- Listagem e abertura do histórico.
- Criação de nova conversa.
- Indicador de conexão e provedor.
- Configuração do endereço do Core e chave de acesso para conexão pela rede local.

O app não incorpora Python nem modelo de IA.

## Conexão no mesmo aparelho

O padrão continua sendo `http://127.0.0.1:8000`. Nesse caso, a API pode permanecer sem chave, pois só aceita conexões de loopback.

## Conexão do M54 ao A30 pela rede Wi-Fi

A conexão remota nesta versão é destinada somente a uma rede Wi-Fi doméstica confiável. O transporte é HTTP sem criptografia; portanto, não use rede pública/compartilhada e não configure encaminhamento de portas no roteador. Uma evolução futura deve substituir este modo por transporte TLS autenticado.

1. Conecte A30 e M54 à mesma rede Wi-Fi.
2. No A30, descubra o endereço IPv4 da interface Wi-Fi:

   ```bash
   ip -4 addr show wlan0
   ```

   Use o endereço privado mostrado após `inet` (normalmente começa por `192.168.`, `10.` ou `172.16` a `172.31.`). Não use `127.0.0.1`.
3. Gere uma chave forte no A30 e mantenha-a em arquivo privado do Termux:

   ```bash
   mkdir -p ~/.config/jarvis
   chmod 700 ~/.config/jarvis
   python - <<'PY'
   from pathlib import Path
   import secrets
   path = Path.home() / ".config/jarvis/lan-key"
   path.write_text(secrets.token_hex(32) + "\n", encoding="utf-8")
   path.chmod(0o600)
   print("Chave criada. Copie-a diretamente para as configurações do app; não a envie em chats.")
   print(path.read_text(encoding="utf-8").strip())
   PY
   ```

   A chave tem 64 caracteres hexadecimais. Não a compartilhe nem a coloque no GitHub.
4. Na sessão do Termux que iniciará o Core, configure o IP exato do A30 e carregue a chave:

   ```bash
   export JARVIS_HOST="192.168.1.30"  # substitua pelo IP real do A30
   export JARVIS_API_KEY="$(cat ~/.config/jarvis/lan-key)"
   jarvis doctor
   jarvis serve
   ```

   O Core rejeita endereço público, endereço curinga e chave com menos de 32 caracteres. O servidor fica vinculado apenas ao IP Wi-Fi informado; o modelo llama.cpp continua em `127.0.0.1:8081`.
5. No M54, abra JARVIS → ⚙. Configure o endereço `http://IP-DO-A30:8000` e cole a chave no campo de acesso. O app aceita apenas loopback ou IPv4 privado RFC1918 e exige chave para IP da rede.

A chave é armazenada no M54 criptografada com Android Keystore e enviada no cabeçalho `X-API-Key`. Todos os endpoints, inclusive `/health`, exigem a chave quando ela está configurada no Core.

Se o IP do A30 mudar, atualize `JARVIS_HOST` e o endereço no app. Uma reserva DHCP no roteador pode evitar mudanças de IP, desde que seja feita pelo responsável pela rede.

## Segurança: limites deste modo

- HTTP na rede local não cifra mensagens nem cabeçalhos. A chave pode ser observada por alguém com capacidade de monitorar a rede Wi-Fi; use somente uma rede confiável.
- Nunca use Wi-Fi público, nunca exponha a porta 8000 à internet e nunca crie encaminhamento de portas.
- Não altere o servidor do modelo para escutar na rede. Ele deve continuar em `127.0.0.1:8081`.
- O Core deve escutar no IP privado específico do A30, nunca em `0.0.0.0`.
- O modo LAN exige chave de pelo menos 32 caracteres. Não envie a chave ao ChatGPT, e-mail ou mensagens.
- O app guarda a chave criptografada com Android Keystore. A proteção depende da segurança do Android e não protege um aparelho comprometido.
- Histórico e memória SQLite permanecem em texto simples no A30. Não armazene senhas ou dados altamente sensíveis.

## Gerar e instalar o APK sem computador

O workflow **Android APK** compila o projeto no GitHub Actions e publica `jarvis-debug-apk` como artefato.

1. Abra **Actions** no repositório.
2. Entre na execução mais recente de **Android APK** que terminou com sucesso.
3. Em **Artifacts**, baixe `jarvis-debug-apk`.
4. Extraia o ZIP e instale `app-debug.apk` no M54.

O APK de depuração é destinado a testes e instalação manual. Uma versão assinada para distribuição será configurada separadamente.

## Limitações atuais

- O servidor WSGI é um protótipo para uso doméstico/local, não um servidor de produção.
- O Android pode suspender o Termux em segundo plano; o Core e o modelo precisam continuar ativos no A30.
- O app ainda não inicia automaticamente os processos do Termux.
- Voz, palavra de ativação, notificações e execução em segundo plano ainda não estão implementadas.
