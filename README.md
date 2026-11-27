# Agente de análise de estoque

**Aluna:** Fernanda Caroline Babeto de Souza.

Projeto individual de Agentes de IA, SCTEC, turma T2. O agente ajuda a equipe de estoque a decidir quais produtos precisam de atenção. Ele interpreta perguntas em português, consulta o cadastro por código e explica a situação com base no saldo e no mínimo. O n8n transforma a resposta em uma prioridade para revisão humana.

[Abrir ou baixar o vídeo narrado (MP4, 2 min 06 s)](https://raw.githubusercontent.com/fernandababeto-byte/agente-estoque-sctec/main/demo/demonstracao.mp4) · [Resultados dos testes](evidencias/testes.json) · [Execução do n8n](evidencias/n8n.json)

## Da pergunta à resposta

Para “Qual é o saldo do PRD-001?”, o LLM escolhe a rota de consulta. O agente extrai da própria pergunta o identificador e faz um GET na API do professor. Na base inicial, o mouse tem 5 unidades para um mínimo de 10. O agente classifica o estoque como baixo e informa que faltam 5 unidades para alcançar a referência.

| Etapa do LangGraph | Decisão e estado compartilhado |
| --- | --- |
| Interpretar | Valida a entrada e pede ao Qwen uma decisão estruturada entre consulta, conceito e fora do escopo. Guarda a rota. Uma consulta sem um único código válido segue para esclarecimento. |
| Consultar | A ferramenta recebe um código PRD-NNN, consulta GET /produtos/{codigo} e devolve o status HTTP e os campos validados, ou uma mensagem de falha. |
| Analisar | Compara saldo e mínimo em Python. Forma a resposta com os dados do mesmo produto e encerra. Em caso de falha, preserva a mensagem da ferramenta. |
| Orientar | Responde a perguntas conceituais, pede esclarecimento ou explica o limite do agente. Encerra com zero chamadas à API de estoque. |

O saldo zero tem precedência e significa **esgotado**. Um saldo positivo inferior ao mínimo significa **baixo**. Um saldo positivo igual ou superior ao mínimo significa **disponível**. O déficit indica a distância até o mínimo em unidades do cadastro. A quantidade efetiva de uma compra depende de informações adicionais.

## Executar localmente

Ambiente usado nos testes: Python 3.12, Node.js 24, n8n 2.49.8, llama.cpp b12810 e Qwen2.5-0.5B-Instruct Q4_K_M em CPU. O download inicial requer internet. Os serviços se comunicam por loopback. Execute os comandos a partir da raiz deste projeto e mantenha cada serviço em um terminal próprio.

**Preparação.** Crie o ambiente e instale as dependências da aplicação e da API de apoio. Ative o mesmo ambiente nos terminais Python seguintes. No Windows PowerShell, o comando de ativação é `.\.venv\Scripts\Activate.ps1`.

```bash
python -m venv .venv
source .venv/bin/activate
git clone https://github.com/wangsouza/api-estoque.git
git -C api-estoque checkout 72187d9afdb23c9f972485b456f57876a1146672
python -m pip install -r requirements.txt -r api-estoque/requirements.txt
```

**Terminal 1 — API do professor.**

```bash
python -m uvicorn app.main:app --app-dir api-estoque --host 127.0.0.1 --port 8000
```

Confira `http://127.0.0.1:8000/docs`. Os testes usam a base fictícia original do repositório.

**Terminal 2 — modelo local.** Baixe o pacote de llama.cpp correspondente ao seu sistema, extraia-o e use o executável llama-server. No Windows, execute llama-server.exe. O comando abaixo pressupõe que o executável esteja no PATH e que o arquivo GGUF esteja no diretório atual.

[Binários de llama.cpp b12810](https://github.com/ggml-org/llama.cpp/releases/tag/b12810) · [Baixar o modelo GGUF usado nos testes](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf)

```bash
llama-server -m qwen2.5-0.5b-instruct-q4_k_m.gguf --alias estoque-local -c 2048 -t 4 --port 8080
```

**Terminal 3 — serviço do agente.**

```bash
python -m uvicorn servico:app --host 127.0.0.1 --port 8100
```

Abra `http://127.0.0.1:8100/docs`, selecione **GET /analisar**, clique em **Try it out** e informe a pergunta. A resposta mostra a decisão do LLM, as chamadas à API e o resultado. Também é possível executar `python agente.py "Qual é o saldo do PRD-001?"` com o modelo e a API ligados.

| Configuração opcional | Valor padrão ou uso |
| --- | --- |
| ESTOQUE_URL | http://127.0.0.1:8000 |
| LLM_URL | http://127.0.0.1:8080/v1 |
| LLM_MODELO | estoque-local |
| LLM_API_KEY | Opcional para provedor compatível com chat completions e saída JSON Schema. O modelo local dispensa chave. Use variável de ambiente. |

**Terminal 4 — triagem no n8n.** Instale Node.js 24. Com o agente, a API e o LLM ativos, importe e execute o workflow na mesma máquina. O n8n precisa alcançar a porta 8100.

```bash
npx --yes n8n@2.49.8 import:workflow --input=workflow.json
npx --yes n8n@2.49.8 execute --id=TriagemEstoque01 --rawOutput
```

Também é possível iniciar `npx --yes n8n@2.49.8 start`, abrir a interface local e executar **Triagem de reposição**. O gatilho manual aciona **Consultar agente Python** com uma pergunta editável. **Preparar triagem** converte esgotado em “urgente”, baixo em “revisar reposição”, disponível em “rotina” e ausência de classificação em “verificar consulta”. O último nó entrega código, prioridade e justificativa. A equipe humana decide sobre reposição.

## Verificar os resultados

```bash
python verificar.py
python verificar.py --salvar resultado-local.json
```

O verificador usa o serviço HTTP do agente e termina com código diferente de zero se algum resultado divergir. Cada caso em `evidencias/testes.json` contém entrada, campos e trecho esperados, retorno observado e aprovação. A coluna de chamadas conta somente a API de estoque.

| Pedido ou condição | Resultado observado | Chamadas |
| --- | --- | ---: |
| Saldo de PRD-001 | HTTP 200, mouse com 5 un, mínimo 10, baixo | 1 |
| Consulta de PRD-999 | HTTP 404, código ausente do cadastro | 1 |
| Significado de estoque mínimo | Explicação conceitual | 0 |
| Saldo de PRD-004 | HTTP 200, saldo zero, esgotado | 1 |
| Saldo de PRD-005 | HTTP 200, 30 pct para mínimo 30, disponível | 1 |
| Consulta de PRD-503 | HTTP 503, orientação para tentar novamente | 1 |
| Saldo do mouse sem código | Pedido de um único código | 0 |
| Cadastro de unidades | Orientação sobre o limite de atuação | 0 |

A revisão acrescentou seis cenários aos oito registrados na gravação. O verificador agora inclui pergunta fora do assunto, dois códigos no mesmo pedido, código em minúsculas, código malformado, entrada em branco e comparação conceitual. O agente verifica se a pergunta classificada pelo modelo como conceitual menciona um tema do glossário antes de responder com uma definição.

O registro em `evidencias/n8n.json` traz o número da execução, o status, a duração e a saída de cada nó, extraídos do histórico local do n8n. O arquivo `workflow.json` contém o fluxo exportado. O vídeo apresenta a execução da aplicação e o resultado registrado pelo n8n. A narração é sintética em português.

## Limites e confiabilidade

O protótipo consulta um produto por vez. Trabalha com os códigos e unidades da API didática. O modelo pequeno pode interpretar incorretamente uma formulação inédita. A consulta aceita apenas um identificador presente na pergunta, em uma URL de produto predefinida. O agente dispõe apenas de leitura. O LLM não tem acesso às credenciais nem define método HTTP, endereço ou quantidade.

A aplicação valida saldo e mínimo como inteiros não negativos, verifica o código da resposta e aplica timeouts. Quando o modelo, a API ou os dados falham, ela encerra com uma orientação. O grafo é acíclico e usa limite de seis passos. Os serviços locais foram preparados para demonstração com dados fictícios.
