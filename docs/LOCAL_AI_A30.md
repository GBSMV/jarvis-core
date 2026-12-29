# IA local no Galaxy A30 (llama.cpp)

Esta etapa adiciona ao Core um adaptador para um servidor llama.cpp local. O modelo, o histórico e a memória permanecem no A30. O M54 continua sendo apenas o cliente do aplicativo.

## Modelo inicial para avaliação

O primeiro candidato é Qwen2.5-1.5B-Instruct-GGUF, quantização Q4_K_M, do repositório oficial Qwen no Hugging Face. O arquivo publicado tem aproximadamente 1,12 GB e a licença indicada é Apache-2.0.

Isso é apenas um candidato de teste, não uma garantia de desempenho no A30. O modelo ocupa parte da RAM, mas o servidor, o Android, o contexto e o próprio Termux também precisam de memória. A velocidade e a estabilidade só poderão ser confirmadas no aparelho.

Antes do download, confira o espaço livre e deixe margem adicional. Não baixe se o armazenamento disponível estiver apertado.

## 1. Instalar o runtime no Termux do A30

~~~bash
pkg update
pkg install llama-cpp curl
~~~

Confira se o pacote disponibilizou o servidor:

~~~bash
command -v llama-server
llama-server --version
~~~

Se llama-server não for encontrado, pare aqui e registre a mensagem exibida. Não tente instalar binários aleatórios de sites de terceiros.

## 2. Baixar o modelo

O download é grande (cerca de 1,12 GB). Faça esta etapa apenas depois de confirmar que há espaço livre suficiente:

~~~bash
mkdir -p ~/models/jarvis
curl -L --fail --output ~/models/jarvis/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"
~~~

## 3. Iniciar o servidor do modelo

Mantenha este processo rodando no Termux:

~~~bash
llama-server \
  --model ~/models/jarvis/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  --host 127.0.0.1 \
  --port 8081 \
  --ctx-size 2048
~~~

O servidor fica restrito ao próprio A30. Não altere o endereço para 0.0.0.0 e não exponha essa porta à rede ou à internet.

Espere o servidor informar que o modelo foi carregado. Se o Android encerrar o processo, o modelo não estará disponível para o Core.

## 4. Conectar o Core ao servidor local

Abra outra sessão do Termux no A30. Entre na pasta e ative o ambiente existente:

~~~bash
cd ~/jarvis-core
source .venv/bin/activate
~~~

Configure o Core nessa mesma sessão:

~~~bash
export JARVIS_AI_PROVIDER="llama.cpp"
export JARVIS_AI_BASE_URL="http://127.0.0.1:8081/v1"
export JARVIS_AI_MODEL="Qwen2.5-1.5B-Instruct"
export JARVIS_AI_TIMEOUT_SECONDS="180"
export JARVIS_AI_MAX_TOKENS="192"
jarvis doctor
~~~

A chave JARVIS_AI_API_KEY não é necessária para o servidor local padrão. Se for configurada uma chave no próprio llama-server, defina a variável local correspondente no Core; não coloque segredos no GitHub nem nesta documentação.

O diagnóstico valida a configuração, mas não confirma que o servidor respondeu. Depois de o doctor passar:

~~~bash
jarvis serve
~~~

Com as duas sessões ativas, use o aplicativo JARVIS no A30 e envie uma mensagem curta de teste. A memória pessoal SQLite e o histórico SQLite existentes continuam sob responsabilidade do Core; o modelo só recebe o contexto selecionado pelo Core para responder.

## 5. Conectar o aplicativo do M54 pela rede Wi-Fi

Por padrão, o Core permanece em `127.0.0.1`. Para o M54 acessá-lo, use somente uma rede Wi-Fi doméstica confiável e vincule o Core ao endereço IPv4 privado específico da interface Wi-Fi do A30. Não use `0.0.0.0` nem endereço público.

No A30, descubra o IP:

~~~bash
ip -4 addr show wlan0
~~~

Gere uma chave forte e guarde-a no diretório privado do Termux:

~~~bash
mkdir -p ~/.config/jarvis
chmod 700 ~/.config/jarvis
python - <<'PY'
from pathlib import Path
import secrets
path = Path.home() / ".config/jarvis/lan-key"
path.write_text(secrets.token_hex(32) + "\n", encoding="utf-8")
path.chmod(0o600)
print("Chave de acesso (64 caracteres):")
print(path.read_text(encoding="utf-8").strip())
PY
~~~

Copie a chave diretamente para o aplicativo do M54; não a envie em chats. Na sessão que executará o Core, substitua o IP pelo endereço real do A30:

~~~bash
export JARVIS_HOST="192.168.1.30"
export JARVIS_API_KEY="$(cat ~/.config/jarvis/lan-key)"
jarvis doctor
jarvis serve
~~~

O Core valida que o endereço é RFC1918 privado e exige uma chave de pelo menos 32 caracteres. Ele escuta apenas no IP Wi-Fi selecionado. O app deve ser configurado em **⚙** com `http://IP-DO-A30:8000` e a chave gerada. O app aceita somente localhost ou IP privado RFC1918, criptografa a chave com Android Keystore e a envia em `X-API-Key`.

**Limite de segurança:** esta etapa usa HTTP sem TLS. Mensagens e chave não são criptografadas durante o trânsito. Use exclusivamente Wi-Fi doméstico confiável; não use rede pública, não abra portas no roteador e não exponha o servidor à internet. Uma implementação futura deve adicionar TLS antes de tratar a conexão como segura em redes não confiáveis. O servidor llama.cpp permanece em `127.0.0.1:8081`.


## 6. Se algo falhar

- **llama-server: command not found**: o runtime não está instalado corretamente. Pare e compartilhe apenas a mensagem do Termux.
- **Erro de modelo ou arquivo GGUF**: confira o caminho e se o download terminou.
- **Processo encerrado ou falta de memória**: o A30 pode não ter RAM disponível suficiente para esse modelo/contexto. Não aumente o contexto; primeiro reduza a carga e registre o erro.
- **Conexão recusada pelo Core**: confirme que a sessão do llama-server continua ativa e que está usando a porta 8081.
- **Resposta lenta**: isso pode ser uma limitação do processador. Registre o tempo de resposta em vez de presumir que o modelo está travado.

Não apague nem recrie os bancos data/jarvis.db e data/conversations.db para resolver problemas de inferência.

## Limites conhecidos

- O teste automatizado valida o protocolo HTTP e a configuração; não substitui o teste de execução real no A30.
- O modelo 1.5B é compacto, mas terá limitações de raciocínio e qualidade. Não equivale a um modelo grande hospedado em nuvem.
- O primeiro teste usa contexto de 1024 tokens para priorizar o limite de memória. Não aumente esse valor sem medir a estabilidade.
- O Core continua servindo a API em localhost. A conexão futura do M54 pela rede local é uma tarefa separada que exigirá autenticação e proteção adequadas; não se deve simplesmente abrir a API para todos os dispositivos.
