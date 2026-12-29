# Configuração do JARVIS no Termux

Este guia prepara o JARVIS Core no Android A30. O modo `mock` continua disponível e gratuito para testes locais.

## 1. Atualizar o Core

No Termux do A30:

```bash
cd ~/jarvis-core
git pull --ff-only
source .venv/bin/activate
```

Se o comando `git pull` indicar alterações locais conflitantes, pare e faça backup antes de resolver; não apague a pasta do projeto nem os bancos SQLite.

## 2. Conferir o estado atual

```bash
jarvis doctor
```

No modo padrão, o resultado esperado informa que o provedor é `mock` e que nenhum modelo está conectado. Isso não significa que o app ou a API estejam quebrados.

O diagnóstico valida a configuração local, não chama a internet e nunca imprime o conteúdo de uma chave.

## 3. Ativar um provedor real (configuração supervisionada)

O primeiro serviço escolhido para integração é a **OpenAI API**, usando o endpoint oficial Chat Completions. Os Termos da OpenAI exigem autorização do pai/mãe ou responsável para usuários menores de 18 anos. O responsável deve administrar a conta, a cobrança e a chave. O JARVIS não herda o acesso nem os créditos de uma assinatura do ChatGPT.

Depois de o responsável fornecer os valores aprovados, execute **na mesma sessão do Termux** os comandos abaixo, substituindo os dois campos de exemplo pelos valores oficiais do serviço escolhido:

```bash
export JARVIS_AI_PROVIDER="openai-compatible"
export JARVIS_AI_BASE_URL="https://api.openai.com/v1"
export JARVIS_AI_MODEL="gpt-6-luna"
export JARVIS_AI_MAX_TOKENS="300"
read -r -s -p "Credencial da API: " JARVIS_AI_API_KEY
printf '\n'
export JARVIS_AI_API_KEY
jarvis doctor
```

Para esta integração, use exatamente `https://api.openai.com/v1` e o identificador `gpt-6-luna`. O adaptador acrescenta `/chat/completions`. Não altere o endpoint para um endereço recebido de terceiros.

O comando `read` evita colocar a credencial diretamente no histórico de comandos. Mesmo assim, trate-a como senha: não a envie pelo ChatGPT, não a coloque em capturas de tela, não a salve no GitHub e não compartilhe o terminal enquanto ela estiver configurada.

O valor configurado em `JARVIS_AI_MAX_TOKENS` limita a quantidade de tokens de conclusão solicitada por resposta; **não é um limite de cobrança**. O adaptador envia esse valor como `max_completion_tokens`, parâmetro atual recomendado pela documentação do Chat Completions. O serviço pode cobrar também pela entrada e pelo contexto enviado. O responsável deve verificar limites de uso e cobrança diretamente no serviço.

Se o diagnóstico disser que a configuração local é válida, isso ainda não confirma que a credencial, o modelo ou a rede funcionam. O teste real ocorre quando uma mensagem é enviada.

## 4. Iniciar o servidor

Ainda na mesma sessão, depois de o diagnóstico passar:

```bash
jarvis serve
```

Deixe o Termux aberto e use o aplicativo JARVIS no mesmo A30. Para um primeiro teste, inicie uma conversa nova e envie uma mensagem curta. Isso reduz o histórico enviado ao provedor.

Para voltar ao modo simulado, encerre o servidor com Ctrl+C e execute:

```bash
unset JARVIS_AI_PROVIDER JARVIS_AI_BASE_URL JARVIS_AI_MODEL JARVIS_AI_API_KEY
jarvis serve
```

## Segurança e privacidade

- Mantenha a API do Core em `127.0.0.1`; não a exponha à rede local ou à internet.
- Não cole credenciais em conversas, issues, pull requests, código ou arquivos versionados.
- O histórico e a memória SQLite desta versão são armazenados sem criptografia. Evite registrar segredos ou dados altamente sensíveis.
- Mensagens e memórias relevantes podem ser enviadas ao provedor remoto quando a IA real estiver ativa. Confira a política de retenção e uso de dados do serviço antes de habilitar.
- Se a credencial aparecer acidentalmente em um log, captura ou repositório, o responsável deve revogá-la no serviço e emitir outra.

## O que este passo não faz

Este guia não instala um modelo no A30, não fornece uma chave, não cria uma conta e não garante que um serviço remoto seja gratuito. Ele apenas configura o adaptador já existente no Core, quando um responsável tiver escolhido e aprovado um serviço compatível.
