# Configuração do JARVIS no Termux

Este guia se refere ao Galaxy A30, que hospeda o Core e o modelo local. O M54 permanece como dispositivo cliente.

## 1. Atualizar o Core com segurança

No Termux do A30:

~~~bash
cd ~/jarvis-core
git status --short
git pull --ff-only
source .venv/bin/activate
jarvis doctor
~~~

Se o Git indicar alterações locais conflitantes, pare e faça backup antes de resolver. Não apague a pasta do projeto nem os bancos SQLite.

## 2. Conferir o modo simulado

Sem configuração adicional, o resultado esperado do doctor informa que o provedor é mock. Esse modo confirma que o núcleo está instalado; ele não é um modelo de IA.

## 3. Instalar e configurar a IA local

Siga o guia [IA local no Galaxy A30](LOCAL_AI_A30.md). Ele explica como instalar o runtime llama.cpp, baixar um modelo GGUF compacto, iniciar o servidor local e apontar o Core para ele.

O primeiro modelo de avaliação tem download de aproximadamente 1,12 GB. Confira o espaço livre antes de começar. A execução ainda precisa ser medida no A30; não há garantia de velocidade ou estabilidade.

## 4. Memória e histórico

A memória pessoal continua em data/jarvis.db e o histórico de conversas continua em data/conversations.db. Não apague esses arquivos para resolver problemas de modelo, instalação ou conexão.

## Segurança e privacidade

- Mantenha o servidor do modelo em 127.0.0.1.
- Por padrão, mantenha a API do Core em 127.0.0.1.
- Para o M54, use somente a seção LAN de `LOCAL_AI_A30.md`: IP privado Wi-Fi específico do A30 e chave forte.
- Nunca use `0.0.0.0`, IP público, rede Wi-Fi pública ou encaminhamento de portas no roteador.
- O modo LAN usa HTTP sem TLS; mensagens e chave não são criptografadas durante o trânsito. Use apenas Wi-Fi doméstico confiável.
- Mantenha o servidor llama.cpp em 127.0.0.1:8081.
- O histórico e a memória SQLite são armazenados em texto simples nesta versão. Não registre senhas, tokens ou informações altamente sensíveis.
- O modelo local recebe o contexto selecionado pelo Core e o processa no próprio A30. Não é necessário enviar essas mensagens a um provedor remoto.
- A conexão futura do M54 pela rede local exigirá autenticação e proteção adicionais; não altere o host para 0.0.0.0.

## O que ainda não foi validado

Os testes automatizados cobrem a configuração e o protocolo HTTP por meio de respostas simuladas. A execução real do runtime e do modelo ainda precisa ser testada fisicamente no A30. O modo local não transforma o modelo compacto em um sistema de grande porte: qualidade, velocidade, memória disponível e estabilidade serão medidas no aparelho.
